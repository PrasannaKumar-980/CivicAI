from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import User
from app.routers.users import require_roles
from app.schemas.analytics import AnalyticsOverview
from app.services.analytics_service import get_analytics_overview

router = APIRouter()


@router.get("/overview", response_model=AnalyticsOverview)
def analytics_overview(
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    complaint_status: str | None = Query(default=None, max_length=50, alias="status"),
    category: str | None = Query(default=None, max_length=100),
    priority: str | None = Query(default=None, max_length=30),
    department_id: int | None = Query(default=None, ge=1),
    granularity: Literal["daily", "monthly"] = Query(default="daily"),
    db: Session = Depends(get_db),
    _authorized: User = Depends(require_roles("officer", "admin")),
) -> AnalyticsOverview:
    try:
        return get_analytics_overview(
            db,
            date_from=date_from,
            date_to=date_to,
            status=complaint_status,
            category=category,
            priority=priority,
            department_id=department_id,
            granularity=granularity,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc
