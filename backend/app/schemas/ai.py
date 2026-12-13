import re
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ComplaintCategory(StrEnum):
    WATER_SUPPLY = "Water Supply"
    ELECTRICITY = "Electricity"
    ROADS_INFRASTRUCTURE = "Roads and Infrastructure"
    SANITATION = "Sanitation"
    PUBLIC_HEALTH = "Public Health"
    AGRICULTURE = "Agriculture"
    EDUCATION = "Education"
    PENSIONS_WELFARE = "Pensions and Welfare"
    PUBLIC_SAFETY = "Public Safety"
    OTHER = "Other"


class ComplaintPriority(StrEnum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


_SENSITIVE_PATTERNS = (
    re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE),
    re.compile(r"\bCIV-[A-Z0-9]{6,}\b", re.IGNORECASE),
    re.compile(r"(?<!\w)\+?\d[\d\s().-]{7,}\d(?!\w)"),
    re.compile(r"\b(?:my name is|name:)\s+\S+", re.IGNORECASE),
    re.compile(r"\b(?:address|home address|located at):\s*\S+", re.IGNORECASE),
    re.compile(
        r"\b\d{1,6}\s+[A-Z0-9.' -]{1,60}\s"
        r"(?:street|st|road|rd|avenue|ave|lane|ln|drive|dr|boulevard|blvd)\b",
        re.IGNORECASE,
    ),
)


class ComplaintClassificationRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    complaint_text: str = Field(min_length=10, max_length=1_000)
    is_synthetic: Literal[True]

    @field_validator("complaint_text")
    @classmethod
    def validate_synthetic_text(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 10:
            raise ValueError("Synthetic complaint text must contain at least 10 characters")
        if any(pattern.search(normalized) for pattern in _SENSITIVE_PATTERNS):
            raise ValueError(
                "Remove personal contact details, names, and complaint tracking numbers."
            )
        return normalized


class ComplaintClassificationResponse(BaseModel):
    category: ComplaintCategory
    recommended_department: str
    priority: ComplaintPriority
    summary: str
    recommended_action: str
    confidence: float = Field(ge=0, le=1)
    processing_status: Literal["model", "fallback"]


class GeminiStatusResponse(BaseModel):
    provider: Literal["gemini"]
    configured: bool
    model: str
    connectivity: Literal["not_checked"]


class GeminiSampleResponse(BaseModel):
    model: str
    response: str
