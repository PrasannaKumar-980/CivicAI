from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class SchemeApplicationDocument(Base):
    __tablename__ = "scheme_application_documents"
    __table_args__ = (
        CheckConstraint(
            "status IN ('UPLOADED', 'PENDING_REVIEW', 'VERIFIED', "
            "'REJECTED', 'WITHDRAWN')",
            name="ck_scheme_application_documents_status",
        ),
        CheckConstraint(
            "security_scan_status IN "
            "('NOT_CONFIGURED', 'CLEAN', 'ERROR')",
            name="ck_scheme_application_documents_scan_status",
        ),
        CheckConstraint(
            "size_bytes > 0",
            name="ck_scheme_application_documents_positive_size",
        ),
        UniqueConstraint(
            "replaces_document_id",
            name="uq_scheme_application_documents_replaces_document_id",
        ),
        Index(
            "ix_scheme_application_documents_application_id",
            "application_id",
        ),
        Index("ix_scheme_application_documents_status", "status"),
        Index(
            "ix_scheme_application_documents_uploaded_by_user_id",
            "uploaded_by_user_id",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    application_id: Mapped[int] = mapped_column(
        ForeignKey("scheme_applications.id", ondelete="CASCADE"),
        nullable=False,
    )
    uploaded_by_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
    )
    replaces_document_id: Mapped[int | None] = mapped_column(
        ForeignKey("scheme_application_documents.id"),
        nullable=True,
    )
    storage_key: Mapped[str] = mapped_column(
        String(80),
        nullable=False,
        unique=True,
    )
    document_type: Mapped[str] = mapped_column(String(120), nullable=False)
    file_extension: Mapped[str] = mapped_column(String(10), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    security_scan_status: Mapped[str] = mapped_column(
        String(24),
        nullable=False,
    )
    review_remark: Mapped[str | None] = mapped_column(String(2_000))
    reviewed_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id"),
        nullable=True,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )
