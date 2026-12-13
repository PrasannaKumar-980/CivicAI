from typing import Literal

from pydantic import BaseModel, Field


class AnalyticsCount(BaseModel):
    name: str
    count: int = Field(ge=0)


class AnalyticsTrend(BaseModel):
    period: str
    count: int = Field(ge=0)


class AnalyticsSummary(BaseModel):
    total: int = Field(ge=0)
    pending: int = Field(ge=0)
    under_review: int = Field(ge=0)
    in_progress: int = Field(ge=0)
    resolved: int = Field(ge=0)
    rejected: int = Field(ge=0)
    closed: int = Field(ge=0)
    resolution_rate: float = Field(ge=0, le=100)


class AnalyticsOverview(BaseModel):
    summary: AnalyticsSummary
    departments: list[AnalyticsCount]
    categories: list[AnalyticsCount]
    priorities: list[AnalyticsCount]
    status_breakdown: list[AnalyticsCount]
    trends: list[AnalyticsTrend]
    insights: list[str]
    filters: dict[str, str | int | None]
    granularity: Literal["daily", "monthly"]
