from datetime import datetime
from uuid import uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def generate_application_reference_number() -> str:
    return f"SCA-{uuid4().hex.upper()}"


class SchemeApplication(Base):
    __tablename__ = "scheme_applications"
    __table_args__ = (
        CheckConstraint(
            "status IN ("
            "'DRAFT', 'SUBMITTED', 'UNDER_REVIEW', "
            "'ADDITIONAL_INFORMATION_REQUIRED', 'APPROVED', 'REJECTED'"
            ")",
            name="ck_scheme_applications_status",
        ),
        Index("ix_scheme_applications_status", "status"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    reference_number: Mapped[str] = mapped_column(
        String(40),
        nullable=False,
        unique=True,
        default=generate_application_reference_number,
    )
    citizen_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False, index=True
    )
    scheme_id: Mapped[int] = mapped_column(
        ForeignKey("government_schemes.id"), nullable=False, index=True
    )
    assigned_officer_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"), nullable=True, index=True
    )
    status: Mapped[str] = mapped_column(
        String(40), nullable=False, default="DRAFT", server_default="DRAFT"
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

    scheme: Mapped["GovernmentScheme"] = relationship("GovernmentScheme")
