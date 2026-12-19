import json
import re
from datetime import datetime, timezone
from uuid import UUID, uuid4

from pydantic import ValidationError

from app.integrations.geniffy.client import GeniffyIntegration
from app.models.memory import MemoryStatus, MemoryType
from app.schemas.memory import (
    MemoryCreate,
    MemoryListResponse,
    MemoryResponse,
    MemoryUpdate,
)


SOURCE_PAGE_SIZE = 100
MAX_SOURCE_PAGES = 5
MAX_TOTAL_SOURCES = SOURCE_PAGE_SIZE * MAX_SOURCE_PAGES
SEARCH_RESULT_LIMIT = 50


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def slug(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9_.-]+", "-", value)
    return value.strip("-") or "unknown"


def labels_for(record: MemoryResponse) -> dict[str, str]:
    labels = {
        "project": slug(record.project),
        "memory_type": record.memory_type.value,
        "status": record.status.value,
        "agent": slug(record.agent_id),
    }

    if record.session_id:
        labels["session"] = slug(record.session_id)

    return labels


class MemoryNotFoundError(Exception):
    pass


class MemoryService:
    def __init__(self, integration: GeniffyIntegration):
        self.integration = integration

    def _get_space(self, client):
        return self.integration.get_space(client)

    @staticmethod
    def _is_not_found(exc: Exception) -> bool:
        return (
            exc.__class__.__name__ == "NotFoundError"
            or getattr(exc, "status_code", None) == 404
            or getattr(exc, "status", None) == 404
        )

    @staticmethod
    def _parse_record(raw_text: str, expected_id=None):
        try:
            data = json.loads(raw_text)
            record = MemoryResponse.model_validate(data)
        except (json.JSONDecodeError, ValidationError, ValueError, TypeError):
            return None

        if expected_id is not None and record.id != expected_id:
            return None

        return record

    async def _record_from_source(self, space, source):
        external_id = getattr(source, "external_id", None)
        source_id = getattr(source, "id", None)

        if not external_id or not source_id:
            return None

        try:
            memory_id = UUID(str(external_id))
        except (ValueError, TypeError):
            return None

        labels = getattr(source, "labels", None) or {}
        valid_types = {item.value for item in MemoryType}

        if labels.get("memory_type") not in valid_types:
            return None

        raw_text = await space.sources.text(source_id=source_id)
        return self._parse_record(raw_text, expected_id=memory_id)

    async def create(self, payload: MemoryCreate) -> MemoryResponse:
        now = utc_now()

        record = MemoryResponse(
            id=uuid4(),
            memory_type=payload.memory_type,
            title=payload.title,
            content=payload.content,
            project=payload.project,
            agent_id=payload.agent_id,
            session_id=payload.session_id,
            status=payload.status,
            evidence=payload.evidence,
            tags=payload.tags,
            created_at=now,
            updated_at=now,
        )

        async with self.integration.create_client() as client:
            space = self._get_space(client)

            source = await space.memories.add(
                record.model_dump_json(),
                title=record.title,
                labels=labels_for(record),
                external_id=str(record.id),
            )

            if getattr(source, "external_id", None) != str(record.id):
                raise RuntimeError(
                    "Geniffy did not confirm the expected external ID."
                )

        return record

    async def get(self, memory_id: UUID) -> MemoryResponse:
        async with self.integration.create_client() as client:
            space = self._get_space(client)

            try:
                source = await space.sources.get(
                    external_id=str(memory_id)
                )
            except Exception as exc:
                if self._is_not_found(exc):
                    raise MemoryNotFoundError from exc
                raise

            raw_text = await space.sources.text(
                source_id=source.id
            )

        record = self._parse_record(
            raw_text,
            expected_id=memory_id,
        )

        if record is None:
            raise RuntimeError(
                "The stored Geniffy source is not a valid Memo memory."
            )

        return record

    async def update(
        self,
        memory_id: UUID,
        changes: MemoryUpdate,
    ) -> MemoryResponse:
        supplied = changes.model_dump(exclude_unset=True)
        supplied = {
            key: value
            for key, value in supplied.items()
            if value is not None
        }

        if not supplied:
            raise ValueError("Provide at least one field to update.")

        current = await self.get(memory_id)
        updated_data = current.model_dump()
        updated_data.update(supplied)
        updated_data["updated_at"] = utc_now()

        updated = MemoryResponse.model_validate(updated_data)

        if (
            updated.memory_type == MemoryType.VERIFIED_SOLUTION
            and updated.status.value == "verified"
            and not updated.evidence
        ):
            raise ValueError(
                "A verified solution must include evidence."
            )

        async with self.integration.create_client() as client:
            space = self._get_space(client)

            source = await space.memories.add(
                updated.model_dump_json(),
                title=updated.title,
                labels=labels_for(updated),
                external_id=str(updated.id),
            )

            if getattr(source, "external_id", None) != str(updated.id):
                raise RuntimeError(
                    "Geniffy did not confirm the updated external ID."
                )

        return updated

    async def briefing(self, cue: str, project: str | None = None) -> str:
        """Bring the relevant project memory back before an agent starts work."""
        async with self.integration.create_client() as client:
            space = self._get_space(client)
            text = await space.briefing(cue=cue, project=project)

        return str(text or "Nothing is known about this project yet.")

    async def context(self, question: str, limit: int = 12) -> str:
        """Return readable memories that bear on a question."""
        async with self.integration.create_client() as client:
            space = self._get_space(client)
            text = await space.context(question, limit=limit)

        return str(text or "Nothing is known about this question yet.")

    async def _iter_learned_memories(self, space):
        """Walk learned Geniffy memories so a source can be corrected by ID."""
        cursor = 0
        seen_cursors = set()
        pages = 0
        while pages < MAX_SOURCE_PAGES and cursor not in seen_cursors:
            seen_cursors.add(cursor)
            page = await space.memories.list(limit=SOURCE_PAGE_SIZE, cursor=cursor)
            pages += 1
            for memory in page.memories:
                yield memory
            next_cursor = page.next
            if next_cursor is None:
                break
            cursor = int(next_cursor)

    async def correct(self, memory_id: UUID, text: str) -> MemoryResponse:
        """Correct a learned memory when a recorded fix stops working."""
        current = await self.get(memory_id)

        updated = current.model_copy(
            update={
                "status": MemoryStatus.REJECTED,
                "updated_at": utc_now(),
            }
        )

        async with self.integration.create_client() as client:
            space = self._get_space(client)
            source = await space.sources.get(external_id=str(memory_id))
            source_id = str(getattr(source, "id", ""))

            corrected = 0
            async for learned in self._iter_learned_memories(space):
                learned_source = getattr(learned, "source", None)
                learned_source_id = getattr(learned_source, "id", None)

                if learned_source_id is not None and str(learned_source_id) == source_id:
                    await space.memories.correct(int(learned.id), text)
                    corrected += 1

            if corrected == 0:
                raise MemoryNotFoundError(
                    "No learned memory was available to correct."
                )

            await space.memories.add(
                updated.model_dump_json(),
                title=updated.title,
                labels=labels_for(updated),
                external_id=str(updated.id),
            )

        return updated

    async def _all_sources(self, space, filters):
        sources = []
        cursor = 0
        seen_cursors = set()

        pages = 0
        while pages < MAX_SOURCE_PAGES and len(sources) < MAX_TOTAL_SOURCES:
            page = await space.sources.list(
                limit=min(SOURCE_PAGE_SIZE, MAX_TOTAL_SOURCES - len(sources)),
                cursor=cursor,
                labels=filters or None,
            )
            pages += 1
            sources.extend(page.sources[:MAX_TOTAL_SOURCES - len(sources)])
            next_cursor = page.next
            if next_cursor is None:
                break
            if next_cursor in seen_cursors or next_cursor == cursor:
                raise RuntimeError("Geniffy returned a repeated pagination cursor.")
            seen_cursors.add(cursor)
            cursor = next_cursor

        return sources

    async def _search_sources(self, space, query, filters, limit):
        results = await space.search(
            query,
            limit=min(SEARCH_RESULT_LIMIT, max(1, limit)),
            labels=filters or None,
        )

        sources = []
        seen_source_ids = set()

        for item in results:
            source_ref = getattr(item, "source", None)
            source_id = getattr(source_ref, "id", None)

            if not source_id or source_id in seen_source_ids:
                continue

            seen_source_ids.add(source_id)

            try:
                source = await space.sources.get(source_id=source_id)
            except Exception:
                continue

            sources.append(source)

        return sources

    async def list(
        self,
        *,
        project: str | None = None,
        memory_type: str | None = None,
        status: str | None = None,
        query: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> MemoryListResponse:
        filters = {}

        if project:
            filters["project"] = slug(project)

        if memory_type:
            filters["memory_type"] = memory_type

        if status:
            filters["status"] = status

        async with self.integration.create_client() as client:
            space = self._get_space(client)

            if query:
                sources = await self._search_sources(
                    space,
                    query,
                    filters,
                    min(SEARCH_RESULT_LIMIT, limit + offset),
                )
            else:
                sources = await self._all_sources(space, filters)

            records = []
            seen_external_ids = set()

            for source in sources:
                external_id = getattr(source, "external_id", None)

                if not external_id or external_id in seen_external_ids:
                    continue

                seen_external_ids.add(external_id)

                record = await self._record_from_source(space, source)

                if record is not None:
                    records.append(record)

        if project:
            records = [
                r for r in records
                if slug(r.project) == slug(project)
            ]

        if memory_type:
            records = [
                r for r in records
                if r.memory_type.value == memory_type
            ]

        if status:
            records = [
                r for r in records
                if r.status.value == status
            ]

        if query:
            terms = query.lower().split()
            records = [
                r for r in records
                if any(
                    term in (r.title + " " + r.content).lower()
                    for term in terms
                )
            ]

        records.sort(
            key=lambda record: record.created_at,
            reverse=True,
        )

        total = len(records)
        page = records[offset:offset + limit]

        return MemoryListResponse(
            items=page,
            total=total,
            limit=limit,
            offset=offset,
        )
