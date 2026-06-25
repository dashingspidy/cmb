from __future__ import annotations

from models.base import Base, Timestamps
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

USERS_READ = "users:read"
USERS_MANAGE = "users:manage"
ROLES_READ = "roles:read"
ROLES_MANAGE = "roles:manage"
PERMISSIONS_MANAGE = "permissions:manage"

DOCUMENTS_READ_OWN = "documents:read_own"
DOCUMENTS_READ_DEPARTMENT = "documents:read_department"
DOCUMENTS_READ_ALL = "documents:read_all"
DOCUMENTS_UPLOAD = "documents:upload"
DOCUMENTS_DELETE_OWN = "documents:delete_own"
DOCUMENTS_DELETE_ALL = "documents:delete_all"

CONVERSATIONS_READ_OWN = "conversations:read_own"
CONVERSATIONS_READ_ALL = "conversations:read_all"
CONVERSATIONS_DELETE_OWN = "conversations:delete_own"
CONVERSATIONS_DELETE_ALL = "conversations:delete_all"

AUDIT_LOGS_READ = "audit_logs:read"
REPORTS_GENERATE = "reports:generate"
DATASETS_QUERY = "datasets:query"

DEFAULT_PERMISSIONS = (
    USERS_READ,
    USERS_MANAGE,
    ROLES_READ,
    ROLES_MANAGE,
    PERMISSIONS_MANAGE,
    DOCUMENTS_READ_OWN,
    DOCUMENTS_READ_DEPARTMENT,
    DOCUMENTS_READ_ALL,
    DOCUMENTS_UPLOAD,
    DOCUMENTS_DELETE_OWN,
    DOCUMENTS_DELETE_ALL,
    CONVERSATIONS_READ_OWN,
    CONVERSATIONS_READ_ALL,
    CONVERSATIONS_DELETE_OWN,
    CONVERSATIONS_DELETE_ALL,
    AUDIT_LOGS_READ,
    REPORTS_GENERATE,
    DATASETS_QUERY,
)


class Permission(Base, Timestamps):
    __tablename__ = "permissions"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    role_permissions: Mapped[list["RolePermission"]] = relationship(back_populates="permission")


from models.role_permission import RolePermission
