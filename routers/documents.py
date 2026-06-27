from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from audit import create_audit_log
from auth import get_current_user, get_user_permissions, require_permission
from licensing import require_license_feature
from models.database import get_db
from models.document import Document
from models.document_chunk import DocumentChunk
from models.permission import DOCUMENTS_READ_ALL, DOCUMENTS_READ_DEPARTMENT, DOCUMENTS_READ_OWN, DOCUMENTS_UPLOAD
from models.user import User
from schemas import DocumentRead, DocumentStatusRead
from tasks.documents import process_document

router = APIRouter(prefix="/documents", tags=["documents"])
UPLOAD_DIR = Path("storage/documents")
ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md", ".csv", ".xlsx"}
MAX_UPLOAD_BYTES = 25 * 1024 * 1024


def permission_names(user: User) -> set[str]:
    return get_user_permissions(user)


def can_read_document(user: User, document: Document) -> bool:
    permissions = permission_names(user)
    if DOCUMENTS_READ_ALL in permissions:
        return True
    if DOCUMENTS_READ_OWN in permissions and document.owner_id == user.id:
        return True
    return (
        DOCUMENTS_READ_DEPARTMENT in permissions
        and user.department_id is not None
        and document.owner is not None
        and document.owner.department_id == user.department_id
    )


def validate_upload(filename: str) -> str:
    extension = Path(filename).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        supported_types = ", ".join(sorted(ALLOWED_EXTENSIONS))
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported document type. Allowed types: {supported_types}",
        )
    return extension


@router.get("/", response_model=list[DocumentRead])
def list_documents(
    _licensed: None = Depends(require_license_feature("documents")),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(DOCUMENTS_UPLOAD)),
):
    documents = db.query(Document).order_by(Document.id).all()
    return [document for document in documents if can_read_document(current_user, document)]


@router.post(
    "/",
    response_model=DocumentRead,
    status_code=status.HTTP_201_CREATED,
)
def create_document(
    file: UploadFile = File(...),
    title: str | None = Form(None),
    _licensed: None = Depends(require_license_feature("documents")),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(DOCUMENTS_UPLOAD)),
):
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    original_name = Path(file.filename or "document").name
    validate_upload(original_name)
    stored_name = f"{uuid4().hex}_{original_name}"
    file_path = UPLOAD_DIR / stored_name

    try:
        bytes_written = 0
        with file_path.open("wb") as buffer:
            while chunk := file.file.read(1024 * 1024):
                bytes_written += len(chunk)
                if bytes_written > MAX_UPLOAD_BYTES:
                    raise HTTPException(
                        status_code=413,
                        detail=f"Document exceeds the {MAX_UPLOAD_BYTES // (1024 * 1024)} MB upload limit",
                    )
                buffer.write(chunk)
        if bytes_written == 0:
            raise HTTPException(status_code=400, detail="Uploaded document is empty")
    except Exception:
        file_path.unlink(missing_ok=True)
        raise
    finally:
        file.file.close()

    if title is not None and not title.strip():
        file_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="Title cannot be empty")

    document = Document(
        title=title.strip() if title else original_name,
        file_path=str(file_path),
        content_type=file.content_type,
        status="pending",
        owner_id=current_user.id,
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    create_audit_log(
        db,
        action="document.uploaded",
        user_id=current_user.id,
        resource_type="document",
        resource_id=document.id,
        metadata_json={"filename": original_name, "content_type": file.content_type},
    )
    db.commit()
    process_document.delay(document.id)
    return document


@router.get("/{document_id}", response_model=DocumentRead)
def get_document(
    document_id: int,
    _licensed: None = Depends(require_license_feature("documents")),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(DOCUMENTS_UPLOAD)),
):
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    if not can_read_document(current_user, document):
        raise HTTPException(status_code=403, detail="Permission denied")
    return document


@router.get(
    "/{document_id}/status",
    response_model=DocumentStatusRead,
)
def get_document_status(
    document_id: int,
    _licensed: None = Depends(require_license_feature("documents")),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(DOCUMENTS_UPLOAD)),
):
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    if not can_read_document(current_user, document):
        raise HTTPException(status_code=403, detail="Permission denied")

    chunks_count = db.query(DocumentChunk).filter(DocumentChunk.document_id == document.id).count()
    return DocumentStatusRead(
        id=document.id,
        title=document.title,
        status=document.status,
        chunks_count=chunks_count,
    )


@router.post(
    "/{document_id}/retry",
    response_model=DocumentStatusRead,
)
def retry_document_processing(
    document_id: int,
    _licensed: None = Depends(require_license_feature("documents")),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(DOCUMENTS_UPLOAD)),
):
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    if not can_read_document(current_user, document):
        raise HTTPException(status_code=403, detail="Permission denied")
    if document.status != "failed":
        raise HTTPException(status_code=409, detail="Only failed documents can be retried")

    document.status = "pending"
    db.commit()
    process_document.delay(document.id)

    create_audit_log(
        db,
        action="document.retry_requested",
        user_id=current_user.id,
        resource_type="document",
        resource_id=document.id,
    )
    db.commit()

    chunks_count = db.query(DocumentChunk).filter(DocumentChunk.document_id == document.id).count()
    return DocumentStatusRead(
        id=document.id,
        title=document.title,
        status=document.status,
        chunks_count=chunks_count,
    )
