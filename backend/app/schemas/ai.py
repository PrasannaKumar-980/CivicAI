from typing import Literal

from pydantic import BaseModel


class GeminiStatusResponse(BaseModel):
    provider: Literal["gemini"]
    configured: bool
    model: str
    connectivity: Literal["not_checked"]


class GeminiSampleResponse(BaseModel):
    model: str
    response: str
