from fastapi import APIRouter
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from backend.app.core.logger import logger
from backend.app.database.session import SessionLocal

router = APIRouter(
    prefix="/health",
    tags=["Health"],
)


@router.get("/live")
def liveness_check():
    """Application availability only -- never touches the database."""
    return {"status": "alive"}


@router.get("/")
def health_check():
    """Readiness: the application is up AND the database answers.

    Returns 503 (not an unhandled 500) when the database is
    unreachable, so the two conditions can be told apart.
    """
    db = SessionLocal()

    try:
        db.execute(text("SELECT 1"))

        return {
            "status": "healthy",
            "database": "connected"
        }

    except SQLAlchemyError as error:
        logger.error("Database health check failed: %s", type(error).__name__)

        return JSONResponse(
            status_code=503,
            content={
                "status": "unhealthy",
                "database": "unavailable",
            },
        )

    finally:
        db.close()
