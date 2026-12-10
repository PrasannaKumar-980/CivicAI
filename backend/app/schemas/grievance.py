from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

ComplaintStatus = Literal[
    "pending", "under_review", "in_progress", "resolved", "rejected", "closed"
]
ComplaintPriority = Literal["low", "medium", "high", "urgent"]


class GrievanceCreate(BaseModel):
    title: str = Field(min_length=5, max_length=200)
    description: str = Field(min_length=10, max_length=10_000)


class GrievanceStatusUpdate(BaseModel):
    status: ComplaintStatus


class DepartmentSummary(BaseModel):
    id: int
    department_name: str

    model_config = {"from_attributes": True}


class GrievanceResponse(BaseModel):
    id: int
    tracking_number: str
    title: str
    description: str
    category: str | None
    priority: ComplaintPriority
    status: ComplaintStatus
    department: DepartmentSummary | None
    recommended_department: DepartmentSummary | None
    assigned_officer_id: int | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class GrievanceHistoryResponse(BaseModel):
    id: int
    complaint_id: int
    from_status: str | None
    to_status: ComplaintStatus
    changed_by_user_id: int
    created_at: datetime

    model_config = {"from_attributes": True}
