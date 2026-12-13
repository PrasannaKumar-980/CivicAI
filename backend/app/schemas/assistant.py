from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator


class AssistantRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(min_length=3, max_length=500)

    @field_validator("question")
    @classmethod
    def normalize_question(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 3:
            raise ValueError("Question must contain at least 3 non-whitespace characters")
        return normalized


class AssistantSource(BaseModel):
    title: str
    url: HttpUrl | None = None

    @field_validator("url")
    @classmethod
    def require_https_source(cls, url: HttpUrl | None) -> HttpUrl | None:
        if url is not None and url.scheme != "https":
            raise ValueError("Assistant source URLs must use HTTPS")
        return url


class AssistantResponse(BaseModel):
    answer: str = Field(min_length=1, max_length=2_000)
    sources: list[AssistantSource]
    response_status: Literal["grounded", "fallback"]
    disclaimer: str
