import os

import ollama
from fastapi import APIRouter, Depends, Request
from qdrant_client import QdrantClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from auth import get_current_user, get_user_permissions
from licensing import get_license_state
from models.database import get_db
from models.user import User

router = APIRouter(prefix="/system", tags=["system"])


@router.get("/status")
def get_system_status(
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    services = {}
    license_state = get_license_state(request)

    try:
        db.execute(text("SELECT 1"))
        services["database"] = "online"
    except Exception:
        services["database"] = "offline"

    try:
        QdrantClient(url=os.getenv("QDRANT_URL", "http://localhost:6333")).get_collections()
        services["qdrant"] = "online"
    except Exception:
        services["qdrant"] = "offline"

    try:
        ollama.list()
        services["ollama"] = "online"
    except Exception:
        services["ollama"] = "offline"

    return {
        "user": {"id": current_user.id, "email": current_user.email},
        "permissions": sorted(get_user_permissions(current_user)),
        "app_version": request.app.state.app_version,
        "license": (
            {
                "enforcement": license_state.enforcement,
                "edition": license_state.document.payload.edition,
                "customer_id": license_state.document.payload.customer_id,
                "license_id": license_state.document.payload.license_id,
                "expires_at": license_state.document.payload.expires_at,
                "features": license_state.document.payload.features.model_dump(),
            }
            if license_state.document is not None
            else {"enforcement": license_state.enforcement, "edition": None, "features": None}
        ),
        "models": {
            "chat": os.getenv("OLLAMA_CHAT_MODEL", "llama3.1"),
            "embedding": os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text"),
        },
        "services": services,
    }
