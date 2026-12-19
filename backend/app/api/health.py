from fastapi import APIRouter, status
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.database import check_database_connection

router = APIRouter(tags=["Health"])


@router.get("/health", summary="Service health check")
def health_check() -> dict[str, str]:
    """Return minimal service liveness status."""
    settings = get_settings()
    return {
        "status": "ok",
        "service": settings.app_name,
        "environment": settings.app_env,
        "version": settings.app_version,
    }


@router.get("/health/db", summary="PostgreSQL connectivity check")
async def database_health_check() -> JSONResponse:
    """Verify PostgreSQL connectivity using a SQLAlchemy session and SELECT 1."""
    is_connected, detail = await check_database_connection()
    if is_connected:
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "status": "ok",
                "database": "connected",
                "query": "SELECT 1",
            },
        )

    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={
            "status": "error",
            "database": "disconnected",
            "detail": detail,
        },
    )
