"""Centralized error handling for consistent API error responses.

All API errors use the shape: {"error": {"code": "...", "message": "...", "details": {...}}}
Stack traces are never leaked to clients.
"""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.core.logging import get_logger

logger = get_logger("errors")


class AppError(Exception):
    """Base application error with structured JSON response support.

    Why a custom hierarchy: FastAPI's HTTPException uses {"detail": ...} which
    doesn't match our {error: {code, message, details}} contract. By catching
    AppError in a global handler we guarantee consistent error shapes everywhere.
    """

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        details: dict | None = None,
    ) -> None:
        self.status_code = status_code
        self.code = code
        self.message = message
        self.details = details or {}
        super().__init__(message)


class NotFoundError(AppError):
    """Resource not found (404)."""

    def __init__(self, resource: str, resource_id: str) -> None:
        super().__init__(
            status_code=404,
            code=f"{resource.upper()}_NOT_FOUND",
            message=f"{resource} '{resource_id}' not found.",
        )


class ValidationError(AppError):
    """Data or schema validation error (422)."""

    def __init__(self, code: str, message: str, details: dict | None = None) -> None:
        super().__init__(status_code=422, code=code, message=message, details=details)


class FileTooLargeError(AppError):
    """Uploaded file exceeds size limit (413)."""

    def __init__(self, max_mb: int) -> None:
        super().__init__(
            status_code=413,
            code="FILE_TOO_LARGE",
            message=f"File exceeds the maximum upload size of {max_mb} MB.",
        )


class UnsupportedMediaError(AppError):
    """Uploaded file is not an accepted type (415)."""

    def __init__(self, filename: str) -> None:
        super().__init__(
            status_code=415,
            code="UNSUPPORTED_MEDIA_TYPE",
            message=f"File '{filename}' is not a supported CSV file.",
        )


def register_error_handlers(app: FastAPI) -> None:
    """Register global exception handlers on the FastAPI application."""

    @app.exception_handler(AppError)
    async def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
        logger.warning("App error: %s – %s", exc.code, exc.message)
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": exc.code,
                    "message": exc.message,
                    "details": exc.details,
                }
            },
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server error")
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "INTERNAL_ERROR",
                    "message": "An unexpected error occurred.",
                    "details": {},
                }
            },
        )
