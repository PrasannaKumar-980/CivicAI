from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

DocumentStatus = Literal[
    "UPLOADED",
    "PENDING_REVIEW",
    "VERIFIED",
    "REJECTED",
    "WITHDRAWN",
]
DocumentSecurityScanStatus = Literal["NOT_CONFIGURED", "CLEAN", "ERROR"]
DocumentEventType = Literal[
    "uploaded",
    "replacement_submitted",
    "downloaded",
    "withdrawn",
    "verified",
    "rejected",
]


class StrictDocumentInput(BaseModel):
    model_config = ConfigDict(extra="forbid")


class DocumentReviewRequest(StrictDocumentInput):
    status: Literal["VERIFIED", "REJECTED"]
    remark: str | None = Field(default=None, max_length=2_000)

    @field_validator("remark")
    @classmethod
    def normalize_remark(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        if not normalized:
            raise ValueError("A review remark must not be blank")
        return normalized

    @model_validator(mode="after")
    def require_rejection_reason(self) -> "DocumentReviewRequest":
        if self.status == "REJECTED" and not self.remark:
            raise ValueError("A reason is required when rejecting a document")
        return self


class SchemeApplicationDocumentResponse(BaseModel):
    id: int
    application_id: int
    replaces_document_id: int | None
    document_type: str
    file_extension: str
    mime_type: str
    size_bytes: int
    status: DocumentStatus
    security_scan_status: DocumentSecurityScanStatus
    review_remark: str | None
    created_at: datetime
    updated_at: datetime


class SchemeApplicationDocumentHistoryResponse(BaseModel):
    id: int
    event_type: DocumentEventType
    from_status: DocumentStatus | None
    to_status: DocumentStatus | None
    related_document_id: int | None
    remark: str | None
    created_at: datetime


class AdminDocumentResponse(SchemeApplicationDocumentResponse):
    application_reference_number: str


class AdminDocumentActivityResponse(BaseModel):
    id: int
    document_id: int
    application_id: int
    application_reference_number: str
    document_type: str
    actor_user_id: int
    event_type: DocumentEventType
    from_status: DocumentStatus | None
    to_status: DocumentStatus | None
    related_document_id: int | None
    created_at: datetime


class AdminDocumentStatisticsResponse(BaseModel):
    total_documents: int
    status_counts: dict[str, int]
    security_scan_counts: dict[str, int]
