import os
import csv
from pathlib import Path
from shutil import which

import docx
import ollama
import pytesseract
from pdf2image import convert_from_path
from openpyxl import load_workbook
from pypdf import PdfReader
from qdrant_client import QdrantClient
from qdrant_client.http import models

from audit import create_audit_log
from celery_app import celery_app
from models.database import SessionLocal
from models.document import Document
from models.document_chunk import DocumentChunk

QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
QDRANT_COLLECTION = os.getenv("QDRANT_COLLECTION", "document_chunks")
OLLAMA_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
OLLAMA_EMBED_BATCH_SIZE = max(1, int(os.getenv("OLLAMA_EMBED_BATCH_SIZE", "32")))
CHUNK_SIZE = 1200
CHUNK_OVERLAP = 200
TEXT_EXTENSIONS = {".txt", ".md"}


def extract_pdf_sections(path: Path) -> list[tuple[str, dict]]:
    reader = PdfReader(path)
    sections = []
    for page_number, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            sections.append((text, {"page": page_number, "citation": f"page {page_number}"}))

    if sections:
        return sections

    return extract_pdf_ocr_sections(path)


def extract_pdf_ocr_sections(path: Path) -> list[tuple[str, dict]]:
    if which("tesseract") is None:
        raise RuntimeError("OCR requires system dependency: tesseract")
    if which("pdftoppm") is None:
        raise RuntimeError("OCR requires system dependency: poppler")

    pages = convert_from_path(path)
    sections = []
    for page_number, page in enumerate(pages, start=1):
        text = pytesseract.image_to_string(page).strip()
        if text:
            sections.append((text, {"page": page_number, "citation": f"page {page_number}", "ocr": True}))
    return sections


def extract_docx_text(path: Path) -> str:
    document = docx.Document(path)
    return "\n".join(paragraph.text for paragraph in document.paragraphs).strip()


def extract_plain_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="ignore").strip()


def extract_csv_text(path: Path) -> str:
    rows = []
    with path.open(newline="", encoding="utf-8", errors="ignore") as file:
        reader = csv.reader(file)
        for row in reader:
            rows.append(" | ".join(cell.strip() for cell in row if cell.strip()))
    return "\n".join(row for row in rows if row).strip()


def extract_xlsx_text(path: Path) -> str:
    workbook = load_workbook(path, read_only=True, data_only=True)
    rows = []

    for sheet in workbook.worksheets:
        rows.append(f"Sheet: {sheet.title}")
        for row in sheet.iter_rows(values_only=True):
            values = [str(cell).strip() for cell in row if cell is not None and str(cell).strip()]
            if values:
                rows.append(" | ".join(values))

    workbook.close()
    return "\n".join(rows).strip()


def extract_xlsx_sections(path: Path) -> list[tuple[str, dict]]:
    workbook = load_workbook(path, read_only=True, data_only=True)
    sections = []

    for sheet in workbook.worksheets:
        rows = []
        for row_number, row in enumerate(sheet.iter_rows(values_only=True), start=1):
            values = [str(cell).strip() for cell in row if cell is not None and str(cell).strip()]
            if values:
                rows.append(f"Row {row_number}: {' | '.join(values)}")
        text = "\n".join(rows).strip()
        if text:
            sections.append((text, {"sheet": sheet.title, "citation": f"sheet {sheet.title}"}))

    workbook.close()
    return sections


def extract_sections(file_path: str) -> list[tuple[str, dict]]:
    path = Path(file_path)
    extension = path.suffix.lower()

    if extension == ".pdf":
        return extract_pdf_sections(path)
    if extension == ".docx":
        return [(extract_docx_text(path), {"citation": "document"})]
    if extension == ".csv":
        return [(extract_csv_text(path), {"citation": "document"})]
    if extension == ".xlsx":
        return extract_xlsx_sections(path)
    if extension in TEXT_EXTENSIONS:
        return [(extract_plain_text(path), {"citation": "document"})]

    raise ValueError(f"Unsupported document type: {extension or 'unknown'}")


def extract_text(file_path: str) -> str:
    return "\n\n".join(text for text, _metadata in extract_sections(file_path)).strip()


def split_text(text: str) -> list[str]:
    chunks = []
    start = 0

    while start < len(text):
        end = min(start + CHUNK_SIZE, len(text))
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end == len(text):
            break
        start = max(end - CHUNK_OVERLAP, 0)

    return chunks


def split_sections(sections: list[tuple[str, dict]]) -> list[tuple[str, dict]]:
    chunks = []
    for text, metadata in sections:
        for chunk in split_text(text):
            chunks.append((chunk, metadata))
    return chunks


def batched(items: list[str], batch_size: int) -> list[list[str]]:
    return [items[index:index + batch_size] for index in range(0, len(items), batch_size)]


def embed_chunks(chunks: list[str]) -> list[list[float]]:
    embeddings = []
    for batch in batched(chunks, OLLAMA_EMBED_BATCH_SIZE):
        response = ollama.embed(model=OLLAMA_EMBED_MODEL, input=batch)
        embeddings.extend(response["embeddings"])
    return embeddings


def ensure_collection(client: QdrantClient, vector_size: int):
    if client.collection_exists(QDRANT_COLLECTION):
        return

    client.create_collection(
        collection_name=QDRANT_COLLECTION,
        vectors_config=models.VectorParams(size=vector_size, distance=models.Distance.COSINE),
    )


def delete_document_points(client: QdrantClient, document_id: int):
    if not client.collection_exists(QDRANT_COLLECTION):
        return

    client.delete(
        collection_name=QDRANT_COLLECTION,
        points_selector=models.FilterSelector(
            filter=models.Filter(
                must=[
                    models.FieldCondition(
                        key="document_id",
                        match=models.MatchValue(value=document_id),
                    )
                ]
            )
        ),
    )


@celery_app.task(name="documents.process")
def process_document(document_id: int):
    db = SessionLocal()
    try:
        document = db.get(Document, document_id)
        if document is None:
            return {"status": "missing", "document_id": document_id}

        document.status = "processing"
        db.commit()

        sections = extract_sections(document.file_path)
        text = "\n\n".join(section_text for section_text, _metadata in sections).strip()
        if not text:
            document.status = "failed"
            document.extracted_text = ""
            db.commit()
            return {"status": "failed", "document_id": document_id, "error": "empty_text"}

        chunks = split_sections(sections)
        embeddings = embed_chunks([chunk_text for chunk_text, _metadata in chunks])

        db.query(DocumentChunk).filter(DocumentChunk.document_id == document.id).delete()
        db.flush()

        document_chunks = []
        for index, (chunk_text, metadata) in enumerate(chunks):
            document_chunk = DocumentChunk(
                document_id=document.id,
                chunk_index=index,
                text=chunk_text,
                token_count=len(chunk_text.split()),
                metadata_json={"title": document.title, **metadata},
            )
            db.add(document_chunk)
            document_chunks.append(document_chunk)

        document.extracted_text = text
        db.commit()

        client = QdrantClient(url=QDRANT_URL)
        ensure_collection(client, len(embeddings[0]))
        delete_document_points(client, document.id)
        client.upsert(
            collection_name=QDRANT_COLLECTION,
            points=[
                models.PointStruct(
                    id=document_chunk.id,
                    vector=embedding,
                    payload={
                        "chunk_id": document_chunk.id,
                        "document_id": document.id,
                        "owner_id": document.owner_id,
                        "department_id": document.owner.department_id if document.owner else None,
                        "chunk_index": document_chunk.chunk_index,
                    },
                )
                for document_chunk, embedding in zip(document_chunks, embeddings, strict=True)
            ],
        )

        document.status = "ready"
        create_audit_log(
            db,
            action="document.processed",
            user_id=document.owner_id,
            resource_type="document",
            resource_id=document.id,
            metadata_json={"chunks": len(chunks)},
        )
        db.commit()

        return {"status": "ready", "document_id": document_id, "chunks": len(chunks)}
    except Exception as exc:
        db.rollback()
        document = db.get(Document, document_id)
        if document is not None:
            document.status = "failed"
            db.query(DocumentChunk).filter(DocumentChunk.document_id == document.id).delete()
            db.commit()
            client = QdrantClient(url=QDRANT_URL)
            delete_document_points(client, document.id)
            create_audit_log(
                db,
                action="document.processing_failed",
                user_id=document.owner_id,
                resource_type="document",
                resource_id=document.id,
                metadata_json={"error": str(exc)},
            )
            db.commit()
        raise exc
    finally:
        db.close()
