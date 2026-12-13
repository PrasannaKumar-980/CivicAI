from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Notification


def create_status_notification(
    db: Session,
    *,
    complaint_id: int,
    citizen_user_id: int,
    event_key: str,
    title: str,
    message: str,
) -> Notification | None:
    existing = db.scalar(
        select(Notification.id).where(Notification.event_key == event_key)
    )
    if existing is not None:
        return None

    notification = Notification(
        user_id=citizen_user_id,
        complaint_id=complaint_id,
        event_key=event_key,
        title=title,
        message=message,
        is_read=False,
    )
    db.add(notification)
    db.flush()
    return notification


def create_application_notification(
    db: Session,
    *,
    application_id: int,
    recipient_user_id: int,
    event_key: str,
    title: str,
    message: str,
) -> Notification | None:
    existing = db.scalar(
        select(Notification.id).where(Notification.event_key == event_key)
    )
    if existing is not None:
        return None

    notification = Notification(
        user_id=recipient_user_id,
        complaint_id=None,
        scheme_application_id=application_id,
        event_key=event_key,
        title=title,
        message=message,
        is_read=False,
    )
    db.add(notification)
    db.flush()
    return notification


def create_service_request_notification(
    db: Session,
    *,
    service_request_id: int,
    recipient_user_id: int,
    event_key: str,
    title: str,
    message: str,
) -> Notification | None:
    existing = db.scalar(
        select(Notification.id).where(Notification.event_key == event_key)
    )
    if existing is not None:
        return None

    notification = Notification(
        user_id=recipient_user_id,
        complaint_id=None,
        scheme_application_id=None,
        service_request_id=service_request_id,
        event_key=event_key,
        title=title,
        message=message,
        is_read=False,
    )
    db.add(notification)
    db.flush()
    return notification
