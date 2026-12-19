import pytest
from pydantic import SecretStr

from app.core.config import Settings
from app.integrations.geniffy.client import (
    GeniffyIntegration,
    GeniffyNotConfiguredError,
)


def test_geniffy_reports_not_configured():
    settings = Settings(
        _env_file=None,
        geniffy_api_key=None,
    )

    integration = GeniffyIntegration(settings)

    assert integration.is_configured is False


def test_geniffy_refuses_client_without_key():
    settings = Settings(
        _env_file=None,
        geniffy_api_key=None,
    )

    integration = GeniffyIntegration(settings)

    with pytest.raises(GeniffyNotConfiguredError):
        integration.create_client()


def test_geniffy_detects_configured_key():
    settings = Settings(
        _env_file=None,
        geniffy_api_key=SecretStr("test-key-only"),
    )

    integration = GeniffyIntegration(settings)

    assert integration.is_configured is True