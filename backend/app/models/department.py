from __future__ import annotations

from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Department(Base):
    __tablename__ = "departments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    department_name: Mapped[str] = mapped_column(
        String(150), unique=True, nullable=False
    )
    description: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    complaints: Mapped[list[Complaint]] = relationship(
        "Complaint", back_populates="department", foreign_keys="Complaint.department_id"
    )
    recommended_complaints: Mapped[list[Complaint]] = relationship(
        "Complaint",
        back_populates="recommended_department",
        foreign_keys="Complaint.recommended_department_id",
    )
