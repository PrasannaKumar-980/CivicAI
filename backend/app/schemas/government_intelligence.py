from typing import Literal

from pydantic import BaseModel, Field


class IntelligenceCount(BaseModel):
    name: str
    count: int = Field(ge=0)


class IntelligenceTrend(BaseModel):
    period: str
    count: int = Field(ge=0)


class IntelligenceOverview(BaseModel):
    complaints: int = Field(ge=0)
    scheme_applications: int = Field(ge=0)
    service_requests: int = Field(ge=0)
    pending_workload: int = Field(ge=0)
    departments_reporting: int = Field(ge=0)


class ComplaintAnalytics(BaseModel):
    total: int = Field(ge=0)
    pending: int = Field(ge=0)
    in_progress: int = Field(ge=0)
    resolved: int = Field(ge=0)
    categories: list[IntelligenceCount]
    departments: list[IntelligenceCount]
    statuses: list[IntelligenceCount]
    trends: list[IntelligenceTrend]


class SchemeAnalytics(BaseModel):
    total: int = Field(ge=0)
    pending: int = Field(ge=0)
    approved: int = Field(ge=0)
    rejected: int = Field(ge=0)
    by_scheme: list[IntelligenceCount]
    statuses: list[IntelligenceCount]
    document_statuses: list[IntelligenceCount]
    trends: list[IntelligenceTrend]


class ServiceRequestAnalytics(BaseModel):
    total: int = Field(ge=0)
    pending: int = Field(ge=0)
    completed: int = Field(ge=0)
    rejected: int = Field(ge=0)
    overdue: int = Field(ge=0)
    average_processing_days: float | None = Field(default=None, ge=0)
    processing_samples: int = Field(ge=0)
    by_department: list[IntelligenceCount]
    by_service: list[IntelligenceCount]
    statuses: list[IntelligenceCount]
    trends: list[IntelligenceTrend]


class DepartmentMetric(BaseModel):
    department_id: int
    department_name: str
    complaints: int = Field(ge=0)
    scheme_applications: int = Field(ge=0)
    service_requests: int = Field(ge=0)
    total_workload: int = Field(ge=0)
    pending_requests: int = Field(ge=0)
    completed_requests: int = Field(ge=0)
    rejected_requests: int = Field(ge=0)
    overdue_requests: int = Field(ge=0)
    completion_rate: float = Field(ge=0, le=100)
    average_processing_days: float | None = Field(default=None, ge=0)


class OfficerWorkload(BaseModel):
    officer_name: str
    department_name: str
    assigned_complaints: int = Field(ge=0)
    scheme_applications: int = Field(ge=0)
    service_requests: int = Field(ge=0)
    total_workload: int = Field(ge=0)


class DepartmentTrend(BaseModel):
    period: str
    department_id: int
    department_name: str
    submitted: int = Field(ge=0)
    completed: int = Field(ge=0)


class DepartmentAnalytics(BaseModel):
    departments: list[DepartmentMetric]
    department_total: int = Field(ge=0)
    officer_workloads: list[OfficerWorkload]
    officer_total: int = Field(ge=0)
    performance_trends: list[DepartmentTrend]


class GovernmentTrends(BaseModel):
    complaints: list[IntelligenceTrend]
    scheme_applications: list[IntelligenceTrend]
    service_requests: list[IntelligenceTrend]


class GovernmentInsight(BaseModel):
    id: str
    title: str
    detail: str
    metric_value: int | float


class GovernmentInsights(BaseModel):
    advisory: Literal[True] = True
    generated_by: Literal["gemini_priority", "deterministic_fallback"]
    insights: list[GovernmentInsight]
    note: str = (
        "Gemini prioritizes allowlisted aggregate facts; CivicAI renders their "
        "verified wording. Advisory only; no official decisions are made."
    )
