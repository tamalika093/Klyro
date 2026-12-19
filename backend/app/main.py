from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import Settings, get_settings
from app.integrations.geniffy.client import GeniffyIntegration
from app.routes.health import router as health_router
from app.routes.auth import router as auth_router
from app.routes.intelligence import router as intelligence_router
from app.routes.memory import router as memory_router
from app.routes.memories import router as memories_router
from app.services.intelligence_service import IntelligenceService
from app.services.memory_service import MemoryService
from app.services.auth_service import AuthService


def create_app(settings: Settings | None = None) -> FastAPI:
    active_settings = settings or get_settings()

    app = FastAPI(
        title=active_settings.app_name,
        description=(
            "Klyro - Failure-aware shared engineering memory "
            "for AI coding agents."
        ),
        version="0.3.0",
        debug=active_settings.debug,
    )

    app.state.settings = active_settings
    if active_settings.app_env.lower() == "production":
        secret = active_settings.auth_secret.get_secret_value()
        if len(secret.encode("utf-8")) < 32 or secret == "CHANGE-ME-IN-PRODUCTION":
            raise RuntimeError("AUTH_SECRET must contain at least 32 bytes of cryptographically random data in production.")
        origins = active_settings.cors_origins_list
        if not origins or "*" in origins:
            raise RuntimeError("CORS_ORIGINS must contain explicit frontend origins in production.")
        if any(not origin.startswith("https://") for origin in origins):
            raise RuntimeError("Production CORS_ORIGINS must use HTTPS origins.")
    app.state.auth_service = AuthService(
        active_settings.database_path,
        active_settings.auth_secret.get_secret_value(),
    )

    integration = GeniffyIntegration(active_settings)
    memory_service = MemoryService(integration)

    app.state.memory_service = memory_service
    app.state.intelligence_service = IntelligenceService(memory_service)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=active_settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.get("/", tags=["System"])
    def root():
        return {
            "message": "Welcome to Klyro API",
            "status": "running",
            "version": "0.3.0",
        }

    app.include_router(health_router)
    app.include_router(auth_router)
    app.include_router(memories_router)
    app.include_router(memory_router)
    app.include_router(intelligence_router)

    return app


app = create_app()