from datetime import datetime

from pydantic import BaseModel, Field


class NotificationResponse(BaseModel):
    id: int
    complaint_id: int | None
    scheme_application_id: int | None
    service_request_id: int | None
    title: str
    message: str
    is_read: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class NotificationUnreadResponse(BaseModel):
    unread_count: int = Field(ge=0)
