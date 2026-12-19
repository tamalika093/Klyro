
from functools import lru_cache

from dotenv import load_dotenv
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

load_dotenv()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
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
