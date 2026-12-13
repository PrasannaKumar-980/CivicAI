import csv
from dataclasses import dataclass
from datetime import date, datetime, timezone
from io import StringIO
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Department, User
from app.routers.users import require_roles
from app.schemas.government_intelligence import (
    ComplaintAnalytics,
    DepartmentAnalytics,
    GovernmentInsights,
    GovernmentTrends,
    IntelligenceOverview,
    SchemeAnalytics,
    ServiceRequestAnalytics,
)
from app.services.ai_insights import generate_government_insights
from app.services.government_analytics import (
    get_complaint_analytics,
    get_department_analytics,
    get_government_trends,
    get_intelligence_overview,
    get_scheme_analytics,
    get_service_request_analytics,
    validate_filters,
)

router = APIRouter()


@dataclass(frozen=True)
class IntelligenceFilters:
    date_from: date | None
    date_to: date | None
    status: str | None
    department_id: int | None
    granularity: Literal["daily", "monthly"]


def get_intelligence_filters(
    _admin: User = Depends(require_roles("admin")),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    record_status: str | None = Query(default=None, max_length=50, alias="status"),
    department_id: int | None = Query(default=None, ge=1),
    granularity: Literal["daily", "monthly"] = Query(default="monthly"),
    db: Session = Depends(get_db),
) -> IntelligenceFilters:
    try:
        validate_filters(
            date_from=date_from,
            date_to=date_to,
            status=record_status,
            department_id=department_id,
            granularity=granularity,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc
    if department_id is not None and db.get(Department, department_id) is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Unknown department_id.",
        )
    return IntelligenceFilters(
        date_from=date_from,
        date_to=date_to,
        status=record_status,
        department_id=department_id,
        granularity=granularity,
    )


@router.get("/overview", response_model=IntelligenceOverview)
def intelligence_overview(
    filters: IntelligenceFilters = Depends(get_intelligence_filters),
    db: Session = Depends(get_db),
) -> IntelligenceOverview:
    return get_intelligence_overview(
        db,
        date_from=filters.date_from,
        date_to=filters.date_to,
        status=filters.status,
        department_id=filters.department_id,
    )


@router.get("/complaints", response_model=ComplaintAnalytics)
def complaint_analytics(
    filters: IntelligenceFilters = Depends(get_intelligence_filters),
    db: Session = Depends(get_db),
) -> ComplaintAnalytics:
    return get_complaint_analytics(
        db,
        date_from=filters.date_from,
        date_to=filters.date_to,
        status=filters.status,
        department_id=filters.department_id,
        granularity=filters.granularity,
    )


@router.get("/schemes", response_model=SchemeAnalytics)
def scheme_analytics(
    filters: IntelligenceFilters = Depends(get_intelligence_filters),
    db: Session = Depends(get_db),
) -> SchemeAnalytics:
    return get_scheme_analytics(
        db,
        date_from=filters.date_from,
        date_to=filters.date_to,
        status=filters.status,
        department_id=filters.department_id,
        granularity=filters.granularity,
    )


@router.get("/service-requests", response_model=ServiceRequestAnalytics)
def service_request_analytics(
    filters: IntelligenceFilters = Depends(get_intelligence_filters),
    db: Session = Depends(get_db),
) -> ServiceRequestAnalytics:
    return get_service_request_analytics(
        db,
        date_from=filters.date_from,
        date_to=filters.date_to,
        status=filters.status,
        department_id=filters.department_id,
        granularity=filters.granularity,
    )


@router.get("/departments", response_model=DepartmentAnalytics)
def department_analytics(
    filters: IntelligenceFilters = Depends(get_intelligence_filters),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> DepartmentAnalytics:
    return get_department_analytics(
        db,
        date_from=filters.date_from,
        date_to=filters.date_to,
        status=filters.status,
        department_id=filters.department_id,
        granularity=filters.granularity,
        limit=limit,
        offset=offset,
    )


@router.get("/trends", response_model=GovernmentTrends)
def government_trends(
    filters: IntelligenceFilters = Depends(get_intelligence_filters),
    db: Session = Depends(get_db),
) -> GovernmentTrends:
    return get_government_trends(
        db,
        date_from=filters.date_from,
        date_to=filters.date_to,
        status=filters.status,
        department_id=filters.department_id,
        granularity=filters.granularity,
    )


@router.get("/ai-insights", response_model=GovernmentInsights)
def ai_insights(
    filters: IntelligenceFilters = Depends(get_intelligence_filters),
    db: Session = Depends(get_db),
) -> GovernmentInsights:
    return generate_government_insights(
        db,
        date_from=filters.date_from,
        date_to=filters.date_to,
        status=filters.status,
        department_id=filters.department_id,
    )


def _csv_safe(value: str | int | float) -> str | int | float:
    if isinstance(value, str) and (
        value.lstrip().startswith(("=", "+", "-", "@"))
        or value.startswith(("\t", "\r"))
    ):
        return f"'{value}"
    return value


@router.get("/reports")
def intelligence_report(
    filters: IntelligenceFilters = Depends(get_intelligence_filters),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    complaints = get_complaint_analytics(
        db,
        date_from=filters.date_from,
        date_to=filters.date_to,
        status=filters.status,
        department_id=filters.department_id,
        granularity=filters.granularity,
    )
    schemes = get_scheme_analytics(
        db,
        date_from=filters.date_from,
        date_to=filters.date_to,
        status=filters.status,
        department_id=filters.department_id,
        granularity=filters.granularity,
    )
    requests = get_service_request_analytics(
        db,
        date_from=filters.date_from,
        date_to=filters.date_to,
        status=filters.status,
        department_id=filters.department_id,
        granularity=filters.granularity,
    )
    department_stats = get_department_analytics(
        db,
        date_from=filters.date_from,
        date_to=filters.date_to,
        status=filters.status,
        department_id=filters.department_id,
        granularity=filters.granularity,
        limit=100,
        offset=0,
    )
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(("module", "metric", "group", "value"))
    for module, data, group_metric, groups, statuses in (
        (
            "complaints",
            (
                ("total", complaints.total),
                ("pending", complaints.pending),
                ("in_progress", complaints.in_progress),
                ("resolved", complaints.resolved),
            ),
            "category_count",
            complaints.categories,
            complaints.statuses,
        ),
        (
            "scheme_applications",
            (
                ("total", schemes.total),
                ("pending", schemes.pending),
                ("approved", schemes.approved),
                ("rejected", schemes.rejected),
            ),
            "scheme_count",
            schemes.by_scheme,
            schemes.statuses,
        ),
        (
            "service_requests",
            (
                ("total", requests.total),
                ("pending", requests.pending),
                ("completed", requests.completed),
                ("rejected", requests.rejected),
                ("overdue", requests.overdue),
                ("average_processing_days", requests.average_processing_days),
                ("processing_samples", requests.processing_samples),
            ),
            "department_count",
            requests.by_department,
            requests.statuses,
        ),
    ):
        for metric, value in data:
            if value is not None:
                writer.writerow((_csv_safe(module), _csv_safe(metric), "", value))
        for item in groups:
            writer.writerow(
                (_csv_safe(module), _csv_safe(group_metric), _csv_safe(item.name), item.count)
            )
        for item in statuses:
            writer.writerow(
                (_csv_safe(module), "status_count", _csv_safe(item.name), item.count)
            )
    for department in department_stats.departments:
        department_name = _csv_safe(department.department_name)
        for metric, value in (
            ("total_workload", department.total_workload),
            ("pending_requests", department.pending_requests),
            ("completed_requests", department.completed_requests),
            ("rejected_requests", department.rejected_requests),
            ("overdue_requests", department.overdue_requests),
            ("completion_rate", department.completion_rate),
            ("average_processing_days", department.average_processing_days),
        ):
            if value is not None:
                writer.writerow(
                    ("departments", _csv_safe(metric), department_name, value)
                )
    output.seek(0)
    filename_date = datetime.now(timezone.utc).date().isoformat()
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": (
                f'attachment; filename="civicai-intelligence-{filename_date}.csv"'
            )
        },
    )
