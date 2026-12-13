from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Notification(Base):
    __tablename__ = "notifications"
    __table_args__ = (
        CheckConstraint(
            "(complaint_id IS NOT NULL AND scheme_application_id IS NULL "
            "AND service_request_id IS NULL) OR "
            "(complaint_id IS NULL AND scheme_application_id IS NOT NULL "
            "AND service_request_id IS NULL) OR "
            "(complaint_id IS NULL AND scheme_application_id IS NULL "
            "AND service_request_id IS NOT NULL)",
            name="ck_notifications_single_subject",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    complaint_id: Mapped[int | None] = mapped_column(
        ForeignKey("complaints.id", ondelete="CASCADE"), nullable=True, index=True
    )
    scheme_application_id: Mapped[int | None] = mapped_column(
        ForeignKey("scheme_applications.id"), nullable=True, index=True
    )
    service_request_id: Mapped[int | None] = mapped_column(
        ForeignKey("service_requests.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    event_key: Mapped[str] = mapped_column(
        String(100), nullable=False, unique=True, index=True
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    is_read: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    user: Mapped["User"] = relationship("User", back_populates="notifications")
    complaint: Mapped["Complaint"] = relationship("Complaint")
    scheme_application: Mapped["SchemeApplication | None"] = relationship(
        "SchemeApplication"
    )
    service_request: Mapped["ServiceRequest | None"] = relationship(
        "ServiceRequest"
    )
