from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from typing import Literal

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models import Complaint, Department
from app.schemas.analytics import (
    AnalyticsCount,
    AnalyticsOverview,
    AnalyticsSummary,
    AnalyticsTrend,
)

VALID_STATUSES = (
    "pending",
    "under_review",
    "in_progress",
    "resolved",
    "rejected",
    "closed",
)


@dataclass(frozen=True)
class ComplaintAggregateData:
    total: int
    status_counts: dict[str, int]
    departments: list[AnalyticsCount]
    categories: list[AnalyticsCount]
    priorities: list[AnalyticsCount]
    trends: list[AnalyticsTrend]


def _complaint_filters(
    *,
    date_from: date | None,
    date_to: date | None,
    status: str | None,
    category: str | None,
    priority: str | None,
    department_id: int | None,
) -> list:
    filters = []
    if date_from is not None:
        start = datetime.combine(date_from, time.min, tzinfo=timezone.utc)
        filters.append(Complaint.created_at >= start)
    if date_to is not None:
        end = datetime.combine(
            date_to + timedelta(days=1), time.min, tzinfo=timezone.utc
        )
        filters.append(Complaint.created_at < end)
    if status is not None:
        filters.append(Complaint.status == status)
    if category is not None:
        filters.append(Complaint.category == category)
    if priority is not None:
        filters.append(Complaint.priority == priority)
    if department_id is not None:
        filters.append(
            (Complaint.department_id == department_id)
            | (
                Complaint.department_id.is_(None)
                & (Complaint.recommended_department_id == department_id)
            )
        )
    return filters


def _period_expression(
    db: Session,
    column,
    granularity: Literal["daily", "monthly"],
):
    if db.get_bind().dialect.name == "sqlite":
        format_string = "%Y-%m-%d" if granularity == "daily" else "%Y-%m"
        return func.strftime(format_string, column)
    format_string = "YYYY-MM-DD" if granularity == "daily" else "YYYY-MM"
    return func.to_char(func.timezone("UTC", column), format_string)


def _group_counts(db: Session, statement) -> list[AnalyticsCount]:
    return [
        AnalyticsCount(name=name, count=count)
        for name, count in db.execute(statement).all()
    ]


def get_complaint_aggregate_data(
    db: Session,
    *,
    date_from: date | None = None,
    date_to: date | None = None,
    status: str | None = None,
    category: str | None = None,
    priority: str | None = None,
    department_id: int | None = None,
    granularity: Literal["daily", "monthly"] = "daily",
) -> ComplaintAggregateData:
    if date_from is not None and date_to is not None and date_from > date_to:
        raise ValueError("date_from cannot be after date_to")
    filters = _complaint_filters(
        date_from=date_from,
        date_to=date_to,
        status=status,
        category=category,
        priority=priority,
        department_id=department_id,
    )
    count = db.scalar(
        select(func.count()).select_from(Complaint).where(*filters)
    ) or 0
    status_rows = db.execute(
        select(Complaint.status, func.count())
        .where(*filters)
        .group_by(Complaint.status)
    ).all()
    status_counts = {name: value for name, value in status_rows}

    category_expr = func.coalesce(Complaint.category, "Unclassified")
    priority_expr = func.coalesce(Complaint.priority, "unknown")
    department_id_expr = case(
        (Complaint.department_id.is_not(None), Complaint.department_id),
        else_=Complaint.recommended_department_id,
    )
    department_name_expr = func.coalesce(Department.department_name, "Unassigned")
    departments = _group_counts(
        db,
        select(department_name_expr, func.count())
        .select_from(Complaint)
        .outerjoin(Department, Department.id == department_id_expr)
        .where(*filters)
        .group_by(department_name_expr)
        .order_by(func.count().desc(), department_name_expr),
    )
    categories = _group_counts(
        db,
        select(category_expr, func.count())
        .where(*filters)
        .group_by(category_expr)
        .order_by(func.count().desc(), category_expr),
    )
    priorities = _group_counts(
        db,
        select(priority_expr, func.count())
        .where(*filters)
        .group_by(priority_expr)
        .order_by(func.count().desc(), priority_expr),
    )
    period_expr = _period_expression(db, Complaint.created_at, granularity)
    trends = [
        AnalyticsTrend(period=period, count=value)
        for period, value in db.execute(
            select(period_expr, func.count())
            .where(*filters)
            .group_by(period_expr)
            .order_by(period_expr)
        ).all()
        if period is not None
    ]
    return ComplaintAggregateData(
        total=count,
        status_counts=status_counts,
        departments=departments,
        categories=categories,
        priorities=priorities,
        trends=trends,
    )


def get_analytics_overview(
    db: Session,
    *,
    date_from: date | None = None,
    date_to: date | None = None,
    status: str | None = None,
    category: str | None = None,
    priority: str | None = None,
    department_id: int | None = None,
    granularity: Literal["daily", "monthly"] = "daily",
) -> AnalyticsOverview:
    data = get_complaint_aggregate_data(
        db,
        date_from=date_from,
        date_to=date_to,
        status=status,
        category=category,
        priority=priority,
        department_id=department_id,
        granularity=granularity,
    )
    status_counts = data.status_counts
    total = data.total
    resolved = status_counts.get("resolved", 0)
    resolution_rate = round((resolved / total * 100) if total else 0, 1)
    summary = AnalyticsSummary(
        total=total,
        pending=status_counts.get("pending", 0),
        under_review=status_counts.get("under_review", 0),
        in_progress=status_counts.get("in_progress", 0),
        resolved=resolved,
        rejected=status_counts.get("rejected", 0),
        closed=status_counts.get("closed", 0),
        resolution_rate=resolution_rate,
    )
    status_breakdown = [
        AnalyticsCount(name=name, count=status_counts.get(name, 0))
        for name in VALID_STATUSES
    ]
    busiest_department = data.departments[0].name if data.departments else "None"
    busiest_category = data.categories[0].name if data.categories else "None"
    high_priority = sum(
        item.count for item in data.priorities if item.name in {"high", "urgent"}
    )
    insights = [
        (
            f"{busiest_department} has the largest department representation."
            if total
            else "No complaint records match the selected filters."
        ),
        (
            f"{busiest_category} is the most common category."
            if total
            else "Category insights will appear when data is available."
        ),
        (
            f"{resolution_rate}% of matching complaints are resolved."
            if total
            else "Resolution insights will appear when data is available."
        ),
        (
            f"{high_priority} matching complaints are high priority or urgent."
            if total
            else "Priority insights will appear when data is available."
        ),
    ]
    return AnalyticsOverview(
        summary=summary,
        departments=data.departments,
        categories=data.categories,
        priorities=data.priorities,
        status_breakdown=status_breakdown,
        trends=data.trends,
        insights=insights,
        filters={
            "date_from": date_from.isoformat() if date_from else None,
            "date_to": date_to.isoformat() if date_to else None,
            "status": status,
            "category": category,
            "priority": priority,
            "department_id": department_id,
        },
        granularity=granularity,
    )
