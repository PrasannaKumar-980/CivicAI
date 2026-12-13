from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

ComplaintStatus = Literal[
    "pending", "under_review", "in_progress", "resolved", "rejected", "closed"
]
ComplaintPriority = Literal["low", "medium", "high", "urgent"]


class GrievanceCreate(BaseModel):
    title: str = Field(min_length=5, max_length=200)
    description: str = Field(min_length=10, max_length=10_000)

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 5:
            raise ValueError("Title must contain at least 5 non-whitespace characters")
        return normalized

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 10:
            raise ValueError(
                "Description must contain at least 10 non-whitespace characters"
            )
        return normalized


class GrievanceStatusUpdate(BaseModel):
    status: ComplaintStatus
    remark: str | None = Field(default=None, max_length=2_000)
    resolution_note: str | None = Field(default=None, max_length=10_000)

    @field_validator("remark", "resolution_note")
    @classmethod
    def normalize_optional_note(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None


class GrievanceAssignment(BaseModel):
    department_id: int = Field(gt=0)
    officer_id: int | None = Field(default=None, gt=0)
    remark: str | None = Field(default=None, max_length=2_000)


class ComplaintActionResponse(BaseModel):
    id: int
    complaint_id: int
    officer_id: int
    action_type: str
    from_status: str | None
    to_status: str | None
    remark: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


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
    resolution_note: str | None = None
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
