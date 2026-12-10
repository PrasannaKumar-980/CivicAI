from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.routers import auth, complaints, database, health, schemes, users

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-Powered Integrated Government Citizen Services Platform",
    docs_url="/docs",
    redoc_url="/redoc",
)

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


@app.get("/")
def home() -> dict[str, str]:
    return {
        "application": settings.APP_NAME,
        "message": "Welcome to the Government Intelligence Platform",
        "status": "running",
    }
