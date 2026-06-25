from pathlib import Path
from shutil import copyfileobj
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from audit import create_audit_log
from auth import get_current_user, require_permission
from models.database import get_db
from models.document import Document
from models.document_chunk import DocumentChunk
from models.permission import DOCUMENTS_READ_ALL, DOCUMENTS_READ_DEPARTMENT, DOCUMENTS_READ_OWN, DOCUMENTS_UPLOAD
from models.user import User
from schemas import DocumentRead, DocumentStatusRead
from tasks.documents import process_document

router = APIRouter(prefix="/documents", tags=["documents"])
UPLOAD_DIR = Path("storage/documents")


def permission_names(user: User) -> set[str]:
    if user.role is None:
        return set()
    return {role_permission.permission.name for role_permission in user.role.role_permissions}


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


@router.get("/", response_model=list[DocumentRead], dependencies=[Depends(require_permission(DOCUMENTS_READ_ALL))])
def list_documents(db: Session = Depends(get_db)):
    return db.query(Document).order_by(Document.id).all()


@router.post(
    "/",
    response_model=DocumentRead,
    status_code=status.HTTP_201_CREATED,
)
def create_document(
    file: UploadFile = File(...),
    title: str | None = Form(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_permission(DOCUMENTS_UPLOAD)),
):
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    original_name = Path(file.filename or "document").name
    stored_name = f"{uuid4().hex}_{original_name}"
    file_path = UPLOAD_DIR / stored_name

    try:
        with file_path.open("wb") as buffer:
            copyfileobj(file.file, buffer)
    finally:
        file.file.close()

    document = Document(
        title=title or original_name,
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
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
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
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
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
