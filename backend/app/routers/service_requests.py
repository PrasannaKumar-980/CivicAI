import logging
from datetime import date, datetime, time, timedelta, timezone
from uuid import uuid4

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    UploadFile,
    status,
)
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, selectinload
from starlette.background import BackgroundTask

from app.core.config import settings
from app.core.database import get_db
from app.models import (
    Department,
    GovernmentService,
    ServiceRequest,
    ServiceRequestDocument,
    ServiceRequestHistory,
    User,
)
from app.routers.users import get_current_user, require_roles
from app.schemas.service_request import (
    ServiceRequestAdditionalInformationRequest,
    ServiceRequestAdditionalInformationResponse,
    ServiceRequestAdminHistoryResponse,
    ServiceRequestAssignment,
    ServiceRequestCreate,
    ServiceRequestDocumentResponse,
    ServiceRequestHistoryResponse,
    ServiceRequestListResponse,
    ServiceRequestOfficerOption,
    ServiceRequestResponse,
    ServiceRequestStatus,
    ServiceRequestStatusUpdate,
    ServiceRequestStatisticsResponse,
    ServiceRequestSummary,
)
from app.services.document_scanner import (
    DocumentScanner,
    DocumentScannerError,
    ScanVerdict,
    get_document_scanner,
)
from app.services.document_storage import DocumentStorage, get_document_storage
from app.services.document_validation import validate_document_upload
from app.services.notification_service import create_service_request_notification

logger = logging.getLogger(__name__)
router = APIRouter()

OFFICER_TRANSITIONS: dict[str, set[str]] = {
    "SUBMITTED": {"UNDER_REVIEW"},
    "UNDER_REVIEW": {
        "IN_PROGRESS",
        "ADDITIONAL_INFORMATION_REQUIRED",
        "COMPLETED",
        "REJECTED",
    },
    "RESUBMITTED": {
        "UNDER_REVIEW",
        "IN_PROGRESS",
        "ADDITIONAL_INFORMATION_REQUIRED",
    },
    "IN_PROGRESS": {
        "ADDITIONAL_INFORMATION_REQUIRED",
        "COMPLETED",
        "REJECTED",
    },
}
TERMINAL_STATUSES = {"COMPLETED", "REJECTED"}
PENDING_STATUSES = {
    "SUBMITTED",
    "UNDER_REVIEW",
    "ADDITIONAL_INFORMATION_REQUIRED",
    "RESUBMITTED",
    "IN_PROGRESS",
}


def _request_query():
    return select(ServiceRequest).options(
        selectinload(ServiceRequest.service),
        selectinload(ServiceRequest.department),
        selectinload(ServiceRequest.assigned_officer),
    )


def _request_summary(request: ServiceRequest) -> ServiceRequestSummary:
    return ServiceRequestSummary(
        id=request.id,
        reference_number=request.reference_number,
        service_id=request.service_id,
        service_name=request.service.name,
        department_name=request.department.department_name,
        status=request.status,
        assigned_officer_name=(
            request.assigned_officer.name
            if request.assigned_officer is not None
            else None
        ),
        due_at=request.due_at,
        created_at=request.created_at,
        submitted_at=request.submitted_at,
        updated_at=request.updated_at,
    )


def _request_response(request: ServiceRequest) -> ServiceRequestResponse:
    return ServiceRequestResponse(
        **_request_summary(request).model_dump(),
        request_details=request.request_details,
        required_documents=request.required_documents,
    )


def _get_request(
    db: Session,
    request_id: int,
    current_user: User,
    *,
    lock: bool = False,
) -> ServiceRequest:
    query = _request_query().where(ServiceRequest.id == request_id)
    if lock:
        query = query.with_for_update()
    request = db.scalar(query)
    if request is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service request not found",
        )
    if current_user.role == "citizen":
        authorized = request.citizen_user_id == current_user.id
    elif current_user.role == "officer":
        authorized = (
            request.assigned_officer_id == current_user.id
            and current_user.department_id == request.department_id
        )
    else:
        authorized = current_user.role == "admin"
    if not authorized:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service request not found",
        )
    return request


def _append_history(
    db: Session,
    request: ServiceRequest,
    actor: User,
    event_type: str,
    *,
    from_status: str | None = None,
    to_status: str | None = None,
    public_message: str | None = None,
    internal_remark: str | None = None,
    related_document_id: int | None = None,
) -> ServiceRequestHistory:
    entry = ServiceRequestHistory(
        service_request_id=request.id,
        changed_by_user_id=actor.id,
        event_type=event_type,
        from_status=from_status,
        to_status=to_status,
        public_message=public_message,
        internal_remark=internal_remark,
        related_document_id=related_document_id,
    )
    db.add(entry)
    db.flush()
    return entry


def _notify(
    db: Session,
    request: ServiceRequest,
    history: ServiceRequestHistory,
    recipient_id: int | None,
    *,
    title: str,
    message: str,
) -> None:
    if recipient_id is None:
        return
    create_service_request_notification(
        db,
        service_request_id=request.id,
        recipient_user_id=recipient_id,
        event_key=(
            f"service-request:{request.id}:history:{history.id}:user:{recipient_id}"
        ),
        title=title,
        message=message,
    )


def _commit_or_raise(db: Session) -> None:
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        logger.exception("Service request transaction failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to save the service request action",
        ) from exc


def _list_response(
    db: Session,
    query,
    *,
    offset: int,
    limit: int,
) -> ServiceRequestListResponse:
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    requests = db.scalars(
        query.order_by(
            ServiceRequest.updated_at.desc(),
            ServiceRequest.id.desc(),
        )
        .offset(offset)
        .limit(limit)
    )
    return ServiceRequestListResponse(
        items=[_request_summary(request) for request in requests],
        total=total,
        offset=offset,
        limit=limit,
    )


def _document_response(
    document: ServiceRequestDocument,
) -> ServiceRequestDocumentResponse:
    return ServiceRequestDocumentResponse(
        id=document.id,
        document_type=document.document_type,
        file_extension=document.file_extension,
        mime_type=document.mime_type,
        size_bytes=document.size_bytes,
        security_scan_status=document.security_scan_status,
        created_at=document.created_at,
    )


def _get_request_document(
    db: Session,
    request_id: int,
    document_id: int,
) -> ServiceRequestDocument:
    document = db.scalar(
        select(ServiceRequestDocument).where(
            ServiceRequestDocument.id == document_id,
            ServiceRequestDocument.service_request_id == request_id,
        )
    )
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service request document not found",
        )
    return document


def _admin_filters(
    query,
    *,
    department_id: int | None,
    officer_id: int | None,
    service_id: int | None,
    status_filter: ServiceRequestStatus | None,
    created_from: date | None,
    created_to: date | None,
):
    if created_from is not None and created_to is not None:
        if created_from > created_to:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail="created_from must not be later than created_to",
            )
    if department_id is not None:
        query = query.where(ServiceRequest.department_id == department_id)
    if officer_id is not None:
        query = query.where(ServiceRequest.assigned_officer_id == officer_id)
    if service_id is not None:
        query = query.where(ServiceRequest.service_id == service_id)
    if status_filter is not None:
        query = query.where(ServiceRequest.status == status_filter)
    if created_from is not None:
        start = datetime.combine(created_from, time.min, tzinfo=timezone.utc)
        query = query.where(ServiceRequest.created_at >= start)
    if created_to is not None:
        end_exclusive = datetime.combine(
            created_to + timedelta(days=1),
            time.min,
            tzinfo=timezone.utc,
        )
        query = query.where(ServiceRequest.created_at < end_exclusive)
    return query


@router.post(
    "/",
    response_model=ServiceRequestResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_service_request(
    data: ServiceRequestCreate,
    db: Session = Depends(get_db),
    citizen: User = Depends(require_roles("citizen")),
) -> ServiceRequestResponse:
    service = db.scalar(
        select(GovernmentService)
        .options(selectinload(GovernmentService.department))
        .where(
            GovernmentService.id == data.service_id,
            GovernmentService.is_active.is_(True),
        )
    )
    if service is None or not service.department.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Active government service not found",
        )
    request = ServiceRequest(
        citizen_user_id=citizen.id,
        service_id=service.id,
        department_id=service.department_id,
        request_details=data.request_details,
        required_documents=list(service.required_documents or []),
        status="DRAFT",
    )
    db.add(request)
    db.flush()
    _append_history(
        db,
        request,
        citizen,
        "created",
        to_status="DRAFT",
        public_message="A service request draft was created.",
    )
    _commit_or_raise(db)
    saved = db.scalar(_request_query().where(ServiceRequest.id == request.id))
    assert saved is not None
    return _request_response(saved)


@router.get(
    "/admin/statistics",
    response_model=ServiceRequestStatisticsResponse,
)
def get_admin_service_request_statistics(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles("admin")),
) -> ServiceRequestStatisticsResponse:
    counts = db.execute(
        select(ServiceRequest.status, func.count(ServiceRequest.id)).group_by(
            ServiceRequest.status
        )
    ).all()
    status_counts = {request_status: count for request_status, count in counts}
    now = datetime.now(timezone.utc)
    overdue = (
        db.scalar(
            select(func.count(ServiceRequest.id)).where(
                ServiceRequest.status.in_(PENDING_STATUSES),
                ServiceRequest.due_at.is_not(None),
                ServiceRequest.due_at <= now,
            )
        )
        or 0
    )
    return ServiceRequestStatisticsResponse(
        total=sum(status_counts.values()),
        pending=sum(status_counts.get(item, 0) for item in PENDING_STATUSES),
        completed=status_counts.get("COMPLETED", 0),
        rejected=status_counts.get("REJECTED", 0),
        overdue=overdue,
    )


@router.get(
    "/admin/officers",
    response_model=list[ServiceRequestOfficerOption],
)
def list_service_request_officers(
    department_id: int | None = Query(default=None, gt=0),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles("admin")),
) -> list[ServiceRequestOfficerOption]:
    query = (
        select(User.id, User.name, Department.id, Department.department_name)
        .join(Department, User.department_id == Department.id)
        .where(User.role == "officer", User.is_active.is_(True))
    )
    if department_id is not None:
        query = query.where(User.department_id == department_id)
    rows = db.execute(query.order_by(User.name, User.id))
    return [
        ServiceRequestOfficerOption(
            id=row[0],
            name=row[1],
            department_id=row[2],
            department_name=row[3],
        )
        for row in rows
    ]


@router.get(
    "/admin/history",
    response_model=list[ServiceRequestAdminHistoryResponse],
)
def list_admin_service_request_history(
    service_request_id: int | None = Query(default=None, gt=0),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles("admin")),
) -> list[ServiceRequestAdminHistoryResponse]:
    query = (
        select(ServiceRequestHistory, ServiceRequest, User)
        .join(
            ServiceRequest,
            ServiceRequest.id == ServiceRequestHistory.service_request_id,
        )
        .join(User, User.id == ServiceRequestHistory.changed_by_user_id)
    )
    if service_request_id is not None:
        query = query.where(
            ServiceRequestHistory.service_request_id == service_request_id
        )
    rows = db.execute(
        query.order_by(
            ServiceRequestHistory.created_at.desc(),
            ServiceRequestHistory.id.desc(),
        )
        .offset(offset)
        .limit(limit)
    )
    return [
        ServiceRequestAdminHistoryResponse(
            id=history.id,
            event_type=history.event_type,
            from_status=history.from_status,
            to_status=history.to_status,
            public_message=history.public_message,
            internal_remark=history.internal_remark,
            created_at=history.created_at,
            service_request_id=request.id,
            reference_number=request.reference_number,
            actor_user_id=actor.id,
            actor_name=actor.name,
            actor_role=actor.role,
        )
        for history, request, actor in rows
    ]


@router.get(
    "/admin",
    response_model=ServiceRequestListResponse,
)
def list_all_service_requests(
    department_id: int | None = Query(default=None, gt=0),
    officer_id: int | None = Query(default=None, gt=0),
    service_id: int | None = Query(default=None, gt=0),
    status_filter: ServiceRequestStatus | None = Query(default=None, alias="status"),
    created_from: date | None = None,
    created_to: date | None = None,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles("admin")),
) -> ServiceRequestListResponse:
    query = _admin_filters(
        _request_query(),
        department_id=department_id,
        officer_id=officer_id,
        service_id=service_id,
        status_filter=status_filter,
        created_from=created_from,
        created_to=created_to,
    )
    return _list_response(db, query, offset=offset, limit=limit)


@router.get(
    "/officer/assigned",
    response_model=ServiceRequestListResponse,
)
def list_assigned_service_requests(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    officer: User = Depends(require_roles("officer")),
) -> ServiceRequestListResponse:
    query = _request_query().where(
        ServiceRequest.assigned_officer_id == officer.id,
        ServiceRequest.department_id == officer.department_id,
    )
    return _list_response(db, query, offset=offset, limit=limit)


@router.get(
    "/",
    response_model=ServiceRequestListResponse,
)
def list_citizen_service_requests(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    citizen: User = Depends(require_roles("citizen")),
) -> ServiceRequestListResponse:
    query = _request_query().where(
        ServiceRequest.citizen_user_id == citizen.id
    )
    return _list_response(db, query, offset=offset, limit=limit)


@router.get(
    "/{request_id}/history",
    response_model=list[ServiceRequestHistoryResponse],
)
def get_service_request_history(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ServiceRequestHistoryResponse]:
    request = _get_request(db, request_id, current_user)
    entries = db.scalars(
        select(ServiceRequestHistory)
        .where(ServiceRequestHistory.service_request_id == request.id)
        .order_by(ServiceRequestHistory.created_at, ServiceRequestHistory.id)
    )
    include_internal = current_user.role in {"officer", "admin"}
    return [
        ServiceRequestHistoryResponse(
            id=entry.id,
            event_type=entry.event_type,
            from_status=entry.from_status,
            to_status=entry.to_status,
            public_message=entry.public_message,
            internal_remark=(
                entry.internal_remark if include_internal else None
            ),
            created_at=entry.created_at,
        )
        for entry in entries
    ]


@router.get(
    "/{request_id}/documents",
    response_model=list[ServiceRequestDocumentResponse],
)
def list_service_request_documents(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[ServiceRequestDocumentResponse]:
    request = _get_request(db, request_id, current_user)
    documents = db.scalars(
        select(ServiceRequestDocument)
        .where(ServiceRequestDocument.service_request_id == request.id)
        .order_by(ServiceRequestDocument.created_at, ServiceRequestDocument.id)
    )
    return [_document_response(document) for document in documents]


@router.get(
    "/{request_id}/documents/{document_id}/download",
)
def download_service_request_document(
    request_id: int,
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    storage: DocumentStorage = Depends(get_document_storage),
):
    request = _get_request(db, request_id, current_user)
    document = _get_request_document(db, request.id, document_id)
    try:
        document_file = storage.open(document.storage_key)
    except FileNotFoundError as exc:
        logger.error("Private service request document is missing")
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service request document is unavailable",
        ) from exc
    except OSError as exc:
        logger.exception("Private service request document could not be opened")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to retrieve the service request document",
        ) from exc

    history = _append_history(
        db,
        request,
        current_user,
        "document_downloaded",
        from_status=request.status,
        to_status=request.status,
        related_document_id=document.id,
    )
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        document_file.close()
        logger.exception("Service request document download audit failed")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to record the document access",
        ) from exc

    return StreamingResponse(
        document_file,
        media_type=document.mime_type,
        headers={
            "Content-Disposition": (
                f'attachment; filename="civicai-service-request-document-'
                f'{document.id}{document.file_extension}"'
            ),
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, no-store",
        },
        background=BackgroundTask(document_file.close),
    )


@router.post(
    "/{request_id}/documents",
    response_model=ServiceRequestDocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
def upload_service_request_document(
    request_id: int,
    file: UploadFile = File(...),
    document_type: str = Form(..., min_length=1, max_length=120),
    db: Session = Depends(get_db),
    citizen: User = Depends(require_roles("citizen")),
    storage: DocumentStorage = Depends(get_document_storage),
    scanner: DocumentScanner | None = Depends(get_document_scanner),
) -> ServiceRequestDocumentResponse:
    request = _get_request(db, request_id, citizen, lock=True)
    if request.status in TERMINAL_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Documents cannot be added to a completed or rejected request",
        )
    normalized_type = document_type.strip()
    if not normalized_type:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Document type must not be blank",
        )
    if request.required_documents and normalized_type.casefold() not in {
        item.casefold() for item in request.required_documents
    }:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Document type must match an approved service requirement",
        )

    content = file.file.read(settings.DOCUMENT_MAX_UPLOAD_SIZE_BYTES + 1)
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded document is empty",
        )
    if len(content) > settings.DOCUMENT_MAX_UPLOAD_SIZE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="Document exceeds the configured upload size limit",
        )
    extension, mime_type = validate_document_upload(
        file.filename,
        file.content_type,
        content,
    )

    scan_status = "NOT_CONFIGURED"
    if scanner is not None:
        try:
            verdict = scanner.scan(content, extension)
        except DocumentScannerError as exc:
            scan_status = "ERROR"
            logger.warning(
                "Service request document scan failed (%s)",
                type(exc).__name__,
            )
        else:
            if verdict == ScanVerdict.INFECTED:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail="Document did not pass the configured security scan",
                )
            scan_status = "CLEAN"

    document = ServiceRequestDocument(
        service_request_id=request.id,
        uploaded_by_user_id=citizen.id,
        storage_key=f"{uuid4().hex}{extension}",
        document_type=normalized_type,
        file_extension=extension,
        mime_type=mime_type,
        size_bytes=len(content),
        security_scan_status=scan_status,
    )
    try:
        storage.save(document.storage_key, content)
    except OSError as exc:
        logger.exception("Service request document could not be saved")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to store the service request document",
        ) from exc

    try:
        db.add(document)
        db.flush()
        history = _append_history(
            db,
            request,
            citizen,
            "document_uploaded",
            from_status=request.status,
            to_status=request.status,
            public_message="A supporting document was uploaded.",
            related_document_id=document.id,
        )
        _notify(
            db,
            request,
            history,
            request.assigned_officer_id,
            title="Supporting document received",
            message="A citizen added a supporting document to an assigned service request.",
        )
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        try:
            storage.delete(document.storage_key)
        except OSError:
            logger.exception(
                "Service request document cleanup failed after database error"
            )
        logger.exception("Service request document metadata could not be saved")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to save the service request document record",
        ) from exc
    db.refresh(document)
    return _document_response(document)


@router.post(
    "/{request_id}/submit",
    response_model=ServiceRequestResponse,
)
def submit_service_request(
    request_id: int,
    db: Session = Depends(get_db),
    citizen: User = Depends(require_roles("citizen")),
) -> ServiceRequestResponse:
    request = _get_request(db, request_id, citizen, lock=True)
    if request.status != "DRAFT":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only a draft service request can be submitted",
        )
    service = db.scalar(
        select(GovernmentService)
        .options(selectinload(GovernmentService.department))
        .where(
            GovernmentService.id == request.service_id,
            GovernmentService.is_active.is_(True),
        )
    )
    if service is None or not service.department.is_active:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The selected service or department is no longer active",
        )
    from_status = request.status
    request.status = "SUBMITTED"
    request.submitted_at = datetime.now(timezone.utc)
    request.department_id = service.department_id
    request.required_documents = list(service.required_documents or [])
    history = _append_history(
        db,
        request,
        citizen,
        "submitted",
        from_status=from_status,
        to_status=request.status,
        public_message="Your service request was submitted successfully.",
    )
    _notify(
        db,
        request,
        history,
        citizen.id,
        title="Service request submitted",
        message=f"Your service request {request.reference_number} was submitted.",
    )
    _commit_or_raise(db)
    saved = db.scalar(_request_query().where(ServiceRequest.id == request.id))
    assert saved is not None
    return _request_response(saved)


@router.post(
    "/{request_id}/assign",
    response_model=ServiceRequestResponse,
)
def assign_service_request(
    request_id: int,
    data: ServiceRequestAssignment,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("admin")),
) -> ServiceRequestResponse:
    request = _get_request(db, request_id, admin, lock=True)
    if request.status == "DRAFT" or request.status in TERMINAL_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only an active submitted request can be assigned",
        )
    officer = db.scalar(
        select(User).where(
            User.id == data.officer_id,
            User.role == "officer",
            User.is_active.is_(True),
            User.department_id == request.department_id,
        )
    )
    if officer is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Officer must be active and belong to the request department",
        )
    previous_officer_id = request.assigned_officer_id
    previous_due_at = request.due_at
    request.assigned_officer_id = officer.id
    if "due_at" in data.model_fields_set:
        request.due_at = data.due_at
    if (
        previous_officer_id == officer.id
        and previous_due_at == request.due_at
        and not data.internal_remark
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The request is already assigned with this due date",
        )
    assignment_message = (
        "Your service request assignment was updated."
        if previous_officer_id is not None
        else "Your service request was assigned to a department officer."
    )
    history = _append_history(
        db,
        request,
        admin,
        "assigned",
        from_status=request.status,
        to_status=request.status,
        public_message=assignment_message,
        internal_remark=data.internal_remark,
    )
    _notify(
        db,
        request,
        history,
        request.citizen_user_id,
        title="Service request assignment updated",
        message=assignment_message,
    )
    _notify(
        db,
        request,
        history,
        officer.id,
        title="Service request assigned",
        message=f"Service request {request.reference_number} is assigned to you.",
    )
    _commit_or_raise(db)
    saved = db.scalar(_request_query().where(ServiceRequest.id == request.id))
    assert saved is not None
    return _request_response(saved)


@router.patch(
    "/{request_id}/status",
    response_model=ServiceRequestResponse,
)
def update_service_request_status(
    request_id: int,
    data: ServiceRequestStatusUpdate,
    db: Session = Depends(get_db),
    reviewer: User = Depends(require_roles("officer", "admin")),
) -> ServiceRequestResponse:
    request = _get_request(db, request_id, reviewer, lock=True)
    if reviewer.role == "officer" and request.assigned_officer_id != reviewer.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service request not found",
        )
    allowed = OFFICER_TRANSITIONS.get(request.status, set())
    if data.status not in allowed:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot change request status from {request.status} to {data.status}",
        )
    from_status = request.status
    request.status = data.status
    history = _append_history(
        db,
        request,
        reviewer,
        "status_updated",
        from_status=from_status,
        to_status=data.status,
        public_message=data.public_message,
        internal_remark=data.internal_remark,
    )
    title = "Service request status updated"
    _notify(
        db,
        request,
        history,
        request.citizen_user_id,
        title=title,
        message=f"Your service request {request.reference_number} is now {data.status.replace('_', ' ').lower()}.",
    )
    _commit_or_raise(db)
    saved = db.scalar(_request_query().where(ServiceRequest.id == request.id))
    assert saved is not None
    return _request_response(saved)


@router.post(
    "/{request_id}/additional-information",
    response_model=ServiceRequestResponse,
)
def request_service_information(
    request_id: int,
    data: ServiceRequestAdditionalInformationRequest,
    db: Session = Depends(get_db),
    reviewer: User = Depends(require_roles("officer", "admin")),
) -> ServiceRequestResponse:
    request = _get_request(db, request_id, reviewer, lock=True)
    if reviewer.role == "officer" and request.assigned_officer_id != reviewer.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Service request not found",
        )
    if "ADDITIONAL_INFORMATION_REQUIRED" not in OFFICER_TRANSITIONS.get(
        request.status, set()
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Cannot request information while request is {request.status}",
        )
    from_status = request.status
    request.status = "ADDITIONAL_INFORMATION_REQUIRED"
    history = _append_history(
        db,
        request,
        reviewer,
        "additional_information_requested",
        from_status=from_status,
        to_status=request.status,
        public_message=data.public_message,
        internal_remark=data.internal_remark,
    )
    _notify(
        db,
        request,
        history,
        request.citizen_user_id,
        title="Additional information requested",
        message=f"Additional information is needed for request {request.reference_number}.",
    )
    _commit_or_raise(db)
    saved = db.scalar(_request_query().where(ServiceRequest.id == request.id))
    assert saved is not None
    return _request_response(saved)


@router.post(
    "/{request_id}/additional-information/response",
    response_model=ServiceRequestResponse,
)
def respond_to_service_information_request(
    request_id: int,
    data: ServiceRequestAdditionalInformationResponse,
    db: Session = Depends(get_db),
    citizen: User = Depends(require_roles("citizen")),
) -> ServiceRequestResponse:
    request = _get_request(db, request_id, citizen, lock=True)
    if request.status != "ADDITIONAL_INFORMATION_REQUIRED":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This request is not awaiting additional information",
        )
    from_status = request.status
    request.status = "RESUBMITTED"
    history = _append_history(
        db,
        request,
        citizen,
        "additional_information_received",
        from_status=from_status,
        to_status=request.status,
        public_message=data.message,
    )
    _notify(
        db,
        request,
        history,
        request.assigned_officer_id,
        title="Citizen response received",
        message=f"The citizen responded to the information request for {request.reference_number}.",
    )
    _commit_or_raise(db)
    saved = db.scalar(_request_query().where(ServiceRequest.id == request.id))
    assert saved is not None
    return _request_response(saved)


@router.get(
    "/{request_id}",
    response_model=ServiceRequestResponse,
)
def get_service_request(
    request_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> ServiceRequestResponse:
    return _request_response(_get_request(db, request_id, current_user))
