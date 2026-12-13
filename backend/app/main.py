from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import settings
from app.routers import (
    ai,
    analytics,
    auth,
    complaints,
    database,
    government_services,
    government_intelligence,
    health,
    notifications,
    schemes,
    scheme_applications,
    scheme_application_documents,
    service_requests,
    users,
)

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-Powered Integrated Government Citizen Services Platform",
    docs_url="/docs",
    redoc_url="/redoc",
)


@app.exception_handler(RequestValidationError)
async def validation_error_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    errors = [
        {
            "loc": error["loc"],
            "msg": error["msg"],
            "type": error["type"],
        }
        for error in exc.errors()
    ]
    return JSONResponse(status_code=422, content={"detail": errors})


app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_ORIGIN],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(
    health.router,
    prefix=f"{settings.API_PREFIX}/health",
    tags=["Health"],
)
app.include_router(
    database.router,
    prefix=f"{settings.API_PREFIX}/database",
    tags=["Database"],
)
app.include_router(
    auth.router,
    prefix=f"{settings.API_PREFIX}/auth",
    tags=["Authentication"],
)
app.include_router(
    users.router,
    prefix=f"{settings.API_PREFIX}/users",
    tags=["Users"],
)
app.include_router(
    complaints.router,
    prefix=f"{settings.API_PREFIX}/complaints",
    tags=["Complaints"],
)
app.include_router(
    schemes.router,
    prefix=f"{settings.API_PREFIX}/schemes",
    tags=["Government Schemes"],
)
app.include_router(
    scheme_applications.router,
    prefix=f"{settings.API_PREFIX}/scheme-applications",
    tags=["Scheme Applications"],
)
app.include_router(
    scheme_application_documents.router,
    prefix=f"{settings.API_PREFIX}/scheme-applications",
    tags=["Scheme Application Documents"],
)
app.include_router(
    government_services.router,
    prefix=f"{settings.API_PREFIX}/services",
    tags=["Government Services"],
)
app.include_router(
    service_requests.router,
    prefix=f"{settings.API_PREFIX}/service-requests",
    tags=["Government Service Requests"],
)
app.include_router(
    ai.router,
    prefix=f"{settings.API_PREFIX}/ai",
    tags=["AI"],
)
app.include_router(
    analytics.router,
    prefix=f"{settings.API_PREFIX}/analytics",
    tags=["Analytics"],
)
app.include_router(
    government_intelligence.router,
    prefix=f"{settings.API_PREFIX}/admin/intelligence",
    tags=["Government Intelligence"],
)
app.include_router(
    notifications.router,
    prefix=f"{settings.API_PREFIX}/notifications",
    tags=["Notifications"],
)


@app.get("/")
def home() -> dict[str, str]:
    return {
        "application": settings.APP_NAME,
        "message": "Welcome to the Government Intelligence Platform",
        "status": "running",
    }
