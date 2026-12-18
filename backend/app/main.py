from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import Settings, get_settings
from app.integrations.geniffy.client import GeniffyIntegration
from app.routes.health import router as health_router
from app.routes.memories import router as memories_router
from app.services.memory_service import MemoryService


def create_app(settings: Settings | None = None) -> FastAPI:
    active_settings = settings or get_settings()

    app = FastAPI(
        title=active_settings.app_name,
        description=(
            "Memo - Failure-aware shared engineering memory "
            "for AI coding agents."
        ),
        version="0.2.0",
        debug=active_settings.debug,
    )

    app.state.settings = active_settings

    integration = GeniffyIntegration(active_settings)
    app.state.memory_service = MemoryService(integration)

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
            "message": "Welcome to Memo API",
            "status": "running",
            "version": "0.2.0",
        }

    app.include_router(health_router)
    app.include_router(memories_router)

    return app


app = create_app()
