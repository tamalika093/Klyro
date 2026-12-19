from fastapi import APIRouter, Query, Request

from app.schemas.memory import (
    BriefingResponse,
    ContextResponse,
)

router = APIRouter(
    prefix="/api/v1/memory",
    tags=["Memory briefing"],
)


def get_service(request: Request):
    return request.app.state.memory_service


@router.get("/briefing", response_model=BriefingResponse)
async def get_briefing(
    request: Request,
    cue: str = Query(min_length=3, max_length=1000),
    project: str | None = Query(default=None, max_length=100),
):
    service = get_service(request)
    text = await service.briefing(cue=cue, project=project)

    return BriefingResponse(cue=cue, project=project, briefing=text)


@router.get("/context", response_model=ContextResponse)
async def get_context(
    request: Request,
    question: str = Query(min_length=3, max_length=1000),
    limit: int = Query(default=12, ge=1, le=50),
):
    service = get_service(request)
    text = await service.context(question, limit=limit)

    return ContextResponse(question=question, context=text)
