from datetime import date, datetime, timedelta, timezone
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl, computed_field, field_validator

SCHEME_VERIFICATION_MAX_AGE_DAYS = 180
VerificationStatus = Literal["verified", "outdated", "unverified"]


class SchemeFields(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    category: str = Field(min_length=2, max_length=100)
    description: str = Field(min_length=1, max_length=10_000)
    eligibility_criteria: str = Field(min_length=1, max_length=10_000)
    required_documents: list[str] = Field(max_length=100)
    application_procedure: str = Field(min_length=1, max_length=10_000)
    source_url: HttpUrl
    last_verified_at: date | None

    @field_validator(
        "name",
        "category",
        "description",
        "eligibility_criteria",
        "application_procedure",
    )
    @classmethod
    def strip_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("This field must not be blank")
        return normalized

    @field_validator("required_documents")
    @classmethod
    def validate_documents(cls, documents: list[str]) -> list[str]:
        normalized = [document.strip() for document in documents]
        if any(not document for document in normalized):
            raise ValueError("Required document names must not be blank")
        return normalized

    @field_validator("source_url")
    @classmethod
    def require_https_source(cls, source_url: HttpUrl) -> HttpUrl:
        if source_url.scheme != "https":
            raise ValueError("Official source URLs must use HTTPS")
        return source_url

    @field_validator("last_verified_at")
    @classmethod
    def reject_future_verification_date(cls, verified_at: date | None) -> date | None:
        if verified_at is not None and verified_at > datetime.now(timezone.utc).date():
            raise ValueError("Verification date cannot be in the future")
        return verified_at


class SchemeCreate(SchemeFields):
    pass


class SchemeUpdate(SchemeFields):
    is_active: bool


class SchemeResponse(BaseModel):
    id: int
    name: str
    category: str
    description: str
    eligibility_criteria: str
    required_documents: list[str]
    application_procedure: str
    source_url: str
    last_verified_at: date | None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

    @computed_field
    @property
    def verification_status(self) -> VerificationStatus:
        if self.last_verified_at is None:
            return "unverified"
        cutoff = (
            datetime.now(timezone.utc).date()
            - timedelta(days=SCHEME_VERIFICATION_MAX_AGE_DAYS)
        )
        return "outdated" if self.last_verified_at < cutoff else "verified"
