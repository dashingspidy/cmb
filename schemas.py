from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, EmailStr


class TimestampSchema(BaseModel):
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DepartmentCreate(BaseModel):
    name: str


class DepartmentRead(TimestampSchema):
    id: int
    name: str


class RoleCreate(BaseModel):
    name: str


class RoleRead(TimestampSchema):
    id: int
    name: str


class PermissionCreate(BaseModel):
    name: str


class PermissionRead(TimestampSchema):
    id: int
    name: str


class RolePermissionCreate(BaseModel):
    role_id: int
    permission_id: int


class RolePermissionRead(TimestampSchema):
    id: int
    role_id: int
    permission_id: int


class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str
    department_id: int | None = None
    role_id: int | None = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenRead(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserRead(TimestampSchema):
    id: int
    name: str
    email: EmailStr
    department_id: int | None
    role_id: int | None


class DocumentCreate(BaseModel):
    title: str
    file_path: str
    content_type: str | None = None
    status: str = "pending"
    extracted_text: str | None = None
    owner_id: int | None = None


class DocumentRead(TimestampSchema):
    id: int
    title: str
    file_path: str
    content_type: str | None
    status: str
    extracted_text: str | None
    owner_id: int | None


class DocumentStatusRead(BaseModel):
    id: int
    title: str
    status: str
    chunks_count: int


class ConversationCreate(BaseModel):
    title: str | None = None
    user_id: int | None = None


class ConversationRead(TimestampSchema):
    id: int
    title: str | None
    user_id: int | None


class AuditLogCreate(BaseModel):
    action: str
    resource_type: str | None = None
    resource_id: str | None = None
    metadata_json: dict[str, Any] | None = None
    user_id: int | None = None


class AuditLogRead(TimestampSchema):
    id: int
    action: str
    resource_type: str | None
    resource_id: str | None
    metadata_json: dict[str, Any] | None
    user_id: int | None


class KnowledgeSearchRequest(BaseModel):
    query: str
    limit: int = 5


class KnowledgeSource(BaseModel):
    document_id: int
    document_title: str
    chunk_id: int
    chunk_index: int
    citation: str
    score: float
    text: str


class KnowledgeSearchResponse(BaseModel):
    query: str
    results: list[KnowledgeSource]


class KnowledgeChatRequest(BaseModel):
    question: str
    limit: int = 5


class KnowledgeChatResponse(BaseModel):
    answer: str
    sources: list[KnowledgeSource]
