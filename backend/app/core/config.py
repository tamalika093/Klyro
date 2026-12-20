
from functools import lru_cache
from pathlib import Path

from dotenv import load_dotenv
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve the env file from this module so local starts work from the repo root,
# the backend folder, or an editor. Geniffy credentials stay server-side.
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(ENV_FILE)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        case_sensitive=False,
        env_ignore_empty=True,
        extra="ignore",
    )

    app_name: str = "Klyro API"
    app_env: str = "development"
    debug: bool = False
    database_path: str = "data/klyro.db"
    auth_secret: SecretStr = SecretStr("CHANGE-ME-IN-PRODUCTION")

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    geniffy_api_key: SecretStr | None = None
    geniffy_space: str = "memo_shared_project"
    geniffy_timeout_seconds: float = 10.0

    @property
    def geniffy_configured(self) -> bool:
        return (
            self.geniffy_api_key is not None
            and bool(self.geniffy_api_key.get_secret_value().strip())
        )

    @property
    def cors_origins_list(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    return Settings()
