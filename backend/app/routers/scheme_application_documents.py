import logging
from datetime import datetime, timezone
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
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session
from starlette.background import BackgroundTask

from app.core.config import settings
from app.core.database import get_db
from app.models import (
    SchemeApplication,
    SchemeApplicationDocument,
    SchemeApplicationDocumentHistory,
    User,
)
from app.routers.scheme_applications import _get_application
from app.routers.users import get_current_user, require_roles
from app.schemas.scheme_application_document import (
    AdminDocumentActivityResponse,
    AdminDocumentResponse,
    AdminDocumentStatisticsResponse,
    DocumentEventType,
    DocumentReviewRequest,
    DocumentStatus,
    SchemeApplicationDocumentHistoryResponse,
    SchemeApplicationDocumentResponse,
)
from app.services.document_scanner import (
    DocumentScanner,
    DocumentScannerError,
    ScanVerdict,
    get_document_scanner,
)
from app.services.document_storage import (
    DocumentStorage,
    get_document_storage,
)
from app.services.notification_service import create_application_notification

logger = logging.getLogger(__name__)
router = APIRouter()

DOCUMENT_STATUSES = (
    "UPLOADED",
    "PENDING_REVIEW",
    "VERIFIED",
    "REJECTED",
    "WITHDRAWN",
)
SCAN_STATUSES = ("NOT_CONFIGURED", "CLEAN", "ERROR")
TERMINAL_APPLICATION_STATUSES = {"APPROVED", "REJECTED"}
ALLOWED_FILE_TYPES = {
    ".pdf": ("application/pdf", b"%PDF-"),
    ".png": ("image/png", b"\x89PNG\r\n\x1a\n"),
    ".jpg": ("image/jpeg", b"\xff\xd8\xff"),
    ".jpeg": ("image/jpeg", b"\xff\xd8\xff"),
}


def _document_response(
    document: SchemeApplicationDocument,
) -> SchemeApplicationDocumentResponse:
    return SchemeApplicationDocumentResponse(
        id=document.id,
        application_id=document.application_id,
        replaces_document_id=document.replaces_document_id,
        document_type=document.document_type,
        file_extension=document.file_extension,
        mime_type=document.mime_type,
        size_bytes=document.size_bytes,
        status=document.status,
        security_scan_status=document.security_scan_status,
        review_remark=document.review_remark,
        created_at=document.created_at,
        updated_at=document.updated_at,
    )


def _get_document(
    db: Session,
    application_id: int,
    document_id: int,
    *,
    lock: bool = False,
) -> SchemeApplicationDocument:
    query = select(SchemeApplicationDocument).where(
        SchemeApplicationDocument.application_id == application_id,
        SchemeApplicationDocument.id == document_id,
    )
    if lock:
        query = query.with_for_update()
    document = db.scalar(query)
    if document is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Application document not found",
        )
    return document


def _append_document_history(
    db: Session,
    document: SchemeApplicationDocument,
    actor: User,
    event_type: DocumentEventType,
    *,
    from_status: DocumentStatus | None = None,
    to_status: DocumentStatus | None = None,
    related_document_id: int | None = None,
    remark: str | None = None,
) -> SchemeApplicationDocumentHistory:
    entry = SchemeApplicationDocumentHistory(
        document_id=document.id,
        actor_user_id=actor.id,
        event_type=event_type,
        from_status=from_status,
        to_status=to_status,
        related_document_id=related_document_id,
        remark=remark,
    )
    db.add(entry)
    db.flush()
    return entry


def _notify_application_participant(
    db: Session,
    application: SchemeApplication,
    history_id: int,
    recipient_id: int,
    *,
    title: str,
    message: str,
) -> None:
    create_application_notification(
        db,
        application_id=application.id,
        recipient_user_id=recipient_id,
        event_key=(
            f"scheme-application:{application.id}:document-history:{history_id}:"
            f"user:{recipient_id}"
        ),
        title=title,
        message=message,
    )


def _validate_upload(
    filename: str | None,
    content_type: str | None,
    content: bytes,
) -> tuple[str, str]:
    if (
        not filename
        or len(filename) > 255
        or "/" in filename
        or "\\" in filename
        or any(ord(character) < 32 for character in filename)
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid document filename",
        )

    extension = filename.rsplit(".", 1)[-1].lower()
    extension = f".{extension}" if "." in filename else ""
    expected_type = ALLOWED_FILE_TYPES.get(extension)
    if expected_type is None or content_type != expected_type[0]:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Only matching PDF, PNG, and JPEG documents are supported",
        )
    if not content.startswith(expected_type[1]):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="Document content does not match its declared file type",
        )
    return extension, expected_type[0]


def _record_application_notification(
    db: Session,
    application: SchemeApplication,
    history: SchemeApplicationDocumentHistory,
    recipient_id: int | None,
    *,
    title: str,
    message: str,
) -> None:
    if recipient_id is not None:
        _notify_application_participant(
            db,
            application,
            history.id,
            recipient_id,
            title=title,
            message=message,
        )


@router.get(
    "/admin/documents/statistics",
    response_model=AdminDocumentStatisticsResponse,
)
def get_admin_document_statistics(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles("admin")),
) -> AdminDocumentStatisticsResponse:
    status_counts = {value: 0 for value in DOCUMENT_STATUSES}
    for document_status, count in db.execute(
        select(
            SchemeApplicationDocument.status,
            func.count(SchemeApplicationDocument.id),
        ).group_by(SchemeApplicationDocument.status)
    ):
        status_counts[document_status] = count

    scan_counts = {value: 0 for value in SCAN_STATUSES}
    for scan_status, count in db.execute(
        select(
            SchemeApplicationDocument.security_scan_status,
            func.count(SchemeApplicationDocument.id),
        ).group_by(SchemeApplicationDocument.security_scan_status)
    ):
        scan_counts[scan_status] = count

    return AdminDocumentStatisticsResponse(
        total_documents=sum(status_counts.values()),
        status_counts=status_counts,
        security_scan_counts=scan_counts,
    )


@router.get(
    "/admin/documents/activity",
    response_model=list[AdminDocumentActivityResponse],
)
def list_admin_document_activity(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles("admin")),
) -> list[AdminDocumentActivityResponse]:
    rows = db.execute(
        select(
            SchemeApplicationDocumentHistory,
            SchemeApplicationDocument,
            SchemeApplication,
        )
        .join(
            SchemeApplicationDocument,
            SchemeApplicationDocument.id
            == SchemeApplicationDocumentHistory.document_id,
        )
        .join(
            SchemeApplication,
            SchemeApplication.id == SchemeApplicationDocument.application_id,
        )
        .order_by(
            SchemeApplicationDocumentHistory.created_at.desc(),
            SchemeApplicationDocumentHistory.id.desc(),
        )
        .offset(offset)
        .limit(limit)
    )
    return [
        AdminDocumentActivityResponse(
            id=history.id,
            document_id=document.id,
            application_id=application.id,
            application_reference_number=application.reference_number,
            document_type=document.document_type,
            actor_user_id=history.actor_user_id,
            event_type=history.event_type,
            from_status=history.from_status,
            to_status=history.to_status,
            related_document_id=history.related_document_id,
            created_at=history.created_at,
        )
        for history, document, application in rows
    ]


@router.get(
    "/admin/documents",
    response_model=list[AdminDocumentResponse],
)
def list_all_admin_documents(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles("admin")),
) -> list[AdminDocumentResponse]:
    rows = db.execute(
        select(SchemeApplicationDocument, SchemeApplication.reference_number)
        .join(
            SchemeApplication,
            SchemeApplication.id == SchemeApplicationDocument.application_id,
        )
        .order_by(
            SchemeApplicationDocument.created_at.desc(),
            SchemeApplicationDocument.id.desc(),
        )
        .offset(offset)
        .limit(limit)
    )
    return [
        AdminDocumentResponse(
            **_document_response(document).model_dump(),
            application_reference_number=reference_number,
        )
        for document, reference_number in rows
    ]


@router.post(
    "/{application_id}/documents",
    response_model=SchemeApplicationDocumentResponse,
    status_code=status.HTTP_201_CREATED,
)
def upload_application_document(
    application_id: int,
    file: UploadFile = File(...),
    document_type: str = Form(..., min_length=1, max_length=120),
    replaces_document_id: int | None = Form(default=None, gt=0),
    db: Session = Depends(get_db),
    citizen: User = Depends(require_roles("citizen")),
    storage: DocumentStorage = Depends(get_document_storage),
    scanner: DocumentScanner | None = Depends(get_document_scanner),
) -> SchemeApplicationDocumentResponse:
    application = _get_application(db, application_id, citizen, lock=True)
    if application.status in TERMINAL_APPLICATION_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Documents cannot be changed after the application is decided",
        )

    normalized_type = document_type.strip()
    if not normalized_type:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Document type must not be blank",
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

    extension, mime_type = _validate_upload(
        file.filename,
        file.content_type,
        content,
    )
    replacement: SchemeApplicationDocument | None = None
    if replaces_document_id is not None:
        replacement = _get_document(
            db,
            application_id,
            replaces_document_id,
            lock=True,
        )
        if replacement.status != "REJECTED":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Only a rejected document can be replaced",
            )
        if db.scalar(
            select(SchemeApplicationDocument.id).where(
                SchemeApplicationDocument.replaces_document_id
                == replacement.id
            )
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A replacement has already been submitted",
            )

    scan_status = "NOT_CONFIGURED"
    document_status = "PENDING_REVIEW"
    if scanner is not None:
        try:
            scan_result = scanner.scan(content, extension)
        except DocumentScannerError as exc:
            scan_status = "ERROR"
            logger.warning(
                "Document security scan failed; upload remains pending (%s)",
                type(exc).__name__,
            )
        else:
            if scan_result == ScanVerdict.INFECTED:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail="Document did not pass the configured security scan",
                )
            if scan_result != ScanVerdict.CLEAN:
                raise DocumentScannerError("Configured scanner returned an invalid verdict")
            scan_status = "CLEAN"
            document_status = "UPLOADED"

    storage_key = f"{uuid4().hex}{extension}"
    storage.save(storage_key, content)
    document = SchemeApplicationDocument(
        application_id=application.id,
        uploaded_by_user_id=citizen.id,
        replaces_document_id=(replacement.id if replacement else None),
        storage_key=storage_key,
        document_type=normalized_type,
        file_extension=extension,
        mime_type=mime_type,
        size_bytes=len(content),
        status=document_status,
        security_scan_status=scan_status,
    )
    try:
        db.add(document)
        db.flush()
        history = _append_document_history(
            db,
            document,
            citizen,
            "uploaded",
            to_status=document.status,
            related_document_id=(replacement.id if replacement else None),
        )
        if replacement is not None:
            _append_document_history(
                db,
                replacement,
                citizen,
                "replacement_submitted",
                from_status="REJECTED",
                to_status="REJECTED",
                related_document_id=document.id,
            )
        _record_application_notification(
            db,
            application,
            history,
            application.assigned_officer_id,
            title="Scheme application document uploaded",
            message="A document was added to an assigned scheme application.",
        )
        db.commit()
        db.refresh(document)
    except IntegrityError as exc:
        db.rollback()
        storage.delete(storage_key)
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="The document state changed; refresh and try again",
        ) from exc
    except SQLAlchemyError:
        db.rollback()
        storage.delete(storage_key)
        raise
    return _document_response(document)


@router.get(
    "/{application_id}/documents",
    response_model=list[SchemeApplicationDocumentResponse],
)
def list_application_documents(
    application_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[SchemeApplicationDocumentResponse]:
    application = _get_application(db, application_id, current_user)
    documents = db.scalars(
        select(SchemeApplicationDocument)
        .where(SchemeApplicationDocument.application_id == application.id)
        .order_by(
            SchemeApplicationDocument.created_at,
            SchemeApplicationDocument.id,
        )
    )
    return [_document_response(document) for document in documents]


@router.get(
    "/{application_id}/documents/{document_id}",
    response_model=SchemeApplicationDocumentResponse,
)
def get_application_document(
    application_id: int,
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> SchemeApplicationDocumentResponse:
    _get_application(db, application_id, current_user)
    return _document_response(
        _get_document(db, application_id, document_id)
    )


@router.get("/{application_id}/documents/{document_id}/download")
def download_application_document(
    application_id: int,
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    storage: DocumentStorage = Depends(get_document_storage),
) -> StreamingResponse:
    application = _get_application(
        db,
        application_id,
        current_user,
        lock=True,
    )
    document = _get_document(db, application_id, document_id, lock=True)
    if document.status == "WITHDRAWN":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Application document not found",
        )
    try:
        document_file = storage.open(document.storage_key)
    except FileNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Application document file is unavailable",
        ) from exc

    _append_document_history(
        db,
        document,
        current_user,
        "downloaded",
        from_status=document.status,
        to_status=document.status,
    )
    try:
        db.commit()
    except SQLAlchemyError:
        document_file.close()
        raise
    download_name = f"civicai-document-{document.id}{document.file_extension}"
    return StreamingResponse(
        iter(lambda: document_file.read(64 * 1024), b""),
        media_type=document.mime_type,
        headers={
            "Content-Disposition": f'attachment; filename="{download_name}"',
            "Cache-Control": "private, no-store",
            "X-Content-Type-Options": "nosniff",
        },
        background=BackgroundTask(document_file.close),
    )


@router.post(
    "/{application_id}/documents/{document_id}/withdraw",
    response_model=SchemeApplicationDocumentResponse,
)
def withdraw_application_document(
    application_id: int,
    document_id: int,
    db: Session = Depends(get_db),
    citizen: User = Depends(require_roles("citizen")),
) -> SchemeApplicationDocumentResponse:
    application = _get_application(
        db,
        application_id,
        citizen,
        lock=True,
    )
    if application.status in TERMINAL_APPLICATION_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Documents cannot be changed after the application is decided",
        )
    document = _get_document(db, application_id, document_id, lock=True)
    if document.status not in {"UPLOADED", "PENDING_REVIEW", "REJECTED"}:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This document cannot be withdrawn",
        )
    previous_status = document.status
    document.status = "WITHDRAWN"
    document.updated_at = datetime.now(timezone.utc)
    history = _append_document_history(
        db,
        document,
        citizen,
        "withdrawn",
        from_status=previous_status,
        to_status="WITHDRAWN",
    )
    _record_application_notification(
        db,
        application,
        history,
        application.assigned_officer_id,
        title="Scheme application document withdrawn",
        message="A document was withdrawn from an assigned scheme application.",
    )
    db.commit()
    db.refresh(document)
    return _document_response(document)


@router.post(
    "/{application_id}/documents/{document_id}/review",
    response_model=SchemeApplicationDocumentResponse,
)
def review_application_document(
    application_id: int,
    document_id: int,
    data: DocumentReviewRequest,
    db: Session = Depends(get_db),
    reviewer: User = Depends(require_roles("officer", "admin")),
) -> SchemeApplicationDocumentResponse:
    application = _get_application(
        db,
        application_id,
        reviewer,
        lock=True,
    )
    if application.status in TERMINAL_APPLICATION_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Documents cannot be reviewed after the application is decided",
        )
    document = _get_document(db, application_id, document_id, lock=True)
    if document.status not in {"UPLOADED", "PENDING_REVIEW"}:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Only an unreviewed document can be verified or rejected",
        )
    previous_status = document.status
    document.status = data.status
    document.review_remark = data.remark
    document.reviewed_by_user_id = reviewer.id
    document.updated_at = datetime.now(timezone.utc)
    history = _append_document_history(
        db,
        document,
        reviewer,
        data.status.lower(),
        from_status=previous_status,
        to_status=data.status,
        remark=data.remark,
    )
    _record_application_notification(
        db,
        application,
        history,
        application.citizen_user_id,
        title=(
            "Scheme application document verified"
            if data.status == "VERIFIED"
            else "Scheme application document rejected"
        ),
        message=(
            "A document in your CivicAI application was verified."
            if data.status == "VERIFIED"
            else "A document in your CivicAI application was rejected. "
            "Review the reason and upload a replacement if needed."
        ),
    )
    db.commit()
    db.refresh(document)
    return _document_response(document)


@router.get(
    "/{application_id}/documents/{document_id}/history",
    response_model=list[SchemeApplicationDocumentHistoryResponse],
)
def get_application_document_history(
    application_id: int,
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> list[SchemeApplicationDocumentHistoryResponse]:
    _get_application(db, application_id, current_user)
    document = _get_document(db, application_id, document_id)
    events = db.scalars(
        select(SchemeApplicationDocumentHistory)
        .where(SchemeApplicationDocumentHistory.document_id == document.id)
        .order_by(
            SchemeApplicationDocumentHistory.created_at,
            SchemeApplicationDocumentHistory.id,
        )
    )
    return [
        SchemeApplicationDocumentHistoryResponse(
            id=entry.id,
            event_type=entry.event_type,
            from_status=entry.from_status,
            to_status=entry.to_status,
            related_document_id=entry.related_document_id,
            remark=entry.remark,
            created_at=entry.created_at,
        )
        for entry in events
    ]
