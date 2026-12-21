"""Error handlers: every error body is {"detail": "<message français>"}."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

GENERIC_INVALID = "Données invalides"


def validation_message(exc: RequestValidationError) -> str:
    """First French message raised by a validator, else a generic one."""
    for err in exc.errors():
        if err.get("type") == "value_error":
            inner = (err.get("ctx") or {}).get("error")
            if inner is not None and str(inner):
                return str(inner)
    return GENERIC_INVALID


async def _handle_validation(_: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(status_code=422, content={"detail": validation_message(exc)})


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(RequestValidationError, _handle_validation)  # type: ignore[arg-type]
