from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.models import (
    Complaint,
    ComplaintAction,
    ComplaintHistory,
    Department,
    User,
)
from app.routers.users import get_current_user, require_roles
from app.schemas.grievance import (
    GrievanceCreate,
    GrievanceAssignment,
    ComplaintActionResponse,
    GrievanceHistoryResponse,
    GrievanceResponse,
    GrievanceStatusUpdate,
)
from app.services.grievance_service import classify_grievance
from app.services.notification_service import create_status_notification

router = APIRouter()

STATUS_TRANSITIONS = {
    "pending": {"under_review", "in_progress", "rejected", "closed"},
    "under_review": {"in_progress", "rejected", "closed"},
    "in_progress": {"resolved", "rejected", "closed"},
    "resolved": {"closed"},
    "rejected": {"closed"},
    "closed": set(),
}


def _workflow_visible_complaint(
    db: Session,
    complaint_id: int,
    current_user: User,
) -> Complaint:
    complaint = _visible_complaint(db, complaint_id, current_user)
    if (
        current_user.role == "officer"
        and complaint.department_id is not None
        and current_user.department_id != complaint.department_id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Complaint is outside the officer's department",
        )
    if current_user.role == "officer" and current_user.department_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Officer is not assigned to a department",
        )
    return complaint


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
    if (
        current_user.role == "officer"
        and complaint.department_id is not None
        and current_user.department_id != complaint.department_id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Complaint is outside the officer's department",
        )
    if current_user.role == "officer" and current_user.department_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Officer is not assigned to a department",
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
    departments = list(
        db.scalars(
            select(Department)
            .where(Department.is_active.is_(True))
            .order_by(Department.id)
        )
    )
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
    if current_user.role == "citizen":
        query = query.where(Complaint.user_id == current_user.id)
    elif current_user.role == "officer":
        if current_user.department_id is None:
            return []
        query = query.where(
            (Complaint.department_id == current_user.department_id)
            | (
                (Complaint.department_id.is_(None))
                & (Complaint.recommended_department_id == current_user.department_id)
            )
        )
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
    if (
        current_user.role == "officer"
        and complaint.department_id is not None
        and current_user.department_id != complaint.department_id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Complaint is outside the officer's department",
        )
    return complaint


@router.get("/managed", response_model=list[GrievanceResponse])
def list_managed_complaints(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("officer", "admin")),
) -> list[Complaint]:
    query = _complaint_query().order_by(
        Complaint.created_at.desc(), Complaint.id.desc()
    )
    if current_user.role == "officer":
        if current_user.department_id is None:
            return []
        query = query.where(
            (Complaint.department_id == current_user.department_id)
            | (
                (Complaint.department_id.is_(None))
                & (Complaint.recommended_department_id == current_user.department_id)
            )
        )
    return list(db.scalars(query))


@router.get("/{complaint_id}", response_model=GrievanceResponse)
def get_complaint(
    complaint_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> Complaint:
    return _visible_complaint(db, complaint_id, current_user)


@router.patch("/{complaint_id}/assignment", response_model=GrievanceResponse)
def assign_complaint(
    complaint_id: int,
    data: GrievanceAssignment,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("officer", "admin")),
) -> Complaint:
    complaint = _workflow_visible_complaint(db, complaint_id, current_user)
    department = db.get(Department, data.department_id)
    if department is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Department not found",
        )
    if not department.is_active:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Cannot assign a complaint to an inactive department",
        )
    if (
        current_user.role == "officer"
        and current_user.department_id != department.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Officer cannot assign complaints outside their department",
        )

    if data.officer_id is not None:
        officer = db.get(User, data.officer_id)
        if (
            officer is None
            or not officer.is_active
            or officer.role != "officer"
            or officer.department_id != department.id
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Officer must be active and belong to the target department",
            )

    from_department = complaint.department_id
    complaint.department_id = department.id
    complaint.assigned_officer_id = data.officer_id
    complaint.updated_at = datetime.now(timezone.utc)
    db.add(
        ComplaintAction(
            complaint_id=complaint.id,
            officer_id=current_user.id,
            action_type="assignment",
            remark=data.remark,
        )
    )
    db.flush()
    if complaint.user_id:
        create_status_notification(
            db,
            complaint_id=complaint.id,
            citizen_user_id=complaint.user_id,
            event_key=(
                f"complaint:{complaint.id}:assignment:"
                f"{department.id}:{data.officer_id or 'unassigned'}"
            ),
            title="Complaint assigned",
            message=f"Your complaint was assigned to {department.department_name}.",
        )
    db.commit()
    db.refresh(complaint)
    return complaint


@router.get("/{complaint_id}/actions", response_model=list[ComplaintActionResponse])
def get_complaint_actions(
    complaint_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles("officer", "admin")),
) -> list[ComplaintAction]:
    _workflow_visible_complaint(db, complaint_id, current_user)
    return list(
        db.scalars(
            select(ComplaintAction)
            .where(ComplaintAction.complaint_id == complaint_id)
            .order_by(ComplaintAction.created_at, ComplaintAction.id)
        )
    )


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
    complaint = _workflow_visible_complaint(db, complaint_id, current_user)
    if complaint.status == data.status:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Complaint already has this status",
        )
    allowed = STATUS_TRANSITIONS.get(complaint.status, set())
    if data.status not in allowed:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot transition complaint from {complaint.status} to {data.status}",
        )
    if data.status in {"resolved", "closed"} and not (
        data.resolution_note or complaint.resolution_note
    ):
        raise HTTPException(
            status_code=422,
            detail="Resolution note is required for resolved or closed complaints",
        )

    history = ComplaintHistory(
        complaint_id=complaint.id,
        from_status=complaint.status,
        to_status=data.status,
        changed_by_user_id=current_user.id,
    )
    db.add(history)
    db.flush()
    db.add(
        ComplaintAction(
            complaint_id=complaint.id,
            officer_id=current_user.id,
            action_type="status_update",
            from_status=complaint.status,
            to_status=data.status,
            remark=data.remark or data.resolution_note,
        )
    )
    create_status_notification(
        db,
        complaint_id=complaint.id,
        citizen_user_id=complaint.user_id,
        event_key=f"complaint:{complaint.id}:history:{history.id}:status",
        title="Complaint status updated",
        message=f"Your complaint status changed to {data.status.replace('_', ' ')}.",
    )
    if data.resolution_note:
        complaint.resolution_note = data.resolution_note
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
