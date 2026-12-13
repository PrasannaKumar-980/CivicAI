from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.models import User
from app.routers.users import get_current_user, require_roles
from app.schemas.ai import (
    ComplaintClassificationRequest,
    ComplaintClassificationResponse,
    GeminiSampleResponse,
    GeminiStatusResponse,
)
from app.schemas.assistant import AssistantRequest, AssistantResponse
from app.services.citizen_assistant import (
    answer_citizen_question,
    assistant_rate_limiter,
)
from app.services.complaint_intelligence import classify_synthetic_complaint
from app.services.gemini_service import (
    GeminiNotConfiguredError,
    GeminiProviderError,
    GeminiResponseError,
    GeminiTimeoutError,
    gemini_service,
)

router = APIRouter()

_SAFE_SAMPLE_PROMPT = (
    "In one short sentence, explain why clear public service information "
    "benefits a community."
)


@router.get("/status", response_model=GeminiStatusResponse)
def gemini_status() -> GeminiStatusResponse:
    return GeminiStatusResponse(
        provider="gemini",
        configured=gemini_service.is_configured(),
        model=settings.GEMINI_MODEL,
        connectivity="not_checked",
    )


@router.post("/test", response_model=GeminiSampleResponse)
def test_gemini(
    _admin: User = Depends(require_roles("admin")),
) -> GeminiSampleResponse:
    try:
        response = gemini_service.generate_text(_SAFE_SAMPLE_PROMPT)
    except GeminiNotConfiguredError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Gemini is not configured.",
        ) from exc
    except GeminiTimeoutError as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="Gemini request timed out.",
        ) from exc
    except (GeminiProviderError, GeminiResponseError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Gemini request failed.",
        ) from exc

    return GeminiSampleResponse(
        model=settings.GEMINI_MODEL,
        response=response,
    )


@router.post(
    "/classify-complaint",
    response_model=ComplaintClassificationResponse,
)
def classify_complaint(
    request: ComplaintClassificationRequest,
    _current_user: User = Depends(get_current_user),
) -> ComplaintClassificationResponse:
    try:
        return classify_synthetic_complaint(request)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI classification configuration is invalid.",
        ) from exc
    except GeminiNotConfiguredError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Gemini is not configured.",
        ) from exc
    except GeminiTimeoutError as exc:
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="Gemini request timed out.",
        ) from exc
    except GeminiProviderError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Gemini request failed.",
        ) from exc


@router.post("/assistant", response_model=AssistantResponse)
def ask_citizen_assistant(
    request: AssistantRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> AssistantResponse:
    if not assistant_rate_limiter.allow(current_user.id):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Assistant request limit reached. Please try again shortly.",
        )
    return answer_citizen_question(db, request.question)
