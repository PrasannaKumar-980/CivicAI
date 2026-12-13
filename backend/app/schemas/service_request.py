from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


ServiceRequestStatus = Literal[
    "DRAFT",
    "SUBMITTED",
    "UNDER_REVIEW",
    "ADDITIONAL_INFORMATION_REQUIRED",
    "RESUBMITTED",
    "IN_PROGRESS",
    "COMPLETED",
    "REJECTED",
]
ReviewStatus = Literal[
    "UNDER_REVIEW",
    "IN_PROGRESS",
    "ADDITIONAL_INFORMATION_REQUIRED",
    "COMPLETED",
    "REJECTED",
]


class ServiceRequestCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    service_id: int = Field(gt=0)
    request_details: str = Field(min_length=1, max_length=4_000)

    @field_validator("request_details")
    @classmethod
    def normalize_request_details(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Request details must not be blank")
        return normalized


class ServiceRequestSummary(BaseModel):
    id: int
    reference_number: str
    service_id: int
    service_name: str
    department_name: str
    status: ServiceRequestStatus
    assigned_officer_name: str | None
    due_at: datetime | None
    created_at: datetime
    submitted_at: datetime | None
    updated_at: datetime


class ServiceRequestResponse(ServiceRequestSummary):
    request_details: str
    required_documents: list[str]


class ServiceRequestListResponse(BaseModel):
    items: list[ServiceRequestSummary]
    total: int = Field(ge=0)
    offset: int = Field(ge=0)
    limit: int = Field(ge=1)


class ServiceRequestStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: ReviewStatus
    public_message: str = Field(min_length=1, max_length=4_000)
    internal_remark: str | None = Field(default=None, max_length=2_000)

    @field_validator("public_message")
    @classmethod
    def normalize_public_message(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("A citizen-visible message is required")
        return normalized

    @field_validator("internal_remark")
    @classmethod
    def normalize_internal_remark(cls, value: str | None) -> str | None:
        normalized = value.strip() if value is not None else None
        return normalized or None


class ServiceRequestAdditionalInformationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    public_message: str = Field(min_length=1, max_length=4_000)
    internal_remark: str | None = Field(default=None, max_length=2_000)

    @field_validator("public_message")
    @classmethod
    def normalize_public_message(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("A citizen-visible request is required")
        return normalized

    @field_validator("internal_remark")
    @classmethod
    def normalize_internal_remark(cls, value: str | None) -> str | None:
        normalized = value.strip() if value is not None else None
        return normalized or None


class ServiceRequestAdditionalInformationResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str = Field(min_length=1, max_length=4_000)

    @field_validator("message")
    @classmethod
    def normalize_message(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("A response message is required")
        return normalized


class ServiceRequestAssignment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    officer_id: int = Field(gt=0)
    due_at: datetime | None = None
    internal_remark: str | None = Field(default=None, max_length=2_000)

    @field_validator("due_at")
    @classmethod
    def require_timezone_for_due_date(
        cls, value: datetime | None
    ) -> datetime | None:
        if value is not None and (
            value.tzinfo is None or value.utcoffset() is None
        ):
            raise ValueError("Due date must include a timezone")
        return value

    @field_validator("internal_remark")
    @classmethod
    def normalize_internal_remark(cls, value: str | None) -> str | None:
        normalized = value.strip() if value is not None else None
        return normalized or None


class ServiceRequestHistoryResponse(BaseModel):
    id: int
    event_type: str
    from_status: ServiceRequestStatus | None
    to_status: ServiceRequestStatus | None
    public_message: str | None
    internal_remark: str | None
    created_at: datetime


class ServiceRequestAdminHistoryResponse(ServiceRequestHistoryResponse):
    service_request_id: int
    reference_number: str
    actor_user_id: int
    actor_name: str
    actor_role: str


class ServiceRequestOfficerOption(BaseModel):
    id: int
    name: str
    department_id: int
    department_name: str


class ServiceRequestStatisticsResponse(BaseModel):
    total: int = Field(ge=0)
    pending: int = Field(ge=0)
    completed: int = Field(ge=0)
    rejected: int = Field(ge=0)
    overdue: int = Field(ge=0)


class ServiceRequestDocumentResponse(BaseModel):
    id: int
    document_type: str
    file_extension: str
    mime_type: str
    size_bytes: int = Field(gt=0)
    security_scan_status: Literal["NOT_CONFIGURED", "CLEAN", "ERROR"]
    created_at: datetime
