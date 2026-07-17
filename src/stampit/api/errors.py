"""Map domain AppErrors to HTTP responses."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from stampit.services.errors import AppError


async def _app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.message, "code": exc.code},
    )


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, _app_error_handler)
