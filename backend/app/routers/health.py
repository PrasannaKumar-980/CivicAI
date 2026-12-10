from fastapi import APIRouter

from app.core.config import settings

router = APIRouter()


@router.get("/")
def health_check() -> dict[str, str]:
    return {
        "status": "success",
        "message": f"{settings.APP_NAME} backend is running",
    }


@router.get("/details")
def health_details() -> dict[str, str]:
    return {
        "application": settings.APP_NAME,
        "status": "healthy",
        "version": settings.APP_VERSION,
    }
