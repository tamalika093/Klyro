from fastapi import APIRouter, Request, status
from fastapi.responses import JSONResponse

router = APIRouter(tags=["Health"])


@router.get("/health", summary="Liveness check")
def health_check(request: Request):
    """Liveness only: confirms the API process is responding."""
    return {
        "status": "ok",
        "service": request.app.state.settings.app_name,
        "integrations": {
            "geniffy": {
                "configured": request.app.state.settings.geniffy_configured
            }
        },
    }


@router.get("/ready", summary="Readiness check")
def readiness_check(request: Request):
    """Configuration readiness; does not claim a live Geniffy round-trip."""
    settings = request.app.state.settings
    configured = settings.geniffy_configured
    payload = {
        "status": "ready" if configured else "not_ready",
        "service": settings.app_name,
        "checks": {
            "geniffy_credentials_configured": configured,
            "database_configured": bool(settings.database_path.strip()),
        },
        "note": "Credential presence is checked; live Geniffy connectivity is not probed.",
    }
    return JSONResponse(
        status_code=status.HTTP_200_OK if configured else status.HTTP_503_SERVICE_UNAVAILABLE,
        content=payload,
    )
