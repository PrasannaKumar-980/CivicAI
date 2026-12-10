import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/check")
def database_check(db: Session = Depends(get_db)) -> dict[str, str]:
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        logger.exception("Database health check failed")
        raise HTTPException(
            status_code=503,
            detail="Database connection failed.",
        ) from exc

    dialect = db.get_bind().dialect.name
    database_name = {
        "postgresql": "PostgreSQL",
        "sqlite": "SQLite",
    }.get(dialect, dialect)
    return {
        "status": "success",
        "database": database_name,
        "message": "Database connected successfully",
    }
