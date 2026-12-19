from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, Request, status

from app.schemas.memory import (
    CorrectionRequest,
    CorrectionResponse,
    MemoryCreate,
    MemoryListResponse,
    MemoryResponse,
    MemoryUpdate,
)
from app.services.memory_service import (
    MemoryNotFoundError,
    MemoryService,
)

router = APIRouter(
    prefix="/api/v1/memories",
    tags=["Memories"],
)


def get_service(request: Request) -> MemoryService:
    return request.app.state.memory_service


@router.post(
    "",
    response_model=MemoryResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_memory(
    payload: MemoryCreate,
    request: Request,
):
    service = get_service(request)

    try:
        return await service.create(payload)
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Unable to save memory to Geniffy.",
        ) from exc


@router.get(
    "",
    response_model=MemoryListResponse,
)
async def list_memories(
    request: Request,
    project: str | None = None,
    memory_type: str | None = None,
    memory_status: str | None = Query(
        default=None,
        alias="status",
    ),
    query: str | None = Query(default=None, max_length=500),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
):
    service = get_service(request)

    try:
        return await service.list(
            project=project,
            memory_type=memory_type,
            status=memory_status,
            query=query,
            limit=limit,
            offset=offset,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Unable to retrieve memories from Geniffy.",
        ) from exc


@router.get(
    "/{memory_id}",
    response_model=MemoryResponse,
)
async def get_memory(
    memory_id: UUID,
    request: Request,
):
    service = get_service(request)

    try:
        return await service.get(memory_id)
    except MemoryNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail="Memory not found.",
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Unable to retrieve memory from Geniffy.",
        ) from exc


@router.patch(
    "/{memory_id}",
    response_model=MemoryResponse,
)
async def update_memory(
    memory_id: UUID,
    payload: MemoryUpdate,
    request: Request,
):
    service = get_service(request)

    try:
        return await service.update(memory_id, payload)
    except MemoryNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail="Memory not found.",
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=422,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Unable to update memory in Geniffy.",
        ) from exc


@router.post(
    "/{memory_id}/correct",
    response_model=CorrectionResponse,
)
async def correct_memory(
    memory_id: UUID,
    payload: CorrectionRequest,
    request: Request,
):
    """Correct a learned memory when a fix stops working."""
    service = get_service(request)

    try:
        corrected = await service.correct(memory_id, payload.text)
    except MemoryNotFoundError as exc:
        raise HTTPException(
            status_code=404,
            detail="Memory not found.",
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Unable to correct memory in Geniffy.",
        ) from exc

    return CorrectionResponse(
        memory_id=corrected.id,
        status=corrected.status,
        corrected=True,
    )
