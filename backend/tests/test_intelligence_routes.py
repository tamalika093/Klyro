from fastapi.testclient import TestClient
from uuid import uuid4

from app.core.config import Settings
from app.main import create_app
from app.schemas.intelligence import (
    IntelligenceResponse,
)


class FakeIntelligenceService:
    async def analyze(self, payload):
        return IntelligenceResponse(
            project=payload.project,
            query_summary=payload.problem,
            memories_analyzed=1,
            relevant_memories=1,
            confidence=0.75,
            warnings=[],
        )


def make_client():
    app = create_app(
        Settings(
            app_name="Memo Test API",
            geniffy_api_key=None,
            database_path=f"/tmp/klyro-test-{uuid4()}.db",
        )
    )

    app.state.intelligence_service = FakeIntelligenceService()
    client = TestClient(app)
    auth = client.post("/api/v1/auth/register", json={
        "name": "Test User", "email": "test@example.com", "password": "StrongPassword123"
    })
    token = auth.json()["access_token"]
    project = client.post("/api/v1/auth/projects", json={"name": "Test Project"},
                          headers={"Authorization": f"Bearer {token}"})
    client.headers.update({"Authorization": f"Bearer {token}"})
    client.project_id = project.json()["id"]
    client.project_slug = project.json()["slug"]
    return client


def test_intelligence_health_endpoint():
    client = make_client()

    response = client.get("/api/v1/intelligence/health")

    assert response.status_code == 200
    assert response.json()["engine"] == "deterministic"
    assert response.json()["memory_source"] == "Geniffy"


def test_analyze_endpoint():
    client = make_client()

    response = client.post(
        "/api/v1/intelligence/analyze",
        json={
            "problem": "FastAPI endpoint returns 404 due to router prefix",
            "error_message": "HTTP 404 Not Found",
            "task": "Fix the API router registration",
            "project": client.project_id,
            "technologies": ["Python", "FastAPI"],
            "environment": {
                "python": "3.14",
                "framework": "FastAPI",
            },
            "agent_id": "agent-b",
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["project"] == client.project_slug
    assert body["memories_analyzed"] == 1
    assert body["relevant_memories"] == 1
    assert body["confidence"] == 0.75


def test_analyze_rejects_short_problem():
    client = make_client()

    response = client.post(
        "/api/v1/intelligence/analyze",
        json={
            "problem": "bug",
        },
    )

    assert response.status_code == 422