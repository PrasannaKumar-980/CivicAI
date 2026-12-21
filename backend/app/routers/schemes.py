from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import GovernmentScheme, SchemeUpdateHistory, User
from app.routers.users import get_current_user, require_roles
from app.services.scheme_seed import seed_default_schemes
from app.schemas.scheme import (
    EligibilityCriterionResult,
    SchemeCreate,
    SchemeEligibilityResponse,
    SchemeResponse,
    SchemeUpdate,
    SchemeUpdateHistoryResponse,
    SyntheticEligibilityProfile,
)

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
    snapshot = data.model_dump(mode="json")
    scheme = GovernmentScheme(
        **data.model_dump(exclude={"source_url"}),
        source_url=str(data.source_url),
        is_active=True,
    )
    db.add(scheme)
    db.flush()
    db.add(
        SchemeUpdateHistory(
            scheme_id=scheme.id,
            changed_by_user_id=_admin.id,
            action="create",
            snapshot=snapshot,
        )
    )
    db.commit()
    db.refresh(scheme)
    return scheme


@router.post(
    "/seed-defaults",
    response_model=list[SchemeResponse],
    status_code=status.HTTP_201_CREATED,
)
def seed_schemes_endpoint(
    db: Session = Depends(get_db),
    admin: User = Depends(require_roles("admin")),
) -> list[GovernmentScheme]:
    return seed_default_schemes(db, actor_user_id=admin.id)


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


@router.post(
    "/{scheme_id}/eligibility",
    response_model=SchemeEligibilityResponse,
)
def assess_scheme_eligibility(
    scheme_id: int,
    profile: SyntheticEligibilityProfile,
    db: Session = Depends(get_db),
    _citizen: User = Depends(get_current_user),
) -> SchemeEligibilityResponse:
    scheme = db.scalar(
        _public_schemes_query().where(GovernmentScheme.id == scheme_id)
    )
    if scheme is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scheme not found",
        )

    criteria: list[EligibilityCriterionResult] = []
    matched: list[str] = []
    missing: list[str] = []
    rules = scheme.eligibility_rules or {}

    if "min_age" in rules:
        result = profile.age >= int(rules["min_age"])
        detail = f"Age {profile.age} meets minimum age {rules['min_age']}."
        item_status = "met" if result else "not_met"
        criterion = "Minimum age"
        criteria.append(
            EligibilityCriterionResult(
                criterion=criterion,
                status=item_status,
                detail=detail,
            )
        )
        (matched if result else missing).append(criterion)

    if "max_age" in rules:
        result = profile.age <= int(rules["max_age"])
        detail = f"Age {profile.age} meets maximum age {rules['max_age']}."
        item_status = "met" if result else "not_met"
        criterion = "Maximum age"
        criteria.append(
            EligibilityCriterionResult(
                criterion=criterion,
                status=item_status,
                detail=detail,
            )
        )
        (matched if result else missing).append(criterion)

    if "max_annual_income" in rules:
        result = profile.annual_income <= float(rules["max_annual_income"])
        detail = "Annual income is within the configured limit."
        item_status = "met" if result else "not_met"
        criterion = "Income limit"
        criteria.append(
            EligibilityCriterionResult(
                criterion=criterion,
                status=item_status,
                detail=detail,
            )
        )
        (matched if result else missing).append(criterion)

    if "allowed_states" in rules:
        allowed = {str(value).casefold() for value in rules["allowed_states"]}
        result = profile.state is not None and profile.state.casefold() in allowed
        criterion = "Resident state"
        criteria.append(
            EligibilityCriterionResult(
                criterion=criterion,
                status="met" if result else "needs_review",
                detail=(
                    "Synthetic state matches the configured allowance."
                    if result
                    else "State was not provided or could not be confirmed."
                ),
            )
        )
        (matched if result else missing).append(criterion)

    if "allowed_genders" in rules:
        allowed = {str(value).casefold() for value in rules["allowed_genders"]}
        result = profile.gender is not None and profile.gender.casefold() in allowed
        criterion = "Gender eligibility"
        criteria.append(
            EligibilityCriterionResult(
                criterion=criterion,
                status="met" if result else "needs_review",
                detail=(
                    "Synthetic gender matches the configured allowance."
                    if result
                    else "Gender was not provided or could not be confirmed."
                ),
            )
        )
        (matched if result else missing).append(criterion)

    if "allowed_categories" in rules:
        allowed = {str(value).casefold() for value in rules["allowed_categories"]}
        result = profile.category is not None and profile.category.casefold() in allowed
        criterion = "Applicant category"
        criteria.append(
            EligibilityCriterionResult(
                criterion=criterion,
                status="met" if result else "needs_review",
                detail=(
                    "Synthetic applicant category matches the configured allowance."
                    if result
                    else "Applicant category was not provided or could not be confirmed."
                ),
            )
        )
        (matched if result else missing).append(criterion)

    if not rules:
        assessment = "needs_review"
    elif missing:
        assessment = "not_match"
    elif any(item.status == "needs_review" for item in criteria):
        assessment = "needs_review"
    else:
        assessment = "potential_match"

    guidance = (
        "Review the official source and application procedure before applying."
        if assessment == "potential_match"
        else "Review the scheme's official source for missing or unconfirmed criteria."
    )
    return SchemeEligibilityResponse(
        scheme_id=scheme.id,
        assessment=assessment,
        matched_criteria=matched,
        missing_criteria=missing,
        criteria=criteria,
        application_guidance=guidance,
        disclaimer=(
            "This is a non-binding synthetic eligibility assessment. "
            "Official verification is required."
        ),
    )


@router.get(
    "/{scheme_id}/history",
    response_model=list[SchemeUpdateHistoryResponse],
)
def get_scheme_history(
    scheme_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles("admin")),
) -> list[SchemeUpdateHistory]:
    if _admin.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions",
        )
    scheme = db.get(GovernmentScheme, scheme_id)
    if scheme is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scheme not found",
        )
    return list(
        db.scalars(
            select(SchemeUpdateHistory)
            .where(SchemeUpdateHistory.scheme_id == scheme_id)
            .order_by(SchemeUpdateHistory.created_at, SchemeUpdateHistory.id)
        )
    )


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
    snapshot = data.model_dump(mode="json")
    updates = data.model_dump(exclude={"source_url"})
    updates["source_url"] = str(data.source_url)
    for field, value in updates.items():
        setattr(scheme, field, value)
    db.flush()
    db.add(
        SchemeUpdateHistory(
            scheme_id=scheme.id,
            changed_by_user_id=_admin.id,
            action="update",
            snapshot=snapshot,
        )
    )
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
    db.add(
        SchemeUpdateHistory(
            scheme_id=scheme.id,
            changed_by_user_id=_admin.id,
            action="deactivate",
            snapshot={
                "name": scheme.name,
                "category": scheme.category,
                "is_active": False,
            },
        )
    )
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
