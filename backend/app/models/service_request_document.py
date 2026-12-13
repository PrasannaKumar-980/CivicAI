from datetime import datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class ServiceRequestDocument(Base):
    __tablename__ = "service_request_documents"
    __table_args__ = (
        CheckConstraint(
            "security_scan_status IN ('NOT_CONFIGURED', 'CLEAN', 'ERROR')",
            name="ck_service_request_documents_scan_status",
        ),
        CheckConstraint(
            "size_bytes > 0",
            name="ck_service_request_documents_positive_size",
        ),
        Index("ix_service_request_documents_service_request_id", "service_request_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    service_request_id: Mapped[int] = mapped_column(
        ForeignKey("service_requests.id", ondelete="CASCADE"),
        nullable=False,
    )
    uploaded_by_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False
    )
    storage_key: Mapped[str] = mapped_column(
        String(80), nullable=False, unique=True
    )
    document_type: Mapped[str] = mapped_column(String(120), nullable=False)
    file_extension: Mapped[str] = mapped_column(String(10), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    security_scan_status: Mapped[str] = mapped_column(String(24), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
