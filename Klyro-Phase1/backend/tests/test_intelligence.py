from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.models.memory import MemoryStatus, MemoryType
from app.schemas.intelligence import IntelligenceRequest
from app.services.intelligence_service import IntelligenceService


def make_memory(
    *,
    memory_type=MemoryType.FAILED_ATTEMPT,
    title="FastAPI router prefix problem",
    content="The endpoint returned 404 because the router prefix was incorrect.",
    status=MemoryStatus.PENDING,
    evidence=None,
    project="Memo",
    days_old=5,
):
    now = datetime.now(timezone.utc)
    created_at = now - timedelta(days=days_old)

    return SimpleNamespace(
        id=uuid4(),
        memory_type=memory_type,
        title=title,
        content=content,
        status=status,
        evidence=evidence or [],
        tags=["fastapi", "routing"],
        project=project,
        created_at=created_at,
        updated_at=created_at,
    )


class FakeMemoryService:
    def __init__(self, memories=None):
        self.memories = memories or []
        self.queries = []

    async def list(
        self,
        *,
        project=None,
        memory_type=None,
        status=None,
        query=None,
        limit=20,
        offset=0,
    ):
        self.queries.append(query)

        records = self.memories

        if project:
            records = [
                memory
                for memory in records
                if memory.project.lower() == project.lower()
            ]

        if query:
            terms = query.lower().split()

            records = [
                memory
                for memory in records
                if any(
                    term in (
                        memory.title + " " + memory.content
                    ).lower()
                    for term in terms
                )
            ]

        return SimpleNamespace(
            items=records[offset:offset + limit],
            total=len(records),
            limit=limit,
            offset=offset,
        )


@pytest.fixture
def request_payload():
    return IntelligenceRequest(
        problem=(
            "FastAPI endpoint returns 404 because of router prefix"
        ),
        error_message="HTTP 404 Not Found",
        task="Register the API router correctly",
        project="Memo",
        technologies=["Python", "FastAPI"],
        environment={
            "python": "3.14",
            "framework": "FastAPI",
        },
        agent_id="agent-b",
    )


@pytest.mark.asyncio
async def test_retrieves_relevant_failed_attempt(request_payload):
    memory = make_memory()

    memory_service = FakeMemoryService([memory])
    engine = IntelligenceService(memory_service)

    result = await engine.analyze(request_payload)

    assert result.memories_analyzed == 1
    assert result.relevant_memories == 1
    assert len(result.avoid) == 1
    assert result.avoid[0].memory_id == str(memory.id)


@pytest.mark.asyncio
async def test_recommends_only_evidence_backed_verified_solution(
    request_payload,
):
    verified = make_memory(
        memory_type=MemoryType.VERIFIED_SOLUTION,
        title="Correct FastAPI router prefix",
        content=(
            "Register the router with the intended prefix. "
            "The endpoint then returns HTTP 200."
        ),
        status=MemoryStatus.VERIFIED,
        evidence=[
            "The endpoint returned HTTP 200.",
            "The API integration test passed.",
        ],
    )

    memory_service = FakeMemoryService([verified])
    engine = IntelligenceService(memory_service)

    result = await engine.analyze(request_payload)

    assert len(result.try_recommendations) == 1
    assert result.try_recommendations[0].memory_id == str(verified.id)
    assert len(result.try_recommendations[0].evidence) == 2


@pytest.mark.asyncio
async def test_does_not_recommend_unverified_solution(request_payload):
    unverified = make_memory(
        memory_type=MemoryType.VERIFIED_SOLUTION,
        title="Possible FastAPI router fix",
        content="Try changing the router prefix.",
        status=MemoryStatus.PENDING,
        evidence=[],
    )

    memory_service = FakeMemoryService([unverified])
    engine = IntelligenceService(memory_service)

    result = await engine.analyze(request_payload)

    assert result.try_recommendations == []
    assert len(result.review) == 1
    assert any(
        "No evidence-backed verified solution" in warning
        for warning in result.warnings
    )


@pytest.mark.asyncio
async def test_irrelevant_memory_is_not_recommended(request_payload):
    irrelevant = make_memory(
        title="CSS button alignment",
        content="The dashboard button needed a margin adjustment.",
    )

    memory_service = FakeMemoryService([irrelevant])
    engine = IntelligenceService(memory_service)

    result = await engine.analyze(request_payload)

    assert result.relevant_memories == 0
    assert result.avoid == []
    assert result.try_recommendations == []
    assert result.matches == []


@pytest.mark.asyncio
async def test_empty_retrieval_returns_warning(request_payload):
    memory_service = FakeMemoryService([])
    engine = IntelligenceService(memory_service)

    result = await engine.analyze(request_payload)

    assert result.memories_analyzed == 0
    assert result.relevant_memories == 0
    assert result.confidence == 0
    assert result.warnings


@pytest.mark.asyncio
async def test_old_memory_receives_freshness_penalty(request_payload):
    recent = make_memory(days_old=5)
    old = make_memory(days_old=900)

    engine = IntelligenceService(FakeMemoryService())

    recent_score, _ = engine._score_memory(request_payload, recent)
    old_score, reasons = engine._score_memory(request_payload, old)

    assert recent_score > old_score
    assert any("Older memory" in reason for reason in reasons)


@pytest.mark.asyncio
async def test_related_failure_and_solution_are_flagged_for_review(
    request_payload,
):
    failure = make_memory(
        memory_type=MemoryType.FAILED_ATTEMPT,
        title="Incorrect FastAPI router prefix returns 404",
        content=(
            "Registering the router under the wrong prefix "
            "causes the endpoint to return HTTP 404."
        ),
    )

    solution = make_memory(
        memory_type=MemoryType.VERIFIED_SOLUTION,
        title="Correct FastAPI router prefix returns 200",
        content=(
            "Registering the router under the intended prefix "
            "makes the endpoint return HTTP 200."
        ),
        status=MemoryStatus.VERIFIED,
        evidence=["Automated endpoint test returned HTTP 200."],
    )

    engine = IntelligenceService(
        FakeMemoryService([failure, solution])
    )

    result = await engine.analyze(request_payload)

    assert result.potential_conflicts
    assert len(result.potential_conflicts[0].memory_ids) == 2
    assert any(
        "Potentially conflicting outcomes" in warning
        for warning in result.warnings
    )


@pytest.mark.asyncio
async def test_search_uses_multiple_context_queries(request_payload):
    memory_service = FakeMemoryService([])
    engine = IntelligenceService(memory_service)

    await engine.analyze(request_payload)

    assert len(memory_service.queries) >= 1
    assert len(memory_service.queries) <= 3

@pytest.mark.asyncio
async def test_old_pytest_import_failure_is_not_relevant(
    request_payload,
):
    memory = make_memory(
        title="Memo Live API Integration Test",
        content=(
            "Agent A encountered a ModuleNotFoundError when "
            "running tests from the project root because the "
            "app package is inside the backend directory. "
            "Running python -m pytest from the backend "
            "directory resolved the issue."
        ),
        evidence=[
            "Running python -m pytest from the backend "
            "directory successfully executed the test suite."
        ],
    )

    engine = IntelligenceService(
        FakeMemoryService([memory])
    )

    score, reasons = engine._score_memory(
        request_payload,
        memory,
    )

    assert score == 0.0
    assert reasons == []

    result = await engine.analyze(request_payload)

    assert result.relevant_memories == 0
    assert result.avoid == []
    assert result.try_recommendations == []
    assert result.review == []
    assert result.matches == []
    assert result.confidence == 0.0

@pytest.mark.asyncio
async def test_verified_solution_goes_to_try_not_review(
    request_payload,
):
    verified = make_memory(
        memory_type=MemoryType.VERIFIED_SOLUTION,
        title="Correct FastAPI router prefix",
        content=(
            "Register the FastAPI router with the intended prefix. "
            "The endpoint returns HTTP 200 after registration."
        ),
        status=MemoryStatus.VERIFIED,
        evidence=[
            "The endpoint returned HTTP 200.",
            "The automated router registration test passed.",
        ],
    )

    engine = IntelligenceService(
        FakeMemoryService([verified])
    )

    result = await engine.analyze(request_payload)

    assert len(result.try_recommendations) == 1
    assert result.review == []
    assert result.avoid == []

@pytest.mark.asyncio
async def test_regression_is_treated_as_failed_attempt(request_payload):
    regression = make_memory(
        memory_type=MemoryType.REGRESSION,
        title="Router prefix regression returns 404",
        content=(
            "After refactor the FastAPI router prefix regressed and "
            "the endpoint returned 404 again."
        ),
        status=MemoryStatus.PENDING,
    )

    engine = IntelligenceService(FakeMemoryService([regression]))
    result = await engine.analyze(request_payload)

    assert len(result.avoid) == 1
    assert result.avoid[0].memory_id == str(regression.id)


@pytest.mark.asyncio
async def test_retrieval_failure_bubbles_up(request_payload):
    class FailingMemoryService:
        async def list(self, **kwargs):
            raise RuntimeError("Geniffy unavailable")

    engine = IntelligenceService(FailingMemoryService())

    with pytest.raises(RuntimeError):
        await engine.analyze(request_payload)
