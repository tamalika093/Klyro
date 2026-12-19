from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app


def test_root_endpoint():
    settings = Settings(
        _env_file=None,
        app_name="Memo Test",
        geniffy_api_key=None,
    )

    client = TestClient(create_app(settings))

    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "running"


def test_health_endpoint():
    settings = Settings(
        _env_file=None,
        app_name="Memo Test",
        geniffy_api_key=None,
    )

    client = TestClient(create_app(settings))

    response = client.get("/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "ok"
    assert data["service"] == "Memo Test"
    assert data["integrations"]["geniffy"]["configured"] is False