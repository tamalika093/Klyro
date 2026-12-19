from fastapi import APIRouter, Request

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check(request: Request):
    settings = request.app.state.settings

    return {
        "status": "ok",
        "service": settings.app_name,
        "integrations": {
            "geniffy": {
                "configured": settings.geniffy_configured
            }
        },
    }