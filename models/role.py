from __future__ import annotations

from models.base import Base, Timestamps
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship


class Role(Base, Timestamps):
    __tablename__ = "roles"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    users: Mapped[list["User"]] = relationship(back_populates="role")
    role_permissions: Mapped[list["RolePermission"]] = relationship(back_populates="role")


from models.role_permission import RolePermission
from models.user import User
