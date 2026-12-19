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

def test_readiness_is_unavailable_without_geniffy_configuration():
    settings = Settings(
        _env_file=None,
        app_name="Klyro Test",
        geniffy_api_key=None,
    )
    client = TestClient(create_app(settings))
    response = client.get("/ready")
    assert response.status_code == 503
    assert response.json()["status"] == "not_ready"
    assert response.json()["checks"]["geniffy_credentials_configured"] is False


def test_readiness_reports_configuration_without_claiming_live_connectivity():
    settings = Settings(
        _env_file=None,
        app_name="Klyro Test",
        geniffy_api_key="test-key",
    )
    client = TestClient(create_app(settings))
    response = client.get("/ready")
    assert response.status_code == 200
    assert response.json()["status"] == "ready"
    assert "live Geniffy connectivity is not probed" in response.json()["note"]


def test_production_rejects_weak_auth_secret(tmp_path):
    import pytest

    settings = Settings(
        _env_file=None,
        app_env="production",
        auth_secret="too-short",
        database_path=str(tmp_path / "auth.db"),
        geniffy_api_key="test-key",
        cors_origins="https://klyro.example",
    )
    with pytest.raises(RuntimeError, match="at least 32 bytes"):
        create_app(settings)


def test_production_rejects_wildcard_cors(tmp_path):
    import pytest

    settings = Settings(
        _env_file=None,
        app_env="production",
        auth_secret="a" * 48,
        database_path=str(tmp_path / "auth.db"),
        geniffy_api_key="test-key",
        cors_origins="*",
    )
    with pytest.raises(RuntimeError, match="explicit frontend origins"):
        create_app(settings)
