from fastapi import APIRouter, HTTPException, Request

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
async def intelligence_health(request: Request):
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
):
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