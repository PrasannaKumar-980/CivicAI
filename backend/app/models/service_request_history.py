from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class ServiceRequestHistory(Base):
    __tablename__ = "service_request_history"
    __table_args__ = (
        CheckConstraint(
            "event_type IN ('created', 'submitted', 'assigned', 'status_updated', "
            "'additional_information_requested', "
            "'additional_information_received', 'document_uploaded', "
            "'document_downloaded')",
            name="ck_service_request_history_event_type",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    service_request_id: Mapped[int] = mapped_column(
        ForeignKey("service_requests.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    changed_by_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), nullable=False, index=True
    )
    event_type: Mapped[str] = mapped_column(String(50), nullable=False)
    from_status: Mapped[str | None] = mapped_column(String(40))
    to_status: Mapped[str | None] = mapped_column(String(40))
    public_message: Mapped[str | None] = mapped_column(String(4_000))
    internal_remark: Mapped[str | None] = mapped_column(String(2_000))
    related_document_id: Mapped[int | None] = mapped_column(
        ForeignKey("service_request_documents.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
