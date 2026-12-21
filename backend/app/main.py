from fastapi import FastAPI

from app.auth.ratelimit import LoginRateLimiter
from app.auth.router import router as auth_router


def create_app() -> FastAPI:
    app = FastAPI(
        title="Au Pain de Dunkerque",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        redoc_url=None,
    )

    app.state.login_limiter = LoginRateLimiter()
    app.include_router(auth_router)

    @app.get("/api/health", tags=["health"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
