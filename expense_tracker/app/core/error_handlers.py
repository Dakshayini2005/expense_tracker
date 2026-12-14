"""Centralized exception handling with one consistent error format.

Every error response looks like::

    {"error": {"code": "...", "message": "...", "details": ...}}
"""

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.exceptions import AppError

logger = logging.getLogger(__name__)


def error_response(
    status_code: int,
    code: str,
    message: str,
    details: Any = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    """Build the standard error JSON response."""
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message, "details": details}},
        headers=headers,
    )


async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
    """Convert expected application errors into responses."""
    logger.info("Request failed: %s (%s)", exc.code, exc.message)
    headers = {"WWW-Authenticate": "Bearer"} if exc.status_code == 401 else None
    return error_response(exc.status_code, exc.code, exc.message, exc.details, headers)


async def handle_validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
    """Convert request validation failures into a readable 422 response."""
    details = [
        {
            "field": ".".join(str(part) for part in error["loc"][1:]) or str(error["loc"][0]),
            "message": str(error["msg"]),
        }
        for error in exc.errors()
    ]
    return error_response(422, "VALIDATION_ERROR", "Request validation failed", details)


async def handle_http_exception(_request: Request, exc: StarletteHTTPException) -> JSONResponse:
    """Convert framework HTTP errors (404 route, 405, ...) into the standard format."""
    return error_response(
        exc.status_code,
        "HTTP_ERROR",
        str(exc.detail),
        headers=dict(exc.headers) if exc.headers else None,
    )


async def handle_unexpected_error(_request: Request, exc: Exception) -> JSONResponse:
    """Last-resort handler: log the details, hide them from the client."""
    logger.exception("Unhandled error: %s", exc.__class__.__name__)
    return error_response(500, "INTERNAL_SERVER_ERROR", "An unexpected error occurred")


def register_exception_handlers(app: FastAPI) -> None:
    """Attach all handlers to the application."""
    app.add_exception_handler(AppError, handle_app_error)  # type: ignore[arg-type]
    app.add_exception_handler(RequestValidationError, handle_validation_error)  # type: ignore[arg-type]
    app.add_exception_handler(StarletteHTTPException, handle_http_exception)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, handle_unexpected_error)
