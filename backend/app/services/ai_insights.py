import json
import logging
from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator
from sqlalchemy.orm import Session

from app.schemas.government_intelligence import (
    GovernmentInsight,
    GovernmentInsights,
    IntelligenceTrend,
)
from app.services.gemini_service import GeminiServiceError, gemini_service
from app.services.government_analytics import (
    get_complaint_analytics,
    get_scheme_analytics,
    get_service_request_analytics,
)

logger = logging.getLogger(__name__)
MINIMUM_AI_GROUP_SIZE = 3
MAX_INSIGHT_CANDIDATES = 12


class ModelInsightSelection(BaseModel):
    model_config = ConfigDict(extra="forbid")

    selected_ids: list[Annotated[str, Field(min_length=1, max_length=64)]] = Field(
        max_length=3
    )

    @field_validator("selected_ids")
    @classmethod
    def unique_selection(cls, values: list[str]) -> list[str]:
        if len(set(values)) != len(values):
            raise ValueError("Selected insight identifiers must be unique.")
        return values


def _prompt_for(candidates: list[dict[str, str | int | float]]) -> str:
    safe_facts = [
        {"id": item["id"], "topic": item["topic"], "value": item["metric_value"]}
        for item in candidates
    ]
    return (
        "You are prioritizing precomputed government operations statistics for "
        "an administrative dashboard. Select at most three useful fact IDs from "
        "the supplied list. The facts contain only aggregate counts or durations. "
        "Do not infer causes, make policy or eligibility decisions, or create facts. "
        'Return exactly JSON: {"selected_ids":["existing-id"]}. '
        f"Aggregate facts: {json.dumps(safe_facts, separators=(',', ':'))}"
    )


def _candidates(
    db: Session,
    *,
    date_from: date | None,
    date_to: date | None,
    status: str | None,
    department_id: int | None,
) -> list[dict[str, str | int | float]]:
    complaints = get_complaint_analytics(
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
    pending_complaints = sum(
        item.count
        for item in complaints.statuses
        if item.name in {"pending", "under_review", "in_progress"}
    )
    requests = get_service_request_analytics(
        db,
        date_from=date_from,
        date_to=date_to,
        status=status,
        department_id=department_id,
        granularity="monthly",
    )
    pending_workload = pending_complaints + schemes.pending + requests.pending
    candidates: list[dict[str, str | int | float]] = []

    def add(
        identifier: str,
        topic: str,
        title: str,
        detail: str,
        value: int | float,
    ) -> None:
        candidates.append(
            {
                "id": identifier,
                "topic": topic,
                "title": title,
                "detail": detail,
                "metric_value": value,
            }
        )

    def add_volume_change(
        identifier: str,
        topic: str,
        title: str,
        trends: list[IntelligenceTrend],
    ) -> None:
        if len(trends) < 2:
            return
        midpoint = len(trends) // 2
        earlier = sum(item.count for item in trends[:midpoint])
        recent = sum(item.count for item in trends[midpoint:])
        if earlier >= MINIMUM_AI_GROUP_SIZE and recent > earlier:
            add(
                identifier,
                topic,
                title,
                (
                    f"Volume increased from {earlier} in the earlier observed "
                    f"periods to {recent} in the more recent observed periods."
                ),
                recent - earlier,
            )

    for identifier, topic, title, detail, value in (
        (
            "complaints_total",
            "complaints_total",
            "Complaint volume",
            f"{complaints.total} complaints match the selected filters.",
            complaints.total,
        ),
        (
            "scheme_applications_total",
            "scheme_application_volume",
            "Scheme applications",
            f"{schemes.total} submitted applications match the selected filters.",
            schemes.total,
        ),
        (
            "service_requests_total",
            "service_request_volume",
            "Service request volume",
            f"{requests.total} submitted service requests match the selected filters.",
            requests.total,
        ),
        (
            "pending_workload",
            "pending_workload",
            "Pending workload",
            f"{pending_workload} items are in active processing states.",
            pending_workload,
        ),
        (
            "overdue_requests",
            "overdue_requests",
            "Overdue requests",
            f"{requests.overdue} active service requests have an explicitly assigned due date that has passed.",
            requests.overdue,
        ),
    ):
        if value >= MINIMUM_AI_GROUP_SIZE:
            add(identifier, topic, title, detail, value)

    top_category = next(
        (item for item in complaints.categories if item.count >= MINIMUM_AI_GROUP_SIZE),
        None,
    )
    if top_category is not None:
        add(
            "top_complaint_category",
            "complaint_category_volume",
            "Frequently reported issue category",
            f"{top_category.name} is the most frequent category in the filtered aggregate ({top_category.count}).",
            top_category.count,
        )
    top_scheme = next(
        (item for item in schemes.by_scheme if item.count >= MINIMUM_AI_GROUP_SIZE),
        None,
    )
    if top_scheme is not None:
        add(
            "top_scheme_applications",
            "scheme_application_distribution",
            "Scheme application concentration",
            f"{top_scheme.name} has {top_scheme.count} submitted applications in the filtered aggregate.",
            top_scheme.count,
        )
    top_department = next(
        (item for item in requests.by_department if item.count >= MINIMUM_AI_GROUP_SIZE),
        None,
    )
    if top_department is not None:
        add(
            "top_service_request_department",
            "service_request_department_distribution",
            "Service request distribution",
            f"{top_department.name} has {top_department.count} submitted service requests in the filtered aggregate.",
            top_department.count,
        )
    if (
        requests.average_processing_days is not None
        and requests.processing_samples >= MINIMUM_AI_GROUP_SIZE
    ):
        add(
            "average_processing_time",
            "service_request_processing_time",
            "Service request processing time",
            (
                f"Average processing time is {requests.average_processing_days} days "
                f"across {requests.processing_samples} valid completed requests."
            ),
            requests.average_processing_days,
        )
    add_volume_change(
        "complaint_volume_increasing",
        "complaint_volume_change",
        "Complaint volume trend",
        complaints.trends,
    )
    add_volume_change(
        "scheme_applications_increasing",
        "scheme_application_volume_change",
        "Scheme application trend",
        schemes.trends,
    )
    add_volume_change(
        "service_requests_increasing",
        "service_request_volume_change",
        "Service request trend",
        requests.trends,
    )
    return candidates[:MAX_INSIGHT_CANDIDATES]


def _render_insights(
    candidates: list[dict[str, str | int | float]],
    selected_ids: list[str],
    generated_by: Literal["gemini_priority", "deterministic_fallback"],
) -> GovernmentInsights:
    by_id = {str(item["id"]): item for item in candidates}
    insights = [
        GovernmentInsight(
            id=identifier,
            title=str(by_id[identifier]["title"]),
            detail=str(by_id[identifier]["detail"]),
            metric_value=by_id[identifier]["metric_value"],
        )
        for identifier in selected_ids
    ]
    return GovernmentInsights(generated_by=generated_by, insights=insights)


def generate_government_insights(
    db: Session,
    *,
    date_from: date | None,
    date_to: date | None,
    status: str | None,
    department_id: int | None,
) -> GovernmentInsights:
    candidates = _candidates(
        db,
        date_from=date_from,
        date_to=date_to,
        status=status,
        department_id=department_id,
    )
    fallback_ids = [str(item["id"]) for item in candidates[:3]]
    if not candidates or not gemini_service.is_configured():
        return _render_insights(
            candidates, fallback_ids, "deterministic_fallback"
        )

    try:
        raw_response = gemini_service.generate_text(_prompt_for(candidates))
        selection = ModelInsightSelection.model_validate_json(raw_response)
        allowed_ids = {str(item["id"]) for item in candidates}
        if (
            not selection.selected_ids
            or any(identifier not in allowed_ids for identifier in selection.selected_ids)
        ):
            raise ValueError("Gemini selected an unavailable aggregate fact.")
    except (GeminiServiceError, ValidationError, ValueError):
        logger.warning("Gemini returned unavailable or invalid aggregate insight priorities")
        return _render_insights(
            candidates, fallback_ids, "deterministic_fallback"
        )

    return _render_insights(
        candidates, selection.selected_ids, "gemini_priority"
    )
