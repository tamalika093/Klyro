import json
import re
from datetime import datetime, timezone
from uuid import UUID, uuid4

from app.integrations.geniffy.client import (
    GeniffyIntegration,
    GeniffyNotConfiguredError,
)
from app.schemas.memory import (
    MemoryCreate,
    MemoryListResponse,
    MemoryResponse,
    MemoryUpdate,
)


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

    async def create(self, payload: MemoryCreate) -> MemoryResponse:
        memory_id = uuid4()
        now = utc_now()

        record = MemoryResponse(
            id=memory_id,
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

        serialized = record.model_dump_json()

        async with self.integration.create_client() as client:
            space = self._get_space(client)

            await space.memories.add(
                serialized,
                title=record.title,
                labels=labels_for(record),
                external_id=str(record.id),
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
                # Do not expose Geniffy's internal errors to API callers.
                if "not found" in str(exc).lower():
                    raise MemoryNotFoundError from exc
                raise

            source_id = source.id
            raw_text = await space.sources.text(source_id)

        try:
            data = json.loads(raw_text)
            return MemoryResponse.model_validate(data)
        except (json.JSONDecodeError, ValueError, TypeError) as exc:
            raise RuntimeError(
                "The stored Geniffy memory has an invalid Memo record format."
            ) from exc

    async def update(
        self,
        memory_id: UUID,
        changes: MemoryUpdate,
    ) -> MemoryResponse:
        current = await self.get(memory_id)

        updated_data = current.model_dump()
        supplied_changes = changes.model_dump(exclude_unset=True)

        for key, value in supplied_changes.items():
            if value is not None:
                updated_data[key] = value

        updated_data["updated_at"] = utc_now()

        updated = MemoryResponse.model_validate(updated_data)

        # A verified solution must have evidence.
        if (
            updated.memory_type.value == "verified_solution"
            and updated.status.value == "verified"
            and not updated.evidence
        ):
            raise ValueError(
                "A verified solution must include evidence."
            )

        serialized = updated.model_dump_json()

        async with self.integration.create_client() as client:
            space = self._get_space(client)

            await space.memories.add(
                serialized,
                title=updated.title,
                labels=labels_for(updated),
                external_id=str(updated.id),
            )

        return updated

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

            # Search is useful when a query is supplied. Otherwise list
            # the sources carrying the requested labels.
            if query:
                results = await space.search(
                query,
                limit=min(limit + offset, 100),
                labels=filters or None,
                )

                candidates = []

                for item in results:
                    source_ref = getattr(item, "source", None)

                    if source_ref is None:
                        continue

                    source_id = getattr(source_ref, "id", None)

                    if not source_id:
                        continue

                    try:
                        source = await space.sources.get(
                            source_id=source_id
                        )
                    except Exception:
                        continue

                    external_id = getattr(source, "external_id", None)

                    if external_id:
                        candidates.append(external_id)            
            else:
                result = await space.sources.list(
                    limit=min(limit + offset, 100),
                    labels=filters or None,
                )

                if isinstance(result, list):
                    sources = result
                elif isinstance(result, dict):
                    sources = result.get("sources", [])
                else:
                    sources = getattr(result, "sources", [])

                candidates = [
                    getattr(source, "external_id", None)
                    for source in sources
                ]

        # Deduplicate IDs while preserving order.
        ids = list(dict.fromkeys(
            item for item in candidates if item
        ))

        records = []
        for item in ids:
            try:
                records.append(await self.get(UUID(item)))
            except (ValueError, MemoryNotFoundError):
                continue

        # Search results may contain semantically related records.
        # Apply exact project/type/status checks as a second filter.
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
