from __future__ import annotations

from models.base import Base, Timestamps
from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship


class Department(Base, Timestamps):
    __tablename__ = "departments"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True, index=True)
    users: Mapped[list["User"]] = relationship(back_populates="department")
