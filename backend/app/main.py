from fastapi import FastAPI

from app.auth.ratelimit import LoginRateLimiter
from app.auth.router import router as auth_router
from app.catalog.router_admin import router as catalog_admin_router
from app.catalog.router_public import router as catalog_public_router
from app.errors import register_error_handlers
from app.hours.router_admin import router as hours_admin_router
from app.hours.router_public import router as hours_public_router


def create_app() -> FastAPI:
    app = FastAPI(
        title="Au Pain de Dunkerque",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        redoc_url=None,
    )

    app.state.login_limiter = LoginRateLimiter()
    register_error_handlers(app)
    app.include_router(auth_router)
    app.include_router(hours_public_router)
    app.include_router(hours_admin_router)
    app.include_router(catalog_public_router)
    app.include_router(catalog_admin_router)

    @app.get("/api/health", tags=["health"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
