import json
from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

import pytest

from app.models.memory import MemoryType
from app.schemas.memory import MemoryCreate, MemoryUpdate
from app.services.memory_service import (
    MemoryNotFoundError,
    MemoryService,
)


class FakeNotFoundError(Exception):
    status_code = 404


class FakeSources:
    def __init__(self, store):
        self.store = store
        self.list_cursors = []

    async def get(self, source_id=None, external_id=None):
        if external_id:
            source = self.store.get(external_id)
        else:
            source = next(
                (
                    value for value in self.store.values()
                    if value.id == source_id
                ),
                None,
            )

        if source is None:
            raise FakeNotFoundError("Not found")

        return source

    async def text(self, source_id=None, external_id=None):
        source = await self.get(
            source_id=source_id,
            external_id=external_id,
        )
        return source.text

    async def list(self, limit=100, cursor=0, labels=None):
        self.list_cursors.append(cursor)

        sources = list(self.store.values())

        if labels:
            sources = [
                source for source in sources
                if all(
                    source.labels.get(key) == value
                    for key, value in labels.items()
                )
            ]

        page = sources[cursor:cursor + limit]
        next_cursor = (
            cursor + limit
            if cursor + limit < len(sources)
            else None
        )

        return SimpleNamespace(
            sources=page,
            total=len(sources),
            next=next_cursor,
        )


class FakeMemories:
    def __init__(self, store):
        self.store = store
        self.corrected = []

    async def add(self, text, title=None, labels=None, external_id=None):
        existing = self.store.get(external_id)

        source = SimpleNamespace(
            id=existing.id if existing else str(uuid4()),
            external_id=external_id,
            title=title,
            labels=labels or {},
            text=text,
            added_at=datetime.now(timezone.utc).isoformat(),
        )

        self.store[external_id] = source
        return source

    async def list(self, limit=50, cursor=0):
        memories = [
            SimpleNamespace(
                id=index + 1,
                source=SimpleNamespace(id=source.id),
            )
            for index, source in enumerate(self.store.values())
        ]

        return SimpleNamespace(memories=memories, next=None)

    async def correct(self, memory_id, text):
        self.corrected.append((memory_id, text))

    async def get(self, memory_id):
        for entry in await self.list():
            if entry.id == memory_id:
                return entry
        return None


class FakeSpace:
    def __init__(self):
        self.store = {}
        self.sources = FakeSources(self.store)
        self.memories = FakeMemories(self.store)

    async def search(self, q, limit=10, labels=None):
        matches = []

        for source in self.store.values():
            if labels and not all(
                source.labels.get(k) == v
                for k, v in labels.items()
            ):
                continue

            data = json.loads(source.text)
            if q.lower() in (
                data["title"] + " " + data["content"]
            ).lower():
                ref = SimpleNamespace(id=source.id)
                matches.append(SimpleNamespace(source=ref))
                matches.append(SimpleNamespace(source=ref))

        return matches[:limit]

    async def briefing(self, *, cue="", project=None, budget_chars=6000):
        return f"Briefing for {cue}"

    async def context(self, question, *, limit=12, **kwargs):
        return f"Context for {question}"


class FakeClient:
    def __init__(self, space):
        self._space = space

    def space(self, name):
        return self._space

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False


class FakeIntegration:
    def __init__(self):
        self.space = FakeSpace()

    def create_client(self):
        return FakeClient(self.space)

    def get_space(self, client):
        return client.space("memo_shared_project")


@pytest.fixture
def integration():
    return FakeIntegration()


@pytest.fixture
def service(integration):
    return MemoryService(integration)


@pytest.mark.asyncio
async def test_create_and_get_memory(service):
    payload = MemoryCreate(
        memory_type="failed_attempt",
        title="Incorrect router prefix",
        content="The endpoint returned 404 due to an incorrect prefix.",
    )

    created = await service.create(payload)
    retrieved = await service.get(created.id)

    assert retrieved.id == created.id
    assert retrieved.title == created.title


@pytest.mark.asyncio
async def test_update_keeps_external_id(service, integration):
    created = await service.create(
        MemoryCreate(
            memory_type="failed_attempt",
            title="Failed approach",
            content="The original approach did not work.",
        )
    )

    original_source_id = integration.space.store[str(created.id)].id

    updated = await service.update(
        created.id,
        MemoryUpdate(tags=["updated"]),
    )

    assert updated.tags == ["updated"]
    assert integration.space.store[str(created.id)].id == original_source_id


@pytest.mark.asyncio
async def test_missing_memory_raises_not_found(service):
    with pytest.raises(MemoryNotFoundError):
        await service.get(uuid4())


@pytest.mark.asyncio
async def test_verified_solution_requires_evidence(service):
    created = await service.create(
        MemoryCreate(
            memory_type="verified_solution",
            title="Unverified solution",
            content="A proposed fix without verification.",
        )
    )

    with pytest.raises(ValueError):
        await service.update(
            created.id,
            MemoryUpdate(status="verified"),
        )


@pytest.mark.asyncio
async def test_search_deduplicates_sources(service):
    await service.create(
        MemoryCreate(
            memory_type="failed_attempt",
            title="Python import failure",
            content="Import failed from the project root.",
        )
    )

    result = await service.list(query="Python import failure")

    assert result.total == 1
    assert len(result.items) == 1


@pytest.mark.asyncio
async def test_pagination_follows_geniffy_cursor(service, integration):
    for index in range(105):
        await service.create(
            MemoryCreate(
                memory_type="failed_attempt",
                title=f"Failure record {index:03}",
                content=f"Test failure record number {index}.",
            )
        )

    result = await service.list(limit=5, offset=100)

    assert len(result.items) == 5
    assert result.total == 105
    assert integration.space.sources.list_cursors == [0, 100]


@pytest.mark.asyncio
async def test_unrelated_sources_are_ignored(service, integration):
    integration.space.store["not-a-uuid"] = SimpleNamespace(
        id="unrelated-source",
        external_id="not-a-uuid",
        labels={"test": "integration"},
        text="This is not a Memo record.",
    )

    result = await service.list()

    assert result.total == 0


@pytest.mark.asyncio
async def test_briefing_uses_geniffy_briefing(service):
    text = await service.briefing("router prefix 404", project="Memo")

    assert text == "Briefing for router prefix 404"


@pytest.mark.asyncio
async def test_context_uses_geniffy_context(service):
    text = await service.context("what fixed the 404", limit=5)

    assert text == "Context for what fixed the 404"


@pytest.mark.asyncio
async def test_correct_updates_geniffy_and_marks_memory_rejected(service, integration):
    created = await service.create(
        MemoryCreate(
            memory_type="verified_solution",
            title="Fix router prefix",
            content="Changed the prefix to /api/v1/memories.",
            evidence=["HTTP 200 after fix"],
        )
    )

    corrected = await service.correct(created.id, "The fix stopped working after refactor.")

    assert corrected.id == created.id
    assert corrected.status.value == "rejected"
    assert integration.space.memories.corrected
    assert "stopped working" in integration.space.memories.corrected[0][1]
