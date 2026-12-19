from datetime import datetime, timezone
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.core.config import Settings
from app.models.memory import MemoryStatus, MemoryType
from app.schemas.memory import MemoryResponse


class FakeMemoryService:
    def __init__(self):
        self.records = {}

    async def create(self, payload):
        now = datetime.now(timezone.utc)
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
        self.records[str(record.id)] = record
        return record

    async def get(self, memory_id):
        from app.services.memory_service import MemoryNotFoundError

        record = self.records.get(str(memory_id))
        if record is None:
            raise MemoryNotFoundError()
        return record

    async def update(self, memory_id, changes):
        record = await self.get(memory_id)
        data = record.model_dump()
        for key, value in changes.model_dump(exclude_unset=True).items():
            if value is not None:
                data[key] = value

        data["updated_at"] = datetime.now(timezone.utc)
        updated = MemoryResponse.model_validate(data)
        self.records[str(memory_id)] = updated
        return updated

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
        from app.schemas.memory import MemoryListResponse

        records = list(self.records.values())

        if project:
            records = [r for r in records if r.project == project]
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
            records = [
                r for r in records
                if query.lower() in (
                    r.title + " " + r.content
                ).lower()
            ]

        total = len(records)

        return MemoryListResponse(
            items=records[offset:offset + limit],
            total=total,
            limit=limit,
            offset=offset,
        )


@pytest.fixture
def client(tmp_path):
    settings = Settings(
        app_name="Memo Test API",
        geniffy_api_key=None,
        database_path=str(tmp_path / "test.db"),
    )
    app = create_app(settings)
    app.state.memory_service = FakeMemoryService()

    with TestClient(app) as test_client:
        auth = test_client.post("/api/v1/auth/register", json={
            "name": "Test User", "email": "test@example.com", "password": "StrongPassword123"
        })
        token = auth.json()["access_token"]
        project = test_client.post("/api/v1/auth/projects", json={"name": "Test Project"},
                                   headers={"Authorization": f"Bearer {token}"})
        test_client.headers.update({"Authorization": f"Bearer {token}"})
        test_client.project_id = project.json()["id"]
        test_client.project_slug = project.json()["slug"]
        yield test_client


def test_create_memory(client):
    response = client.post(
        "/api/v1/memories",
        json={
            "project": client.project_id,
            "memory_type": "failed_attempt",
            "title": "Incorrect router prefix",
            "content": "The endpoint returned 404 because the router prefix was wrong.",
            "agent_id": "agent-a",
        },
    )

    assert response.status_code == 201

    body = response.json()
    assert body["memory_type"] == "failed_attempt"
    assert body["title"] == "Incorrect router prefix"
    assert body["status"] == "pending"
    assert body["id"]


def test_get_memory(client):
    created = client.post(
        "/api/v1/memories",
        json={
            "project": client.project_id,
            "memory_type": "architecture_decision",
            "title": "Use Geniffy as source of truth",
            "content": "Shared engineering memories are stored in Geniffy.",
        },
    )

    memory_id = created.json()["id"]

    response = client.get(f"/api/v1/memories/{memory_id}")

    assert response.status_code == 200
    assert response.json()["id"] == memory_id


def test_missing_memory_returns_404(client):
    response = client.get(
        f"/api/v1/memories/{uuid4()}"
    )

    assert response.status_code == 404


def test_list_memories(client):
    client.post(
        "/api/v1/memories",
        json={
            "project": client.project_id,
            "memory_type": "failed_attempt",
            "title": "Failed approach",
            "content": "The first approach did not work.",
        },
    )

    response = client.get(f"/api/v1/memories?project={client.project_slug}")

    assert response.status_code == 200, response.json()
    assert response.json()["total"] == 1
    assert len(response.json()["items"]) == 1


def test_filter_memories_by_type(client):
    client.post(
        "/api/v1/memories",
        json={
            "project": client.project_id,
            "memory_type": "failed_attempt",
            "title": "Failed approach",
            "content": "This attempt failed.",
        },
    )

    client.post(
        "/api/v1/memories",
        json={
            "project": client.project_id,
            "memory_type": "project_constraint",
            "title": "Python version",
            "content": "The backend uses Python 3.14.",
        },
    )

    response = client.get(
        f"/api/v1/memories?project={client.project_slug}&memory_type=failed_attempt"
    )

    assert response.status_code == 200, response.json()
    assert response.json()["total"] == 1


def test_update_memory_status(client):
    created = client.post(
        "/api/v1/memories",
        json={
            "project": client.project_id,
            "memory_type": "failed_attempt",
            "title": "Wrong prefix",
            "content": "The router prefix caused a 404.",
        },
    )

    memory_id = created.json()["id"]

    response = client.patch(
        f"/api/v1/memories/{memory_id}",
        json={"status": "rejected"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "rejected"


def test_verified_solution_requires_evidence(client):
    response = client.post(
        "/api/v1/memories",
        json={
            "project": client.project_id,
            "memory_type": "verified_solution",
            "title": "Correct router registration",
            "content": "Register the router with the correct prefix.",
            "status": "verified",
            "evidence": [],
        },
    )

    assert response.status_code == 422


def test_invalid_memory_type_is_rejected(client):
    response = client.post(
        "/api/v1/memories",
        json={
            "project": client.project_id,
            "memory_type": "random_note",
            "title": "Invalid type",
            "content": "This type does not exist.",
        },
    )

    assert response.status_code == 422


@pytest.mark.parametrize(
    "memory_type",
    [
        "failed_attempt",
        "verified_solution",
        "architecture_decision",
        "project_constraint",
        "regression",
        "session_handoff",
    ],
)
def test_all_memory_types_are_supported(client, memory_type):
    response = client.post(
        "/api/v1/memories",
        json={
            "project": client.project_id,
            "memory_type": memory_type,
            "title": f"Test {memory_type}",
            "content": "This is a valid test memory record.",
        },
    )

    assert response.status_code == 201
    assert response.json()["memory_type"] == memory_type


def test_empty_patch_is_rejected(client):
    created = client.post(
        "/api/v1/memories",
        json={
            "project": client.project_id,
            "memory_type": "failed_attempt",
            "title": "Test memory",
            "content": "A valid test memory record.",
        },
    )

    response = client.patch(
        f"/api/v1/memories/{created.json()['id']}",
        json={},
    )

    assert response.status_code == 422

