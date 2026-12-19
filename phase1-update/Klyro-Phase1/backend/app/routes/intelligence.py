from fastapi import APIRouter, Depends, HTTPException, Request

from app.routes.auth import current_user
from app.schemas.intelligence import (
    IntelligenceRequest,
    IntelligenceResponse,
)
from app.services.intelligence_service import IntelligenceService


router = APIRouter(
    prefix="/api/v1/intelligence",
    tags=["Intelligence"],
)


def get_intelligence_service(request: Request) -> IntelligenceService:
    return request.app.state.intelligence_service


@router.get("/health")
async def intelligence_health(request: Request, user=Depends(current_user)):
    memory_service = request.app.state.memory_service

    return {
        "status": "available",
        "engine": "deterministic",
        "memory_source": "Geniffy",
        "memory_service_configured": (
            memory_service.integration.is_configured
        ),
    }


@router.post(
    "/analyze",
    response_model=IntelligenceResponse,
)
async def analyze_problem(
    payload: IntelligenceRequest,
    request: Request,
    user=Depends(current_user),
):
    project = request.app.state.auth_service.require_project(user, payload.project)
    payload.project = project["slug"]
    service = get_intelligence_service(request)

    try:
        return await service.analyze(payload)

    except Exception as exc:
        # Keep internal exception details out of the public API response.
        raise HTTPException(
            status_code=503,
            detail=(
                "The intelligence engine could not retrieve or "
                "analyze project memories."
            ),
        ) from exc