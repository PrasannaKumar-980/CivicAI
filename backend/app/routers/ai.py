import logging

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.config import settings
from app.models import User
from app.routers.users import require_roles
from app.schemas.ai import GeminiSampleResponse, GeminiStatusResponse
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
