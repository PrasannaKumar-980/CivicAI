import logging

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.config import settings
from app.models import User
from app.routers.users import get_current_user, require_roles
from app.schemas.ai import (
    ComplaintClassificationRequest,
    ComplaintClassificationResponse,
    GeminiSampleResponse,
    GeminiStatusResponse,
)
from app.services.complaint_intelligence import classify_synthetic_complaint
from app.services.gemini_service import (
    GeminiNotConfiguredError,
    GeminiProviderError,
    GeminiResponseError,
    GeminiTimeoutError,
    gemini_service,
)

logger = logging.getLogger(__name__)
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
