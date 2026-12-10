from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import GovernmentScheme, User
from app.routers.users import require_roles
from app.schemas.scheme import SchemeCreate, SchemeResponse, SchemeUpdate

router = APIRouter()


def _public_schemes_query():
    return select(GovernmentScheme).where(GovernmentScheme.is_active.is_(True))


@router.post(
    "/",
    response_model=SchemeResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_scheme(
    data: SchemeCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles("admin")),
) -> GovernmentScheme:
    scheme = GovernmentScheme(
        **data.model_dump(exclude={"source_url"}),
        source_url=str(data.source_url),
        is_active=True,
    )
    db.add(scheme)
    db.commit()
    db.refresh(scheme)
    return scheme


@router.get("/", response_model=list[SchemeResponse])
def list_schemes(
    category: str | None = Query(default=None, min_length=1, max_length=100),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[GovernmentScheme]:
    query = _public_schemes_query()
    if category is not None:
        query = query.where(GovernmentScheme.category.ilike(category))
    query = query.order_by(GovernmentScheme.name, GovernmentScheme.id)
    return list(db.scalars(query.offset(offset).limit(limit)))


@router.get("/search", response_model=list[SchemeResponse])
def search_schemes(
    q: str | None = Query(default=None, min_length=1, max_length=150),
    category: str | None = Query(default=None, min_length=1, max_length=100),
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[GovernmentScheme]:
    query = _public_schemes_query()
    if q is not None:
        pattern = f"%{q}%"
        query = query.where(
            or_(
                GovernmentScheme.name.ilike(pattern),
                GovernmentScheme.category.ilike(pattern),
            )
        )
    if category is not None:
        query = query.where(GovernmentScheme.category.ilike(category))
    query = query.order_by(GovernmentScheme.name, GovernmentScheme.id)
    return list(db.scalars(query.offset(offset).limit(limit)))


@router.get("/{scheme_id}", response_model=SchemeResponse)
def get_scheme(
    scheme_id: int,
    db: Session = Depends(get_db),
) -> GovernmentScheme:
    scheme = db.scalar(
        _public_schemes_query().where(GovernmentScheme.id == scheme_id)
    )
    if scheme is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scheme not found",
        )
    return scheme


@router.put("/{scheme_id}", response_model=SchemeResponse)
def update_scheme(
    scheme_id: int,
    data: SchemeUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles("admin")),
) -> GovernmentScheme:
    scheme = db.get(GovernmentScheme, scheme_id)
    if scheme is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scheme not found",
        )
    updates = data.model_dump(exclude={"source_url"})
    updates["source_url"] = str(data.source_url)
    for field, value in updates.items():
        setattr(scheme, field, value)
    db.commit()
    db.refresh(scheme)
    return scheme


@router.delete(
    "/{scheme_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
)
def deactivate_scheme(
    scheme_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles("admin")),
) -> Response:
    scheme = db.get(GovernmentScheme, scheme_id)
    if scheme is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scheme not found",
        )
    scheme.is_active = False
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
