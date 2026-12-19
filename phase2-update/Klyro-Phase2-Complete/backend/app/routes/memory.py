from fastapi import APIRouter, Depends, HTTPException, Query, Request
from app.routes.auth import current_user
from app.schemas.memory import BriefingResponse, ContextResponse

router = APIRouter(prefix="/api/v1/memory", tags=["Memory briefing"])

def get_service(request: Request):
    return request.app.state.memory_service

@router.get("/briefing", response_model=BriefingResponse)
async def get_briefing(request: Request, cue: str = Query(min_length=3, max_length=1000),
                       project: str = Query(min_length=1, max_length=100),
                       user=Depends(current_user)):
    project_record = request.app.state.auth_service.require_project(user, project)
    text = await get_service(request).briefing(cue=cue, project=project_record["slug"])
    return BriefingResponse(cue=cue, project=project_record["slug"], briefing=text)

@router.get("/context", response_model=ContextResponse)
async def get_context(request: Request, question: str = Query(min_length=3, max_length=1000),
                      project: str = Query(min_length=1, max_length=100),
                      limit: int = Query(default=12, ge=1, le=50),
                      user=Depends(current_user)):
    project_record = request.app.state.auth_service.require_project(user, project)
    # Geniffy's general context endpoint is space-wide. Use project-filtered
    # retrieval instead to prevent cross-workspace disclosure.
    result = await get_service(request).list(project=project_record["slug"], query=question, limit=limit)
    memories = result.items
    context = "\\n\\n".join(f"[{m.memory_type.value}] {m.title}\\n{m.content}" for m in memories)
    return ContextResponse(question=question, context=context or "Nothing is known about this project question yet.")
