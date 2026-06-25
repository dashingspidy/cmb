from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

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
    users,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    engine.dispose()


app = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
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
app.include_router(users.router)
app.frontend("/", directory="frontend/dist", check_dir=False)
