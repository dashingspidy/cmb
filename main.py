from contextlib import asynccontextmanager
import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from licensing import APP_VERSION, load_runtime_license
from models.database import engine
from routers import (
    audit_logs,
    conversations,
    departments,
    documents,
    knowledge,
    permissions,
    role_permissions,
    roles,
    system,
    users,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.app_version = APP_VERSION
    app.state.license_state = load_runtime_license()
    yield
    engine.dispose()


app = FastAPI(lifespan=lifespan)
cors_origins = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ALLOWED_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(audit_logs.router)
app.include_router(conversations.router)
app.include_router(departments.router)
app.include_router(documents.router)
app.include_router(knowledge.router)
app.include_router(permissions.router)
app.include_router(role_permissions.router)
app.include_router(roles.router)
app.include_router(system.router)
app.include_router(users.router)
app.frontend("/", directory="frontend/dist", check_dir=False)
