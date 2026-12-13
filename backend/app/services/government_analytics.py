from datetime import date, datetime, time, timedelta, timezone
from typing import Literal

from sqlalchemy import case, func, select, union
from sqlalchemy.orm import Session

from app.models import (
    Complaint,
    Department,
    GovernmentScheme,
    GovernmentService,
    SchemeApplication,
    SchemeApplicationDocument,
    ServiceRequest,
    ServiceRequestHistory,
    User,
)
from app.schemas.analytics import AnalyticsOverview
from app.schemas.government_intelligence import (
    ComplaintAnalytics,
    DepartmentAnalytics,
    DepartmentMetric,
    DepartmentTrend,
    GovernmentTrends,
    IntelligenceCount,
    IntelligenceOverview,
    IntelligenceTrend,
    OfficerWorkload,
    SchemeAnalytics,
    ServiceRequestAnalytics,
)
from app.services.analytics_service import get_analytics_overview

COMPLAINT_STATUSES = (
    "pending",
    "under_review",
    "in_progress",
    "resolved",
    "rejected",
    "closed",
)
SCHEME_STATUSES = (
    "SUBMITTED",
    "UNDER_REVIEW",
    "ADDITIONAL_INFORMATION_REQUIRED",
    "APPROVED",
    "REJECTED",
)
SERVICE_REQUEST_STATUSES = (
    "SUBMITTED",
    "UNDER_REVIEW",
    "ADDITIONAL_INFORMATION_REQUIRED",
    "RESUBMITTED",
    "IN_PROGRESS",
    "COMPLETED",
    "REJECTED",
)
SUPPORTED_STATUSES = frozenset(
    (*COMPLAINT_STATUSES, *SCHEME_STATUSES, *SERVICE_REQUEST_STATUSES)
)
ACTIVE_SCHEME_STATUSES = (
    "SUBMITTED",
    "UNDER_REVIEW",
    "ADDITIONAL_INFORMATION_REQUIRED",
)
ACTIVE_SERVICE_STATUSES = (
    "SUBMITTED",
    "UNDER_REVIEW",
    "ADDITIONAL_INFORMATION_REQUIRED",
    "RESUBMITTED",
    "IN_PROGRESS",
)
def validate_filters(
    *,
    date_from: date | None,
    date_to: date | None,
    status: str | None,
    department_id: int | None,
    granularity: Literal["daily", "monthly"],
) -> None:
    if granularity == "daily" and (date_from is None or date_to is None):
        raise ValueError("Daily trends require both date_from and date_to.")
    if date_from is not None and date_to is not None:
        if date_from > date_to:
            raise ValueError("date_from cannot be after date_to")
        max_days = 366 if granularity == "daily" else 366 * 5
        if (date_to - date_from).days >= max_days:
            raise ValueError(
                f"The selected date range cannot exceed {max_days} days."
            )
    if status is not None and status not in SUPPORTED_STATUSES:
        raise ValueError("Unsupported status filter.")
    if department_id is not None and department_id < 1:
        raise ValueError("department_id must be a positive integer.")


def _date_conditions(column, date_from: date | None, date_to: date | None) -> list:
    conditions = []
    if date_from is not None:
        conditions.append(
            column >= datetime.combine(date_from, time.min, tzinfo=timezone.utc)
        )
    if date_to is not None:
        conditions.append(
            column
            < datetime.combine(
                date_to + timedelta(days=1), time.min, tzinfo=timezone.utc
            )
        )
    return conditions


def _period_expression(
    db: Session,
    column,
    granularity: Literal["daily", "monthly"],
):
    if db.get_bind().dialect.name == "sqlite":
        return func.strftime(
            "%Y-%m-%d" if granularity == "daily" else "%Y-%m", column
        )
    format_string = "YYYY-MM-DD" if granularity == "daily" else "YYYY-MM"
    return func.to_char(func.timezone("UTC", column), format_string)


def _count(db: Session, model, conditions: list) -> int:
    return db.scalar(
        select(func.count()).select_from(model).where(*conditions)
    ) or 0


def _grouped_counts(db: Session, statement) -> list[IntelligenceCount]:
    return [
        IntelligenceCount(name=str(name), count=count)
        for name, count in db.execute(statement).all()
    ]


def _status_counts(
    db: Session,
    model,
    status_column,
    conditions: list,
    statuses: tuple[str, ...],
) -> list[IntelligenceCount]:
    found = {
        name: count
        for name, count in db.execute(
            select(status_column, func.count())
            .select_from(model)
            .where(*conditions)
            .group_by(status_column)
        ).all()
    }
    return [
        IntelligenceCount(name=name, count=found.get(name, 0))
        for name in statuses
    ]


def _trends(
    db: Session,
    model,
    date_column,
    conditions: list,
    granularity: Literal["daily", "monthly"],
) -> list[IntelligenceTrend]:
    period = _period_expression(db, date_column, granularity)
    return [
        IntelligenceTrend(period=label, count=count)
        for label, count in db.execute(
            select(period, func.count())
            .select_from(model)
            .where(*conditions)
            .group_by(period)
            .order_by(period)
        ).all()
        if label is not None
    ]


def _complaint_conditions(
    *,
    date_from: date | None,
    date_to: date | None,
    status: str | None,
    department_id: int | None,
) -> list:
    conditions = _date_conditions(Complaint.created_at, date_from, date_to)
    if status is not None:
        conditions.append(Complaint.status == status)
    if department_id is not None:
        conditions.append(
            (Complaint.department_id == department_id)
            | (
                Complaint.department_id.is_(None)
                & (Complaint.recommended_department_id == department_id)
            )
        )
    return conditions


def _scheme_conditions(
    *,
    date_from: date | None,
    date_to: date | None,
    status: str | None,
    department_id: int | None,
) -> list:
    conditions = [
        SchemeApplication.submitted_at.is_not(None),
        *_date_conditions(SchemeApplication.submitted_at, date_from, date_to),
    ]
    if status is not None:
        conditions.append(SchemeApplication.status == status)
    if department_id is not None:
        conditions.append(User.department_id == department_id)
    return conditions


def _scheme_statement(
    conditions: list,
    department_id: int | None,
):
    statement = select(SchemeApplication).where(*conditions)
    if department_id is not None:
        statement = statement.join(
            User, User.id == SchemeApplication.assigned_officer_id
        )
    return statement


def _service_request_conditions(
    *,
    date_from: date | None,
    date_to: date | None,
    status: str | None,
    department_id: int | None,
) -> list:
    conditions = [
        ServiceRequest.submitted_at.is_not(None),
        *_date_conditions(ServiceRequest.submitted_at, date_from, date_to),
    ]
    if status is not None:
        conditions.append(ServiceRequest.status == status)
    if department_id is not None:
        conditions.append(ServiceRequest.department_id == department_id)
    return conditions


def get_complaint_analytics(
    db: Session,
    *,
    date_from: date | None,
    date_to: date | None,
    status: str | None,
    department_id: int | None,
    granularity: Literal["daily", "monthly"],
) -> ComplaintAnalytics:
    overview: AnalyticsOverview = get_analytics_overview(
        db,
        date_from=date_from,
        date_to=date_to,
        status=status,
        department_id=department_id,
        granularity=granularity,
    )
    return ComplaintAnalytics(
        total=overview.summary.total,
        pending=overview.summary.pending + overview.summary.under_review,
        in_progress=overview.summary.in_progress,
        resolved=overview.summary.resolved,
        categories=[
            IntelligenceCount.model_validate(item.model_dump())
            for item in overview.categories
        ],
        departments=[
            IntelligenceCount.model_validate(item.model_dump())
            for item in overview.departments
        ],
        statuses=[
            IntelligenceCount.model_validate(item.model_dump())
            for item in overview.status_breakdown
        ],
        trends=[
            IntelligenceTrend.model_validate(item.model_dump())
            for item in overview.trends
        ],
    )


def get_scheme_analytics(
    db: Session,
    *,
    date_from: date | None,
    date_to: date | None,
    status: str | None,
    department_id: int | None,
    granularity: Literal["daily", "monthly"],
) -> SchemeAnalytics:
    conditions = _scheme_conditions(
        date_from=date_from,
        date_to=date_to,
        status=status,
        department_id=department_id,
    )
    statement = _scheme_statement(conditions, department_id)
    total = db.scalar(
        select(func.count()).select_from(statement.subquery())
    ) or 0
    statuses = _status_counts(
        db,
        SchemeApplication,
        SchemeApplication.status,
        conditions,
        SCHEME_STATUSES,
    ) if department_id is None else [
        IntelligenceCount(name=name, count=count)
        for name, count in db.execute(
            select(SchemeApplication.status, func.count())
            .select_from(SchemeApplication)
            .join(User, User.id == SchemeApplication.assigned_officer_id)
            .where(*conditions)
            .group_by(SchemeApplication.status)
        ).all()
    ]
    if department_id is not None:
        found_statuses = {item.name: item.count for item in statuses}
        statuses = [
            IntelligenceCount(name=name, count=found_statuses.get(name, 0))
            for name in SCHEME_STATUSES
        ]
    by_scheme_statement = (
        select(GovernmentScheme.name, func.count())
        .select_from(SchemeApplication)
        .join(GovernmentScheme, GovernmentScheme.id == SchemeApplication.scheme_id)
    )
    document_statement = (
        select(SchemeApplicationDocument.status, func.count())
        .select_from(SchemeApplicationDocument)
        .join(
            SchemeApplication,
            SchemeApplication.id == SchemeApplicationDocument.application_id,
        )
    )
    if department_id is not None:
        by_scheme_statement = by_scheme_statement.join(
            User, User.id == SchemeApplication.assigned_officer_id
        )
        document_statement = document_statement.join(
            User, User.id == SchemeApplication.assigned_officer_id
        )
    by_scheme = _grouped_counts(
        db,
        by_scheme_statement.where(*conditions)
        .group_by(GovernmentScheme.name)
        .order_by(func.count().desc(), GovernmentScheme.name)
        .limit(20),
    )
    document_statuses = _grouped_counts(
        db,
        document_statement.where(*conditions)
        .group_by(SchemeApplicationDocument.status)
        .order_by(SchemeApplicationDocument.status),
    )
    pending = sum(
        item.count for item in statuses if item.name in ACTIVE_SCHEME_STATUSES
    )
    return SchemeAnalytics(
        total=total,
        pending=pending,
        approved=next((x.count for x in statuses if x.name == "APPROVED"), 0),
        rejected=next((x.count for x in statuses if x.name == "REJECTED"), 0),
        by_scheme=by_scheme,
        statuses=statuses,
        document_statuses=document_statuses,
        trends=_scheme_trends(db, conditions, department_id, granularity),
    )


def _scheme_trends(
    db: Session,
    conditions: list,
    department_id: int | None,
    granularity: Literal["daily", "monthly"],
) -> list[IntelligenceTrend]:
    period = _period_expression(db, SchemeApplication.submitted_at, granularity)
    statement = select(period, func.count()).select_from(SchemeApplication)
    if department_id is not None:
        statement = statement.join(
            User, User.id == SchemeApplication.assigned_officer_id
        )
    return [
        IntelligenceTrend(period=label, count=count)
        for label, count in db.execute(
            statement.where(*conditions)
            .group_by(period)
            .order_by(period)
        ).all()
        if label is not None
    ]


def _completion_subquery():
    return (
        select(
            ServiceRequestHistory.service_request_id.label("request_id"),
            func.min(ServiceRequestHistory.created_at).label("completed_at"),
        )
        .where(
            ServiceRequestHistory.event_type == "status_updated",
            ServiceRequestHistory.to_status == "COMPLETED",
        )
        .group_by(ServiceRequestHistory.service_request_id)
        .subquery()
    )


def _processing_duration_expression(db: Session, completed_at):
    if db.get_bind().dialect.name == "sqlite":
        return (
            func.julianday(completed_at) - func.julianday(ServiceRequest.submitted_at)
        )
    return func.extract("epoch", completed_at - ServiceRequest.submitted_at) / 86400


def _average_processing_days(
    db: Session,
    conditions: list,
    now_utc: datetime,
) -> tuple[float | None, int]:
    completed = _completion_subquery()
    duration = _processing_duration_expression(db, completed.c.completed_at)
    value, count = db.execute(
        select(func.avg(duration), func.count())
        .select_from(ServiceRequest)
        .join(completed, completed.c.request_id == ServiceRequest.id)
        .where(
            *conditions,
            ServiceRequest.status == "COMPLETED",
            ServiceRequest.submitted_at.is_not(None),
            completed.c.completed_at > ServiceRequest.submitted_at,
            ServiceRequest.submitted_at <= now_utc,
            completed.c.completed_at <= now_utc,
        )
    ).one()
    return (round(float(value), 2) if value is not None else None, count)


def get_service_request_analytics(
    db: Session,
    *,
    date_from: date | None,
    date_to: date | None,
    status: str | None,
    department_id: int | None,
    granularity: Literal["daily", "monthly"],
    now: datetime | None = None,
) -> ServiceRequestAnalytics:
    conditions = _service_request_conditions(
        date_from=date_from,
        date_to=date_to,
        status=status,
        department_id=department_id,
    )
    total = _count(db, ServiceRequest, conditions)
    statuses = _status_counts(
        db,
        ServiceRequest,
        ServiceRequest.status,
        conditions,
        SERVICE_REQUEST_STATUSES,
    )
    if department_id is not None:
        found = {item.name: item.count for item in statuses}
        statuses = [
            IntelligenceCount(name=name, count=found.get(name, 0))
            for name in SERVICE_REQUEST_STATUSES
        ]
    active_conditions = [
        *conditions,
        ServiceRequest.status.in_(ACTIVE_SERVICE_STATUSES),
    ]
    now_utc = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    overdue = db.scalar(
        select(func.count())
        .select_from(ServiceRequest)
        .where(
            *active_conditions,
            ServiceRequest.due_at.is_not(None),
            ServiceRequest.due_at < now_utc,
        )
    ) or 0
    department_name = func.coalesce(Department.department_name, "Unassigned")
    by_department = _grouped_counts(
        db,
        select(department_name, func.count())
        .select_from(ServiceRequest)
        .join(Department, Department.id == ServiceRequest.department_id)
        .where(*conditions)
        .group_by(department_name)
        .order_by(func.count().desc(), department_name)
        .limit(20),
    )
    by_service = _grouped_counts(
        db,
        select(GovernmentService.name, func.count())
        .select_from(ServiceRequest)
        .join(GovernmentService, GovernmentService.id == ServiceRequest.service_id)
        .where(*conditions)
        .group_by(GovernmentService.name)
        .order_by(func.count().desc(), GovernmentService.name)
        .limit(20),
    )
    average_processing_days, processing_samples = _average_processing_days(
        db, conditions, now_utc
    )
    return ServiceRequestAnalytics(
        total=total,
        pending=sum(
            item.count for item in statuses if item.name in ACTIVE_SERVICE_STATUSES
        ),
        completed=next((x.count for x in statuses if x.name == "COMPLETED"), 0),
        rejected=next((x.count for x in statuses if x.name == "REJECTED"), 0),
        overdue=overdue,
        average_processing_days=average_processing_days,
        processing_samples=processing_samples,
        by_department=by_department,
        by_service=by_service,
        statuses=statuses,
        trends=_trends(
            db,
            ServiceRequest,
            ServiceRequest.submitted_at,
            conditions,
            granularity,
        ),
    )


def get_intelligence_overview(
    db: Session,
    *,
    date_from: date | None,
    date_to: date | None,
    status: str | None,
    department_id: int | None,
) -> IntelligenceOverview:
    complaints = get_analytics_overview(
        db,
        date_from=date_from,
        date_to=date_to,
        status=status,
        department_id=department_id,
        granularity="monthly",
    )
    schemes = get_scheme_analytics(
        db,
        date_from=date_from,
        date_to=date_to,
        status=status,
        department_id=department_id,
        granularity="monthly",
    )
    requests = get_service_request_analytics(
        db,
        date_from=date_from,
        date_to=date_to,
        status=status,
        department_id=department_id,
        granularity="monthly",
    )
    complaint_department = case(
        (Complaint.department_id.is_not(None), Complaint.department_id),
        else_=Complaint.recommended_department_id,
    )
    department_ids = union(
        select(complaint_department.label("department_id"))
        .where(
            *_complaint_conditions(
                date_from=date_from,
                date_to=date_to,
                status=status,
                department_id=department_id,
            ),
            complaint_department.is_not(None),
        ),
        select(User.department_id.label("department_id"))
        .select_from(SchemeApplication)
        .join(User, User.id == SchemeApplication.assigned_officer_id)
        .where(
            *_scheme_conditions(
                date_from=date_from,
                date_to=date_to,
                status=status,
                department_id=department_id,
            ),
            User.department_id.is_not(None),
        ),
        select(ServiceRequest.department_id.label("department_id"))
        .where(
            *_service_request_conditions(
                date_from=date_from,
                date_to=date_to,
                status=status,
                department_id=department_id,
            )
        ),
    ).subquery()
    departments_reporting = db.scalar(
        select(func.count()).select_from(department_ids)
    ) or 0
    pending_complaints = sum(
        item.count
        for item in complaints.status_breakdown
        if item.name in {"pending", "under_review", "in_progress"}
    )
    return IntelligenceOverview(
        complaints=complaints.summary.total,
        scheme_applications=schemes.total,
        service_requests=requests.total,
        pending_workload=pending_complaints + schemes.pending + requests.pending,
        departments_reporting=departments_reporting,
    )


def _grouped_department_values(db: Session, query) -> dict[int, int]:
    return {department_id: count for department_id, count in db.execute(query).all()}


def _department_request_rows(
    db: Session,
    conditions: list,
    now_utc: datetime,
) -> dict[int, dict[str, int]]:
    overdue_case = case(
        (
            ServiceRequest.status.in_(ACTIVE_SERVICE_STATUSES)
            & ServiceRequest.due_at.is_not(None)
            & (ServiceRequest.due_at < now_utc),
            1,
        ),
        else_=0,
    )
    rows = db.execute(
        select(
            ServiceRequest.department_id,
            ServiceRequest.status,
            func.count(),
            func.sum(overdue_case),
        )
        .where(*conditions)
        .group_by(ServiceRequest.department_id, ServiceRequest.status)
    ).all()
    result: dict[int, dict[str, int]] = {}
    for department_id, status, count, overdue in rows:
        metrics = result.setdefault(
            department_id,
            {"total": 0, "pending": 0, "completed": 0, "rejected": 0, "overdue": 0},
        )
        metrics["total"] += count
        if status in ACTIVE_SERVICE_STATUSES:
            metrics["pending"] += count
            metrics["overdue"] += overdue or 0
        elif status == "COMPLETED":
            metrics["completed"] += count
        elif status == "REJECTED":
            metrics["rejected"] += count
    return result


def _department_processing_averages(
    db: Session,
    conditions: list,
    now_utc: datetime,
) -> dict[int, float]:
    completed = _completion_subquery()
    duration = _processing_duration_expression(db, completed.c.completed_at)
    rows = db.execute(
        select(ServiceRequest.department_id, func.avg(duration))
        .select_from(ServiceRequest)
        .join(completed, completed.c.request_id == ServiceRequest.id)
        .where(
            *conditions,
            ServiceRequest.status == "COMPLETED",
            ServiceRequest.submitted_at.is_not(None),
            completed.c.completed_at > ServiceRequest.submitted_at,
            ServiceRequest.submitted_at <= now_utc,
            completed.c.completed_at <= now_utc,
        )
        .group_by(ServiceRequest.department_id)
    ).all()
    return {
        department_id: round(float(value), 2)
        for department_id, value in rows
        if value is not None
    }


def get_department_analytics(
    db: Session,
    *,
    date_from: date | None,
    date_to: date | None,
    status: str | None,
    department_id: int | None,
    granularity: Literal["daily", "monthly"],
    now: datetime | None = None,
    limit: int = 50,
    offset: int = 0,
) -> DepartmentAnalytics:
    complaint_conditions = _complaint_conditions(
        date_from=date_from,
        date_to=date_to,
        status=status,
        department_id=department_id,
    )
    scheme_conditions = _scheme_conditions(
        date_from=date_from,
        date_to=date_to,
        status=status,
        department_id=department_id,
    )
    request_conditions = _service_request_conditions(
        date_from=date_from,
        date_to=date_to,
        status=status,
        department_id=department_id,
    )
    complaint_department = case(
        (Complaint.department_id.is_not(None), Complaint.department_id),
        else_=Complaint.recommended_department_id,
    )
    complaints = _grouped_department_values(
        db,
        select(complaint_department, func.count())
        .where(*complaint_conditions, complaint_department.is_not(None))
        .group_by(complaint_department),
    )
    scheme_statement = (
        select(User.department_id, func.count())
        .select_from(SchemeApplication)
        .join(User, User.id == SchemeApplication.assigned_officer_id)
        .where(*scheme_conditions)
        .group_by(User.department_id)
    )
    schemes = _grouped_department_values(db, scheme_statement)
    now_utc = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    request_metrics = _department_request_rows(db, request_conditions, now_utc)
    processing_averages = _department_processing_averages(
        db, request_conditions, now_utc
    )

    department_filter = (
        (Department.id == department_id) if department_id is not None else True
    )
    department_total = db.scalar(
        select(func.count()).select_from(Department).where(department_filter)
    ) or 0
    departments = db.scalars(
        select(Department)
        .where(department_filter)
        .order_by(Department.department_name)
        .limit(limit)
        .offset(offset)
    ).all()
    department_metrics = []
    for department in departments:
        request = request_metrics.get(
            department.id,
            {"total": 0, "pending": 0, "completed": 0, "rejected": 0, "overdue": 0},
        )
        completion_rate = (
            round(request["completed"] / request["total"] * 100, 1)
            if request["total"]
            else 0
        )
        department_metrics.append(
            DepartmentMetric(
                department_id=department.id,
                department_name=department.department_name,
                complaints=complaints.get(department.id, 0),
                scheme_applications=schemes.get(department.id, 0),
                service_requests=request["total"],
                total_workload=(
                    complaints.get(department.id, 0)
                    + schemes.get(department.id, 0)
                    + request["total"]
                ),
                pending_requests=request["pending"],
                completed_requests=request["completed"],
                rejected_requests=request["rejected"],
                overdue_requests=request["overdue"],
                completion_rate=completion_rate,
                average_processing_days=processing_averages.get(department.id),
            )
        )

    complaint_workloads = (
        select(
            Complaint.assigned_officer_id.label("officer_id"),
            func.count().label("complaint_count"),
        )
        .where(*complaint_conditions, Complaint.assigned_officer_id.is_not(None))
        .group_by(Complaint.assigned_officer_id)
        .subquery()
    )
    scheme_workload_query = select(
        SchemeApplication.assigned_officer_id.label("officer_id"),
        func.count().label("application_count"),
    ).select_from(SchemeApplication)
    if department_id is not None:
        scheme_workload_query = scheme_workload_query.join(
            User, User.id == SchemeApplication.assigned_officer_id
        )
    scheme_workloads = (
        scheme_workload_query
        .where(
            *scheme_conditions,
            SchemeApplication.assigned_officer_id.is_not(None),
        )
        .group_by(SchemeApplication.assigned_officer_id)
        .subquery()
    )
    service_workloads = (
        select(
            ServiceRequest.assigned_officer_id.label("officer_id"),
            func.count().label("service_request_count"),
        )
        .where(*request_conditions, ServiceRequest.assigned_officer_id.is_not(None))
        .group_by(ServiceRequest.assigned_officer_id)
        .subquery()
    )
    complaint_count = func.coalesce(complaint_workloads.c.complaint_count, 0)
    application_count = func.coalesce(scheme_workloads.c.application_count, 0)
    service_request_count = func.coalesce(
        service_workloads.c.service_request_count, 0
    )
    total_officer_workload = (
        complaint_count + application_count + service_request_count
    )
    officer_query = (
        select(
            User.name,
            Department.department_name,
            complaint_count,
            application_count,
            service_request_count,
            total_officer_workload.label("total_workload"),
        )
        .select_from(User)
        .outerjoin(
            Department,
            Department.id == User.department_id,
        )
        .outerjoin(
            complaint_workloads,
            complaint_workloads.c.officer_id == User.id,
        )
        .outerjoin(
            scheme_workloads,
            scheme_workloads.c.officer_id == User.id,
        )
        .outerjoin(
            service_workloads,
            service_workloads.c.officer_id == User.id,
        )
        .where(User.role == "officer", total_officer_workload > 0)
    )
    if department_id is not None:
        officer_query = officer_query.where(User.department_id == department_id)
    officer_total = db.scalar(
        select(func.count()).select_from(officer_query.subquery())
    ) or 0
    officer_workloads = [
        OfficerWorkload(
            officer_name=name,
            department_name=department_name or "Unassigned",
            assigned_complaints=complaint_count,
            scheme_applications=application_count,
            service_requests=service_request_count,
            total_workload=total_workload,
        )
        for (
            name,
            department_name,
            complaint_count,
            application_count,
            service_request_count,
            total_workload,
        ) in db.execute(
            officer_query
            .order_by(total_officer_workload.desc(), User.name)
            .limit(limit)
            .offset(offset)
        ).all()
    ]

    period = _period_expression(db, ServiceRequest.submitted_at, granularity)
    completed_count = func.sum(case((ServiceRequest.status == "COMPLETED", 1), else_=0))
    trend_rows = db.execute(
        select(
            period,
            Department.id,
            Department.department_name,
            func.count(),
            completed_count,
        )
        .select_from(ServiceRequest)
        .join(Department, Department.id == ServiceRequest.department_id)
        .where(*request_conditions)
        .group_by(period, Department.id, Department.department_name)
        .order_by(period, Department.department_name)
    ).all()
    performance_trends = [
        DepartmentTrend(
            period=period_label,
            department_id=dept_id,
            department_name=dept_name,
            submitted=count,
            completed=completed,
        )
        for period_label, dept_id, dept_name, count, completed in trend_rows
        if period_label is not None
    ]
    return DepartmentAnalytics(
        departments=department_metrics,
        department_total=department_total,
        officer_workloads=officer_workloads,
        officer_total=officer_total,
        performance_trends=performance_trends,
    )


def get_government_trends(
    db: Session,
    *,
    date_from: date | None,
    date_to: date | None,
    status: str | None,
    department_id: int | None,
    granularity: Literal["daily", "monthly"],
) -> GovernmentTrends:
    complaint_conditions = _complaint_conditions(
        date_from=date_from,
        date_to=date_to,
        status=status,
        department_id=department_id,
    )
    scheme_conditions = _scheme_conditions(
        date_from=date_from,
        date_to=date_to,
        status=status,
        department_id=department_id,
    )
    request_conditions = _service_request_conditions(
        date_from=date_from,
        date_to=date_to,
        status=status,
        department_id=department_id,
    )
    return GovernmentTrends(
        complaints=_trends(
            db,
            Complaint,
            Complaint.created_at,
            complaint_conditions,
            granularity,
        ),
        scheme_applications=_scheme_trends(
            db, scheme_conditions, department_id, granularity
        ),
        service_requests=_trends(
            db,
            ServiceRequest,
            ServiceRequest.submitted_at,
            request_conditions,
            granularity,
        ),
    )
