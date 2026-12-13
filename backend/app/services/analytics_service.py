from collections import Counter
from datetime import date, datetime, time, timezone
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models import Complaint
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


def _date_bounds(
    date_from: date | None,
    date_to: date | None,
) -> tuple[datetime | None, datetime | None]:
    start = (
        datetime.combine(date_from, time.min, tzinfo=timezone.utc)
        if date_from
        else None
    )
    end = (
        datetime.combine(date_to, time.max, tzinfo=timezone.utc)
        if date_to
        else None
    )
    return start, end


def _complaints_for_analytics(
    db: Session,
    *,
    date_from: date | None,
    date_to: date | None,
    status: str | None,
    category: str | None,
    priority: str | None,
    department_id: int | None,
) -> list[Complaint]:
    start, end = _date_bounds(date_from, date_to)
    query = select(Complaint).options(
        selectinload(Complaint.department),
        selectinload(Complaint.recommended_department),
    )
    if start is not None:
        query = query.where(Complaint.created_at >= start)
    if end is not None:
        query = query.where(Complaint.created_at <= end)
    if status is not None:
        query = query.where(Complaint.status == status)
    if category is not None:
        query = query.where(Complaint.category == category)
    if priority is not None:
        query = query.where(Complaint.priority == priority)
    if department_id is not None:
        query = query.where(
            (Complaint.department_id == department_id)
            | (
                (Complaint.department_id.is_(None))
                & (Complaint.recommended_department_id == department_id)
            )
        )
    return list(db.scalars(query))


def _counts(values: list[str]) -> list[AnalyticsCount]:
    counter = Counter(values)
    return [
        AnalyticsCount(name=name, count=count)
        for name, count in sorted(counter.items(), key=lambda item: (-item[1], item[0]))
    ]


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
    if date_from is not None and date_to is not None and date_from > date_to:
        raise ValueError("date_from cannot be after date_to")
    complaints = _complaints_for_analytics(
        db,
        date_from=date_from,
        date_to=date_to,
        status=status,
        category=category,
        priority=priority,
        department_id=department_id,
    )

    status_counts = Counter(complaint.status for complaint in complaints)
    categories = [
        complaint.category or "Unclassified"
        for complaint in complaints
    ]
    priorities = [
        complaint.priority or "unknown"
        for complaint in complaints
    ]

    departments: list[str] = []
    for complaint in complaints:
        if complaint.department is not None:
            departments.append(complaint.department.department_name)
        elif complaint.recommended_department is not None:
            departments.append(complaint.recommended_department.department_name)
        else:
            departments.append("Unassigned")

    total = len(complaints)
    resolved = status_counts["resolved"]
    resolution_rate = round((resolved / total * 100) if total else 0, 1)
    summary = AnalyticsSummary(
        total=total,
        pending=status_counts["pending"],
        under_review=status_counts["under_review"],
        in_progress=status_counts["in_progress"],
        resolved=resolved,
        rejected=status_counts["rejected"],
        closed=status_counts["closed"],
        resolution_rate=resolution_rate,
    )

    trend_counts: Counter[str] = Counter()
    for complaint in complaints:
        created = complaint.created_at
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        period_format = "%Y-%m-%d" if granularity == "daily" else "%Y-%m"
        period = created.astimezone(timezone.utc).strftime(period_format)
        trend_counts[period] += 1

    trends = [
        AnalyticsTrend(period=period, count=count)
        for period, count in sorted(trend_counts.items())
    ]
    department_counts = _counts(departments)
    category_counts = _counts(categories)
    priority_counts = _counts(priorities)
    status_breakdown = [
        AnalyticsCount(name=status_name, count=status_counts[status_name])
        for status_name in VALID_STATUSES
    ]

    busiest_department = department_counts[0].name if department_counts else "None"
    busiest_category = category_counts[0].name if category_counts else "None"
    high_priority = sum(
        item.count
        for item in priority_counts
        if item.name in {"high", "urgent"}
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
        departments=department_counts,
        categories=category_counts,
        priorities=priority_counts,
        status_breakdown=status_breakdown,
        trends=trends,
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
