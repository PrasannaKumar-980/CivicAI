from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.database import get_db
from app.models import (
    Department,
    DepartmentUpdateHistory,
    GovernmentService,
    GovernmentServiceUpdateHistory,
    User,
)
from app.routers.users import get_current_user, require_roles
from app.schemas.government_service import (
    DepartmentCreate,
    DepartmentResponse,
    DepartmentUpdate,
    GovernmentServiceResponse,
    ServiceCreate,
    ServiceDirectoryHistoryResponse,
    ServiceUpdate,
)

router = APIRouter()


def _active_departments_query():
    return select(Department).where(Department.is_active.is_(True))


def _active_services_query():
    return (
        select(GovernmentService)
        .join(GovernmentService.department)
        .options(selectinload(GovernmentService.department))
        .where(
            GovernmentService.is_active.is_(True),
            Department.is_active.is_(True),
        )
    )


def _get_department(
    db: Session,
    department_id: int,
    *,
    active_only: bool,
) -> Department:
    query = select(Department).where(Department.id == department_id)
    if active_only:
        query = query.where(Department.is_active.is_(True))
    department = db.scalar(query)
    if department is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Department not found",
        )
    return department


def _get_service(
    db: Session,
    service_id: int,
    *,
    active_only: bool,
) -> GovernmentService:
    query = select(GovernmentService).options(
        selectinload(GovernmentService.department)
    ).where(GovernmentService.id == service_id)
    if active_only:
        query = query.join(GovernmentService.department).where(
            GovernmentService.is_active.is_(True),
            Department.is_active.is_(True),
        )
    service = db.scalar(query)
    if service is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Government service not found",
        )
    return service


def _service_snapshot(data: ServiceCreate | ServiceUpdate) -> dict:
    snapshot = data.model_dump(mode="json")
    snapshot["source_url"] = str(data.source_url)
    return snapshot


def _service_values(data: ServiceCreate | ServiceUpdate) -> dict:
    values = data.model_dump(exclude={"source_url"})
    values["source_url"] = str(data.source_url)
    return values


def _handle_department_conflict(db: Session, exc: IntegrityError) -> None:
    db.rollback()
    raise HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail="A department with this name already exists.",
    ) from exc


@router.get(
    "/departments",
    response_model=list[DepartmentResponse],
)
def list_departments(
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> list[Department]:
    return list(
        db.scalars(
            _active_departments_query().order_by(
                Department.department_name, Department.id
            )
        )
    )


@router.get(
    "/departments/admin",
    response_model=list[DepartmentResponse],
)
def list_all_departments(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles("admin")),
) -> list[Department]:
    return list(
        db.scalars(
            select(Department).order_by(Department.department_name, Department.id)
        )
    )


@router.post(
    "/departments",
    response_model=DepartmentResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_department(
    data: DepartmentCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("admin")),
) -> Department:
    department = Department(
        department_name=data.department_name,
        description=data.description,
        is_active=True,
    )
    db.add(department)
    try:
        db.flush()
    except IntegrityError as exc:
        _handle_department_conflict(db, exc)
    db.add(
        DepartmentUpdateHistory(
            department_id=department.id,
            changed_by_user_id=admin.id,
            action="create",
            snapshot={
                "department_name": department.department_name,
                "description": department.description,
                "is_active": department.is_active,
            },
        )
    )
    db.commit()
    db.refresh(department)
    return department


@router.get(
    "/departments/{department_id}/history",
    response_model=list[ServiceDirectoryHistoryResponse],
)
def get_department_history(
    department_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles("admin")),
) -> list[DepartmentUpdateHistory]:
    _get_department(db, department_id, active_only=False)
    return list(
        db.scalars(
            select(DepartmentUpdateHistory)
            .where(DepartmentUpdateHistory.department_id == department_id)
            .order_by(
                DepartmentUpdateHistory.created_at,
                DepartmentUpdateHistory.id,
            )
        )
    )


@router.get(
    "/departments/{department_id}",
    response_model=DepartmentResponse,
)
def get_department(
    department_id: int,
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> Department:
    return _get_department(db, department_id, active_only=True)


@router.put(
    "/departments/{department_id}",
    response_model=DepartmentResponse,
)
def update_department(
    department_id: int,
    data: DepartmentUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("admin")),
) -> Department:
    department = _get_department(db, department_id, active_only=False)
    was_active = department.is_active
    snapshot = data.model_dump()
    department.department_name = data.department_name
    department.description = data.description
    department.is_active = data.is_active
    try:
        db.flush()
    except IntegrityError as exc:
        _handle_department_conflict(db, exc)
    db.add(
        DepartmentUpdateHistory(
            department_id=department.id,
            changed_by_user_id=admin.id,
            action="deactivate" if was_active and not data.is_active else "update",
            snapshot=snapshot,
        )
    )
    try:
        db.commit()
    except IntegrityError as exc:
        _handle_department_conflict(db, exc)
    db.refresh(department)
    return department


@router.delete(
    "/departments/{department_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def deactivate_department(
    department_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("admin")),
) -> Response:
    department = _get_department(db, department_id, active_only=False)
    department.is_active = False
    db.add(
        DepartmentUpdateHistory(
            department_id=department.id,
            changed_by_user_id=admin.id,
            action="deactivate",
            snapshot={
                "department_name": department.department_name,
                "description": department.description,
                "is_active": False,
            },
        )
    )
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/admin",
    response_model=list[GovernmentServiceResponse],
)
def list_all_services(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles("admin")),
) -> list[GovernmentService]:
    return list(
        db.scalars(
            select(GovernmentService)
            .options(selectinload(GovernmentService.department))
            .order_by(GovernmentService.name, GovernmentService.id)
        )
    )


@router.get("/", response_model=list[GovernmentServiceResponse])
def list_services(
    q: str | None = Query(default=None, min_length=1, max_length=150),
    category: str | None = Query(default=None, min_length=1, max_length=100),
    department_id: int | None = Query(default=None, gt=0),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> list[GovernmentService]:
    query = _active_services_query()
    if q is not None and q.strip():
        pattern = f"%{q.strip()}%"
        query = query.where(
            or_(
                GovernmentService.name.ilike(pattern),
                GovernmentService.category.ilike(pattern),
                GovernmentService.description.ilike(pattern),
                GovernmentService.eligibility_information.ilike(pattern),
                Department.department_name.ilike(pattern),
            )
        )
    if category is not None:
        query = query.where(GovernmentService.category.ilike(category.strip()))
    if department_id is not None:
        query = query.where(GovernmentService.department_id == department_id)
    query = query.order_by(GovernmentService.name, GovernmentService.id)
    return list(db.scalars(query.offset(offset).limit(limit)))


@router.post(
    "/",
    response_model=GovernmentServiceResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_service(
    data: ServiceCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("admin")),
) -> GovernmentService:
    _get_department(db, data.department_id, active_only=True)
    service = GovernmentService(**_service_values(data), is_active=True)
    db.add(service)
    db.flush()
    db.add(
        GovernmentServiceUpdateHistory(
            service_id=service.id,
            changed_by_user_id=admin.id,
            action="create",
            snapshot=_service_snapshot(data),
        )
    )
    db.commit()
    db.refresh(service)
    return service


@router.get(
    "/{service_id}/history",
    response_model=list[ServiceDirectoryHistoryResponse],
)
def get_service_history(
    service_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles("admin")),
) -> list[GovernmentServiceUpdateHistory]:
    _get_service(db, service_id, active_only=False)
    return list(
        db.scalars(
            select(GovernmentServiceUpdateHistory)
            .where(GovernmentServiceUpdateHistory.service_id == service_id)
            .order_by(
                GovernmentServiceUpdateHistory.created_at,
                GovernmentServiceUpdateHistory.id,
            )
        )
    )


@router.get("/{service_id}", response_model=GovernmentServiceResponse)
def get_service(
    service_id: int,
    db: Session = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> GovernmentService:
    return _get_service(db, service_id, active_only=True)


@router.put("/{service_id}", response_model=GovernmentServiceResponse)
def update_service(
    service_id: int,
    data: ServiceUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("admin")),
) -> GovernmentService:
    service = _get_service(db, service_id, active_only=False)
    _get_department(db, data.department_id, active_only=True)
    was_active = service.is_active
    for field, value in _service_values(data).items():
        setattr(service, field, value)
    db.flush()
    db.add(
        GovernmentServiceUpdateHistory(
            service_id=service.id,
            changed_by_user_id=admin.id,
            action="deactivate" if was_active and not data.is_active else "update",
            snapshot=_service_snapshot(data),
        )
    )
    db.commit()
    db.refresh(service)
    return service


@router.delete(
    "/{service_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def deactivate_service(
    service_id: int,
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("admin")),
) -> Response:
    service = _get_service(db, service_id, active_only=False)
    service.is_active = False
    db.add(
        GovernmentServiceUpdateHistory(
            service_id=service.id,
            changed_by_user_id=admin.id,
            action="deactivate",
            snapshot={
                "name": service.name,
                "department_id": service.department_id,
                "is_active": False,
            },
        )
    )
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
