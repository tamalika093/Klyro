from geniffy import AsyncGeniffy

from app.core.config import Settings, get_settings


class GeniffyNotConfiguredError(RuntimeError):
    """Raised when Geniffy credentials are unavailable."""


class GeniffyIntegration:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()

    @property
    def is_configured(self) -> bool:
        return self.settings.geniffy_configured

    @property
    def space_name(self) -> str:
        return self.settings.geniffy_space

    def create_client(self) -> AsyncGeniffy:
        if not self.is_configured:
            raise GeniffyNotConfiguredError(
                "Geniffy is not configured. Set GENIFFY_API_KEY."
            )

        return AsyncGeniffy()

    def get_space(self, client: AsyncGeniffy):
        if not self.space_name.strip():
            raise ValueError("GENIFFY_SPACE cannot be empty.")

        return client.space(self.space_name)
from geniffy import AsyncGeniffy

from app.core.config import Settings, get_settings


class GeniffyNotConfiguredError(RuntimeError):
    """Raised when Geniffy credentials are unavailable."""


class GeniffyIntegration:
    def __init__(self, settings: Settings | None = None):
        self.settings = settings or get_settings()

    @property
    def is_configured(self) -> bool:
        return self.settings.geniffy_configured

    def create_client(self) -> AsyncGeniffy:
        """
        Create a Geniffy async client.

        The SDK reads GENIFFY_API_KEY from the environment.
        The client is not created until an operation actually needs it.
        """
        if not self.is_configured:
            raise GeniffyNotConfiguredError(
                "Geniffy is not configured. Set GENIFFY_API_KEY."
            )

        return AsyncGeniffy()