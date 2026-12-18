from fastapi import FastAPI


def create_app() -> FastAPI:
    app = FastAPI(
        title="Au Pain de Dunkerque",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        redoc_url=None,
    )

    @app.get("/api/health", tags=["health"])
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return app
