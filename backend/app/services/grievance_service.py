from collections.abc import Sequence
from dataclasses import dataclass
import re

from app.models import Department


@dataclass(frozen=True)
class Classification:
    category: str
    priority: str
    recommended_department: Department | None


_CATEGORIES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("water_supply", ("water", "pipeline", "tap", "drinking water")),
    ("sanitation", ("garbage", "waste", "sewer", "drain", "sanitation")),
    ("roads", ("road", "pothole", "street", "footpath", "traffic")),
    ("electricity", ("electricity", "power", "streetlight", "street light")),
    ("public_safety", ("crime", "theft", "violence", "unsafe", "police")),
    ("healthcare", ("hospital", "clinic", "doctor", "health", "ambulance")),
    ("education", ("school", "teacher", "education", "classroom")),
)

_DEPARTMENT_TERMS: dict[str, tuple[str, ...]] = {
    "water_supply": ("water", "public works", "municipal"),
    "sanitation": ("sanitation", "waste", "public works", "municipal"),
    "roads": ("road", "public works", "transport", "municipal"),
    "electricity": ("electric", "power", "utility"),
    "public_safety": ("police", "safety", "law"),
    "healthcare": ("health", "medical"),
    "education": ("education", "school"),
}
_URGENT_TERMS = ("emergency", "life-threatening", "life threatening", "injury", "fire")
_HIGH_PRIORITY_TERMS = ("urgent", "danger", "outage", "overflow", "accident")


def _contains_any(text: str, terms: tuple[str, ...]) -> bool:
    return any(
        re.search(rf"(?<!\w){re.escape(term)}(?!\w)", text) is not None
        for term in terms
    )


def classify_grievance(
    title: str, description: str, departments: Sequence[Department]
) -> Classification:
    """Classify locally so submitted complaint text is not sent to an external service."""
    text = f"{title} {description}".casefold()
    category = "other"
    for candidate, terms in _CATEGORIES:
        if _contains_any(text, terms):
            category = candidate
            break

    priority = "medium"
    if _contains_any(text, _URGENT_TERMS):
        priority = "urgent"
    elif _contains_any(text, _HIGH_PRIORITY_TERMS):
        priority = "high"
    elif _contains_any(text, ("minor", "inconvenience", "non-urgent")):
        priority = "low"

    department_terms = _DEPARTMENT_TERMS.get(category, ())
    recommended_department = next(
        (
            department
            for department in departments
            if any(term in department.department_name.casefold() for term in department_terms)
        ),
        None,
    )
    return Classification(
        category=category,
        priority=priority,
        recommended_department=recommended_department,
    )
