from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator


class DepartmentFields(BaseModel):
    department_name: str = Field(min_length=2, max_length=150)
    description: str | None = Field(default=None, max_length=10_000)

    @field_validator("department_name")
    @classmethod
    def normalize_department_name(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("Department name must not be blank")
        return normalized

    @field_validator("description")
    @classmethod
    def normalize_description(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        return normalized or None


class DepartmentCreate(DepartmentFields):
    pass


class DepartmentUpdate(DepartmentFields):
    is_active: bool = True


class DepartmentResponse(BaseModel):
    id: int
    department_name: str
    description: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DepartmentSummary(BaseModel):
    id: int
    department_name: str
    description: str | None
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class ServiceFields(BaseModel):
    department_id: int = Field(gt=0)
    name: str = Field(min_length=2, max_length=200)
    category: str = Field(min_length=2, max_length=100)
    description: str = Field(min_length=1, max_length=10_000)
    eligibility_information: str = Field(min_length=1, max_length=10_000)
    required_documents: list[str] = Field(max_length=100)
    application_procedure: str = Field(min_length=1, max_length=10_000)
    source_url: HttpUrl

    @field_validator(
        "name",
        "category",
        "description",
        "eligibility_information",
        "application_procedure",
    )
    @classmethod
    def normalize_text(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized:
            raise ValueError("This field must not be blank")
        return normalized

    @field_validator("required_documents")
    @classmethod
    def normalize_documents(cls, documents: list[str]) -> list[str]:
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


class ServiceCreate(ServiceFields):
    pass


class ServiceUpdate(ServiceFields):
    is_active: bool = True


class GovernmentServiceResponse(BaseModel):
    id: int
    department_id: int
    department: DepartmentSummary
    name: str
    category: str
    description: str
    eligibility_information: str
    required_documents: list[str]
    application_procedure: str
    source_url: str
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ServiceDirectoryHistoryResponse(BaseModel):
    id: int
    changed_by_user_id: int
    action: str
    snapshot: dict
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
