from datetime import datetime
from uuid import uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def generate_service_request_reference_number() -> str:
    return f"SRQ-{uuid4().hex.upper()}"


class ServiceRequest(Base):
    __tablename__ = "service_requests"
    __table_args__ = (
        CheckConstraint(
            "status IN ('DRAFT', 'SUBMITTED', 'UNDER_REVIEW', "
            "'ADDITIONAL_INFORMATION_REQUIRED', 'RESUBMITTED', "
            "'IN_PROGRESS', 'COMPLETED', 'REJECTED')",
            name="ck_service_requests_status",
        ),
        Index("ix_service_requests_status", "status"),
        Index("ix_service_requests_created_at", "created_at"),
        Index("ix_service_requests_due_at", "due_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    reference_number: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
        unique=True,
        default=generate_service_request_reference_number,
    )
    citizen_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False, index=True
    )
    service_id: Mapped[int] = mapped_column(
        ForeignKey("government_services.id"), nullable=False, index=True
    )
    department_id: Mapped[int] = mapped_column(
        ForeignKey("departments.id"), nullable=False, index=True
    )
    assigned_officer_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), nullable=True, index=True
    )
    status: Mapped[str] = mapped_column(
        String(40), nullable=False, default="DRAFT", server_default="DRAFT"
    )
    request_details: Mapped[str] = mapped_column(Text, nullable=False)
    required_documents: Mapped[list[str]] = mapped_column(
        JSON, nullable=False, default=list
    )
    due_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    submitted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    service: Mapped["GovernmentService"] = relationship("GovernmentService")
    department: Mapped["Department"] = relationship("Department")
    citizen: Mapped["User"] = relationship("User", foreign_keys=[citizen_user_id])
    assigned_officer: Mapped["User | None"] = relationship(
        "User", foreign_keys=[assigned_officer_id]
    )
