from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

ApplicationStatus = Literal[
    "DRAFT",
    "SUBMITTED",
    "UNDER_REVIEW",
    "ADDITIONAL_INFORMATION_REQUIRED",
    "APPROVED",
    "REJECTED",
]

ReviewStatus = Literal["UNDER_REVIEW", "APPROVED", "REJECTED"]
ApplicationEventType = Literal[
    "created",
    "submitted",
    "assigned",
    "status_updated",
    "additional_information_requested",
    "additional_information_received",
]


class StrictApplicationInput(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SchemeApplicationCreate(StrictApplicationInput):
    scheme_id: int = Field(gt=0)


class SchemeApplicationResponse(BaseModel):
    id: int
    reference_number: str
    scheme_id: int
    scheme_name: str
    required_documents: list[str]
    status: ApplicationStatus
    assigned_officer_id: int | None
    submitted_at: datetime | None
    created_at: datetime
    updated_at: datetime


class ApplicationHistoryResponse(BaseModel):
    id: int
    event_type: ApplicationEventType
    from_status: ApplicationStatus | None
    to_status: ApplicationStatus | None
    public_message: str | None
    internal_remark: str | None = None
    created_at: datetime


class ApplicationOfficerAssignment(StrictApplicationInput):
    officer_id: int = Field(gt=0)


class ApplicationReviewUpdate(StrictApplicationInput):
    status: ReviewStatus
    remark: str = Field(min_length=1, max_length=2_000)

    @field_validator("remark")
    @classmethod
    def normalize_remark(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("An officer remark is required")
        return normalized


class AdditionalInformationRequest(StrictApplicationInput):
    message: str = Field(min_length=1, max_length=4_000)
    internal_remark: str | None = Field(default=None, max_length=2_000)

    @field_validator("message", "internal_remark")
    @classmethod
    def normalize_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        if not normalized:
            raise ValueError("This field must not be blank")
        return normalized


class AdditionalInformationResponse(StrictApplicationInput):
    message: str = Field(min_length=1, max_length=4_000)

    @field_validator("message")
    @classmethod
    def normalize_message(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("A response is required")
        return normalized


class ApplicationOfficerOption(BaseModel):
    id: int
    name: str
    department_name: str | None
