from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class SchemeApplicationDocumentHistory(Base):
    __tablename__ = "scheme_application_document_history"
    __table_args__ = (
        CheckConstraint(
            "event_type IN ('uploaded', 'replacement_submitted', 'downloaded', "
            "'withdrawn', 'verified', 'rejected')",
            name="ck_scheme_application_document_history_event_type",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    document_id: Mapped[int] = mapped_column(
        ForeignKey("scheme_application_documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    actor_user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
        index=True,
    )
    event_type: Mapped[str] = mapped_column(String(40), nullable=False)
    from_status: Mapped[str | None] = mapped_column(String(32))
    to_status: Mapped[str | None] = mapped_column(String(32))
    related_document_id: Mapped[int | None] = mapped_column(
        ForeignKey("scheme_application_documents.id"),
        nullable=True,
    )
    remark: Mapped[str | None] = mapped_column(String(2_000))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
