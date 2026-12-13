from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.models import Complaint, ComplaintHistory, Department, User
from app.routers.users import get_current_user, require_roles
from app.schemas.grievance import (
    GrievanceCreate,
    GrievanceHistoryResponse,
    GrievanceResponse,
    GrievanceStatusUpdate,
)
from app.services.grievance_service import classify_grievance
from app.services.notification_service import create_status_notification

router = APIRouter()


def _complaint_query():
    return select(Complaint).options(
        selectinload(Complaint.department),
        selectinload(Complaint.recommended_department),
    )


def _visible_complaint(
    db: Session, complaint_id: int, current_user: User
) -> Complaint:
    complaint = db.scalar(
        _complaint_query().where(Complaint.id == complaint_id)
    )
    if complaint is None or (
        current_user.role not in {"officer", "admin"}
        and complaint.user_id != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Complaint not found",
        )
    return complaint


@router.post(
    "/",
    response_model=GrievanceResponse,
    status_code=status.HTTP_201_CREATED,
)
def submit_complaint(
    data: GrievanceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Complaint:
    departments = list(db.scalars(select(Department).order_by(Department.id)))
    classification = classify_grievance(data.title, data.description, departments)
    complaint = Complaint(
        user_id=current_user.id,
        title=data.title.strip(),
        description=data.description.strip(),
        category=classification.category,
        priority=classification.priority,
        status="pending",
        recommended_department=classification.recommended_department,
    )
    db.add(complaint)
    db.flush()
    history = ComplaintHistory(
        complaint_id=complaint.id,
        from_status=None,
        to_status=complaint.status,
        changed_by_user_id=current_user.id,
    )
    db.add(history)
    db.flush()
    create_status_notification(
        db,
        complaint_id=complaint.id,
        citizen_user_id=current_user.id,
        event_key=f"complaint:{complaint.id}:history:{history.id}:submitted",
        title="Complaint submitted",
        message="Your complaint was submitted and is pending review.",
    )
    db.commit()
    db.refresh(complaint)
    return complaint


@router.get("/", response_model=list[GrievanceResponse])
def list_complaints(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[Complaint]:
    query = _complaint_query().order_by(Complaint.created_at.desc(), Complaint.id.desc())
    if current_user.role not in {"officer", "admin"}:
        query = query.where(Complaint.user_id == current_user.id)
    return list(db.scalars(query))


@router.get(
    "/track/{tracking_number}",
    response_model=GrievanceResponse,
)
def track_complaint(
    tracking_number: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Complaint:
    complaint = db.scalar(
        _complaint_query().where(Complaint.tracking_number == tracking_number)
    )
    if complaint is None or (
        current_user.role not in {"officer", "admin"}
        and complaint.user_id != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Complaint not found",
        )
    return complaint


@router.get("/{complaint_id}", response_model=GrievanceResponse)
def get_complaint(
    complaint_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Complaint:
    return _visible_complaint(db, complaint_id, current_user)


@router.patch(
    "/{complaint_id}/status",
    response_model=GrievanceResponse,
)
def update_complaint_status(
    complaint_id: int,
    data: GrievanceStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("officer", "admin")),
) -> Complaint:
    complaint = _visible_complaint(db, complaint_id, current_user)
    if complaint.status == data.status:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Complaint already has this status",
        )

    history = ComplaintHistory(
        complaint_id=complaint.id,
        from_status=complaint.status,
        to_status=data.status,
        changed_by_user_id=current_user.id,
    )
    db.add(history)
    db.flush()
    create_status_notification(
        db,
        complaint_id=complaint.id,
        citizen_user_id=complaint.user_id,
        event_key=f"complaint:{complaint.id}:history:{history.id}:status",
        title="Complaint status updated",
        message=f"Your complaint status changed to {data.status.replace('_', ' ')}.",
    )
    complaint.status = data.status
    complaint.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(complaint)
    return complaint


@router.get(
    "/{complaint_id}/history",
    response_model=list[GrievanceHistoryResponse],
)
def get_complaint_history(
    complaint_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ComplaintHistory]:
    complaint = _visible_complaint(db, complaint_id, current_user)
    return list(
        db.scalars(
            select(ComplaintHistory)
            .where(ComplaintHistory.complaint_id == complaint.id)
            .order_by(ComplaintHistory.created_at, ComplaintHistory.id)
        )
    )
