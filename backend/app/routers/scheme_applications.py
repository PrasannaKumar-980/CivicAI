from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.models import (
    Department,
    GovernmentScheme,
    SchemeApplication,
    SchemeApplicationHistory,
    User,
)
from app.routers.users import get_current_user, require_roles
from app.schemas.scheme_application import (
    AdditionalInformationRequest,
    AdditionalInformationResponse,
    ApplicationEventType,
    ApplicationHistoryResponse,
    ApplicationOfficerAssignment,
    ApplicationOfficerOption,
    ApplicationReviewUpdate,
    ApplicationStatus,
    SchemeApplicationCreate,
    SchemeApplicationResponse,
)
from app.services.notification_service import create_application_notification

router = APIRouter()

OFFICER_TRANSITIONS = {
    "SUBMITTED": {"UNDER_REVIEW"},
    "UNDER_REVIEW": {"APPROVED", "REJECTED"},
}
TERMINAL_STATUSES = {"APPROVED", "REJECTED"}


def _application_query():
    return select(SchemeApplication).options(
        selectinload(SchemeApplication.scheme)
    )


def _application_response(
    application: SchemeApplication,
) -> SchemeApplicationResponse:
    return SchemeApplicationResponse(
        id=application.id,
        reference_number=application.reference_number,
        scheme_id=application.scheme_id,
        scheme_name=application.scheme.name,
        required_documents=application.scheme.required_documents,
        status=application.status,
        assigned_officer_id=application.assigned_officer_id,
        submitted_at=application.submitted_at,
        created_at=application.created_at,
        updated_at=application.updated_at,
    )


def _get_application(
    db: Session,
    application_id: int,
    current_user: User,
    *,
    lock: bool = False,
) -> SchemeApplication:
    query = _application_query().where(SchemeApplication.id == application_id)
    if lock:
        query = query.with_for_update()
    application = db.scalar(query)
    if application is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scheme application not found",
        )
    if current_user.role == "citizen":
        if application.citizen_user_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Scheme application not found",
            )
    elif current_user.role == "officer":
        if application.assigned_officer_id != current_user.id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Scheme application not found",
            )
    elif current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions",
        )
    return application


def _append_history(
    db: Session,
    application: SchemeApplication,
    actor: User,
    event_type: ApplicationEventType,
    *,
    from_status: str | None,
    to_status: str | None,
    public_message: str | None = None,
    internal_remark: str | None = None,
) -> SchemeApplicationHistory:
    entry = SchemeApplicationHistory(
        application_id=application.id,
        event_type=event_type,
        from_status=from_status,
        to_status=to_status,
        changed_by_user_id=actor.id,
        public_message=public_message,
        internal_remark=internal_remark,
    )
    db.add(entry)
    db.flush()
    return entry


def _notify(
    db: Session,
    application: SchemeApplication,
    history: SchemeApplicationHistory,
    recipient_user_id: int,
    *,
    title: str,
    message: str,
) -> None:
    create_application_notification(
        db,
        application_id=application.id,
        recipient_user_id=recipient_user_id,
        event_key=(
            f"scheme-application:{application.id}:history:{history.id}:"
            f"user:{recipient_user_id}"
        ),
        title=title,
        message=message,
    )


def _notify_citizen(
    db: Session,
    application: SchemeApplication,
    history: SchemeApplicationHistory,
    *,
    title: str,
    message: str,
) -> None:
    _notify(
        db,
        application,
        history,
        application.citizen_user_id,
        title=title,
        message=message,
    )


def _history_response(
    entry: SchemeApplicationHistory,
    *,
    include_internal_remark: bool,
) -> ApplicationHistoryResponse:
    return ApplicationHistoryResponse(
        id=entry.id,
        event_type=entry.event_type,
        from_status=entry.from_status,
        to_status=entry.to_status,
        public_message=entry.public_message,
        internal_remark=(
            entry.internal_remark if include_internal_remark else None
        ),
        created_at=entry.created_at,
    )


@router.post(
    "/",
    response_model=SchemeApplicationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_application(
    data: SchemeApplicationCreate,
    db: Session = Depends(get_db),
    citizen: User = Depends(require_roles("citizen")),
) -> SchemeApplicationResponse:
    scheme = db.scalar(
        select(GovernmentScheme).where(
            GovernmentScheme.id == data.scheme_id,
            GovernmentScheme.is_active.is_(True),
        )
    )
    if scheme is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active scheme not found",
        )
    application = SchemeApplication(
        citizen_user_id=citizen.id,
        scheme_id=scheme.id,
        status="DRAFT",
    )
    db.add(application)
    db.flush()
    _append_history(
        db,
        application,
        citizen,
        "created",
        from_status=None,
        to_status="DRAFT",
    )
    db.commit()
    db.refresh(application)
    return _application_response(application)


@router.get("/", response_model=list[SchemeApplicationResponse])
def list_citizen_applications(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    citizen: User = Depends(require_roles("citizen")),
) -> list[SchemeApplicationResponse]:
    applications = db.scalars(
        _application_query()
        .where(SchemeApplication.citizen_user_id == citizen.id)
        .order_by(SchemeApplication.created_at.desc(), SchemeApplication.id.desc())
        .offset(offset)
        .limit(limit)
    )
    return [_application_response(application) for application in applications]


@router.get(
    "/officer/assigned",
    response_model=list[SchemeApplicationResponse],
)
def list_assigned_applications(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    officer: User = Depends(require_roles("officer")),
) -> list[SchemeApplicationResponse]:
    applications = db.scalars(
        _application_query()
        .where(SchemeApplication.assigned_officer_id == officer.id)
        .order_by(SchemeApplication.updated_at.desc(), SchemeApplication.id.desc())
        .offset(offset)
        .limit(limit)
    )
    return [_application_response(application) for application in applications]


@router.get(
    "/admin/officers",
    response_model=list[ApplicationOfficerOption],
)
def list_active_officers(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles("admin")),
) -> list[ApplicationOfficerOption]:
    rows = db.execute(
        select(User.id, User.name, Department.department_name)
        .outerjoin(Department, User.department_id == Department.id)
        .where(User.role == "officer", User.is_active.is_(True))
        .order_by(User.name, User.id)
    )
    return [
        ApplicationOfficerOption(
            id=row.id,
            name=row.name,
            department_name=row.department_name,
        )
        for row in rows
    ]


@router.get(
    "/admin",
    response_model=list[SchemeApplicationResponse],
)
def list_all_applications(
    status_filter: ApplicationStatus | None = Query(default=None, alias="status"),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles("admin")),
) -> list[SchemeApplicationResponse]:
    query = _application_query()
    if status_filter is not None:
        query = query.where(SchemeApplication.status == status_filter)
    applications = db.scalars(
        query.order_by(SchemeApplication.updated_at.desc(), SchemeApplication.id.desc())
        .offset(offset)
        .limit(limit)
    )
    return [_application_response(application) for application in applications]


@router.get(
    "/{application_id}/history",
    response_model=list[ApplicationHistoryResponse],
)
def get_application_history(
    application_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ApplicationHistoryResponse]:
    application = _get_application(db, application_id, current_user)
    entries = db.scalars(
        select(SchemeApplicationHistory)
        .where(SchemeApplicationHistory.application_id == application.id)
        .order_by(SchemeApplicationHistory.created_at, SchemeApplicationHistory.id)
    )
    return [
        _history_response(
            entry,
            include_internal_remark=current_user.role in {"officer", "admin"},
        )
        for entry in entries
    ]


@router.get(
    "/{application_id}",
    response_model=SchemeApplicationResponse,
)
def get_application(
    application_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SchemeApplicationResponse:
    return _application_response(
        _get_application(db, application_id, current_user)
    )


@router.post(
    "/{application_id}/submit",
    response_model=SchemeApplicationResponse,
)
def submit_application(
    application_id: int,
    db: Session = Depends(get_db),
    citizen: User = Depends(require_roles("citizen")),
) -> SchemeApplicationResponse:
    application = _get_application(db, application_id, citizen, lock=True)
    if application.status != "DRAFT":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only a draft application can be submitted",
        )
    if not application.scheme.is_active:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The scheme is no longer active",
        )
    now = datetime.now(timezone.utc)
    application.status = "SUBMITTED"
    application.submitted_at = now
    application.updated_at = now
    history = _append_history(
        db,
        application,
        citizen,
        "submitted",
        from_status="DRAFT",
        to_status="SUBMITTED",
        public_message="Your CivicAI tracking application was submitted.",
    )
    _notify_citizen(
        db,
        application,
        history,
        title="Scheme application submitted",
        message="Your CivicAI scheme application is awaiting review.",
    )
    db.commit()
    db.refresh(application)
    return _application_response(application)


@router.post(
    "/{application_id}/assign",
    response_model=SchemeApplicationResponse,
)
def assign_application(
    application_id: int,
    data: ApplicationOfficerAssignment,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("admin")),
) -> SchemeApplicationResponse:
    application = _get_application(db, application_id, admin, lock=True)
    if application.status in {"DRAFT", *TERMINAL_STATUSES}:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only submitted applications can be assigned",
        )
    if application.assigned_officer_id == data.officer_id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Application is already assigned to this officer",
        )
    officer = db.get(User, data.officer_id)
    if officer is None or not officer.is_active or officer.role != "officer":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Assignee must be an active officer",
        )
    previous_status = application.status
    application.assigned_officer_id = officer.id
    application.updated_at = datetime.now(timezone.utc)
    history = _append_history(
        db,
        application,
        admin,
        "assigned",
        from_status=previous_status,
        to_status=previous_status,
        public_message="An officer was assigned to review your CivicAI application.",
    )
    _notify_citizen(
        db,
        application,
        history,
        title="Scheme application assigned",
        message="An officer was assigned to review your CivicAI application.",
    )
    _notify(
        db,
        application,
        history,
        officer.id,
        title="Scheme application assigned",
        message="A scheme application was assigned to your review queue.",
    )
    db.commit()
    db.refresh(application)
    return _application_response(application)


@router.patch(
    "/{application_id}/status",
    response_model=SchemeApplicationResponse,
)
def update_application_status(
    application_id: int,
    data: ApplicationReviewUpdate,
    db: Session = Depends(get_db),
    reviewer: User = Depends(require_roles("officer", "admin")),
) -> SchemeApplicationResponse:
    application = _get_application(db, application_id, reviewer, lock=True)
    if data.status not in OFFICER_TRANSITIONS.get(application.status, set()):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=(
                f"Cannot transition application from {application.status} "
                f"to {data.status}"
            ),
        )
    previous_status = application.status
    now = datetime.now(timezone.utc)
    application.status = data.status
    application.updated_at = now
    history = _append_history(
        db,
        application,
        reviewer,
        "status_updated",
        from_status=previous_status,
        to_status=data.status,
        public_message=(
            "Your CivicAI application status changed to "
            f"{data.status.replace('_', ' ').lower()}."
        ),
        internal_remark=data.remark,
    )
    _notify_citizen(
        db,
        application,
        history,
        title="Scheme application status updated",
        message=(
            "Your CivicAI application status changed to "
            f"{data.status.replace('_', ' ').lower()}."
        ),
    )
    db.commit()
    db.refresh(application)
    return _application_response(application)


@router.post(
    "/{application_id}/additional-information",
    response_model=SchemeApplicationResponse,
)
def request_additional_information(
    application_id: int,
    data: AdditionalInformationRequest,
    db: Session = Depends(get_db),
    reviewer: User = Depends(require_roles("officer", "admin")),
) -> SchemeApplicationResponse:
    application = _get_application(db, application_id, reviewer, lock=True)
    if application.status != "UNDER_REVIEW":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Additional information can only be requested under review",
        )
    application.status = "ADDITIONAL_INFORMATION_REQUIRED"
    application.updated_at = datetime.now(timezone.utc)
    history = _append_history(
        db,
        application,
        reviewer,
        "additional_information_requested",
        from_status="UNDER_REVIEW",
        to_status="ADDITIONAL_INFORMATION_REQUIRED",
        public_message=data.message,
        internal_remark=data.internal_remark,
    )
    _notify_citizen(
        db,
        application,
        history,
        title="Additional information requested",
        message="An officer requested additional information for your application.",
    )
    db.commit()
    db.refresh(application)
    return _application_response(application)


@router.post(
    "/{application_id}/additional-information/response",
    response_model=SchemeApplicationResponse,
)
def respond_to_information_request(
    application_id: int,
    data: AdditionalInformationResponse,
    db: Session = Depends(get_db),
    citizen: User = Depends(require_roles("citizen")),
) -> SchemeApplicationResponse:
    application = _get_application(db, application_id, citizen, lock=True)
    if application.status != "ADDITIONAL_INFORMATION_REQUIRED":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This application has no pending information request",
        )
    previous_status = application.status
    now = datetime.now(timezone.utc)
    application.status = "SUBMITTED"
    application.submitted_at = now
    application.updated_at = now
    history = _append_history(
        db,
        application,
        citizen,
        "additional_information_received",
        from_status=previous_status,
        to_status="SUBMITTED",
        public_message=data.message,
    )
    if application.assigned_officer_id is not None:
        _notify(
            db,
            application,
            history,
            application.assigned_officer_id,
            title="Additional information received",
            message="A citizen responded to an information request.",
        )
    _notify_citizen(
        db,
        application,
        history,
        title="Additional information received",
        message="Your response was added to the CivicAI tracking record.",
    )
    db.commit()
    db.refresh(application)
    return _application_response(application)
