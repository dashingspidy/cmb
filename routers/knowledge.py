import os

import ollama
from fastapi import APIRouter, Depends, HTTPException
from qdrant_client import QdrantClient
from qdrant_client.http import models
from sqlalchemy.orm import Session

from audit import create_audit_log
from auth import get_current_user, get_user_permissions
from licensing import require_license_feature
from models.database import get_db
from models.document_chunk import DocumentChunk
from models.permission import DOCUMENTS_READ_ALL, DOCUMENTS_READ_DEPARTMENT, DOCUMENTS_READ_OWN
from models.user import User
from schemas import (
    KnowledgeChatRequest,
    KnowledgeChatResponse,
    KnowledgeSearchRequest,
    KnowledgeSearchResponse,
    KnowledgeSource,
)

router = APIRouter(prefix="/knowledge", tags=["knowledge"])

QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
QDRANT_COLLECTION = os.getenv("QDRANT_COLLECTION", "document_chunks")
OLLAMA_EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
OLLAMA_CHAT_MODEL = os.getenv("OLLAMA_CHAT_MODEL", "llama3.1")


def user_permission_names(user: User) -> set[str]:
    return get_user_permissions(user)


def document_filter_for_user(user: User) -> models.Filter:
    permissions = user_permission_names(user)

    if DOCUMENTS_READ_ALL in permissions:
        return models.Filter()

    filters = []
    if DOCUMENTS_READ_OWN in permissions:
        filters.append(models.FieldCondition(key="owner_id", match=models.MatchValue(value=user.id)))
    if DOCUMENTS_READ_DEPARTMENT in permissions and user.department_id is not None:
        filters.append(models.FieldCondition(key="department_id", match=models.MatchValue(value=user.department_id)))

    if not filters:
        raise HTTPException(status_code=403, detail="Permission denied")

    return models.Filter(should=filters)


def embed_query(query: str) -> list[float]:
    response = ollama.embed(model=OLLAMA_EMBED_MODEL, input=query)
    return response["embeddings"][0]


def search_chunks(query: str, limit: int, user: User, db: Session) -> list[KnowledgeSource]:
    vector = embed_query(query)
    client = QdrantClient(url=QDRANT_URL)
    response = client.query_points(
        collection_name=QDRANT_COLLECTION,
        query=vector,
        query_filter=document_filter_for_user(user),
        limit=limit,
        with_payload=True,
    )

    chunk_ids = [point.payload["chunk_id"] for point in response.points if point.payload and "chunk_id" in point.payload]
    if not chunk_ids:
        return []

    chunks = db.query(DocumentChunk).filter(DocumentChunk.id.in_(chunk_ids)).all()
    chunks_by_id = {chunk.id: chunk for chunk in chunks}

    results = []
    for point in response.points:
        if not point.payload:
            continue

        chunk = chunks_by_id.get(point.payload.get("chunk_id"))
        if chunk is None:
            continue

        results.append(
            KnowledgeSource(
                document_id=chunk.document_id,
                document_title=chunk.document.title,
                chunk_id=chunk.id,
                chunk_index=chunk.chunk_index,
                citation=chunk.metadata_json.get("citation", "document") if chunk.metadata_json else "document",
                score=point.score,
                text=chunk.text,
            )
        )

    return results


def generate_answer(question: str, sources: list[KnowledgeSource]) -> str:
    if not sources:
        return "I could not find enough information in the available documents to answer that."

    context = "\n\n".join(
        f"Source {index}: {source.document_title}, {source.citation}, chunk {source.chunk_index}\n{source.text}"
        for index, source in enumerate(sources, start=1)
    )
    response = ollama.chat(
        model=OLLAMA_CHAT_MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "Answer using only the provided document context. "
                    "If the context is insufficient, say you do not have enough information. "
                    "Keep the answer concise and cite source numbers."
                ),
            },
            {"role": "user", "content": f"Question: {question}\n\nContext:\n{context}"},
        ],
        think=False,
        options={"num_predict": 350, "temperature": 0.2},
    )
    return response["message"]["content"]


@router.post("/search", response_model=KnowledgeSearchResponse)
def search(
    payload: KnowledgeSearchRequest,
    db: Session = Depends(get_db),
    _licensed: None = Depends(require_license_feature("knowledge_chat")),
    current_user: User = Depends(get_current_user),
):
    limit = max(1, min(payload.limit, 20))
    results = search_chunks(payload.query, limit, current_user, db)
    create_audit_log(
        db,
        action="knowledge.search",
        user_id=current_user.id,
        resource_type="knowledge",
        metadata_json={"query": payload.query, "results": len(results)},
    )
    db.commit()
    return KnowledgeSearchResponse(query=payload.query, results=results)


@router.post("/chat", response_model=KnowledgeChatResponse)
def chat(
    payload: KnowledgeChatRequest,
    db: Session = Depends(get_db),
    _licensed: None = Depends(require_license_feature("knowledge_chat")),
    current_user: User = Depends(get_current_user),
):
    limit = max(1, min(payload.limit, 20))
    sources = search_chunks(payload.question, limit, current_user, db)
    answer = generate_answer(payload.question, sources)
    create_audit_log(
        db,
        action="knowledge.chat",
        user_id=current_user.id,
        resource_type="knowledge",
        metadata_json={"question": payload.question, "sources": len(sources)},
    )
    db.commit()
    return KnowledgeChatResponse(answer=answer, sources=sources)
