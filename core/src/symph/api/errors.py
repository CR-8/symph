from __future__ import annotations

from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


class SymphError(Exception):
    status_code: int = 500
    code: str = "internal_error"
    message: str = "An internal error occurred"

    def __init__(
        self,
        message: str | None = None,
        details: dict[str, Any] | None = None,
    ) -> None:
        if message:
            self.message = message
        self.details = details or {}
        super().__init__(self.message)

    def to_dict(self) -> dict[str, Any]:
        return {
            "error": {
                "code": self.code,
                "message": self.message,
                "details": self.details,
            }
        }


class NotFoundError(SymphError):
    status_code = 404
    code = "not_found"
    message = "Resource not found"


class ValidationError(SymphError):
    status_code = 422
    code = "validation_error"
    message = "Validation failed"


class AuthenticationError(SymphError):
    status_code = 401
    code = "authentication_error"
    message = "Authentication required"


class AuthorizationError(SymphError):
    status_code = 403
    code = "authorization_error"
    message = "Insufficient permissions"


class ConflictError(SymphError):
    status_code = 409
    code = "conflict"
    message = "Resource conflict"


class ServiceUnavailableError(SymphError):
    status_code = 503
    code = "service_unavailable"
    message = "Service temporarily unavailable"


class ConfigurationError(SymphError):
    status_code = 500
    code = "configuration_error"
    message = "Invalid configuration"


async def symph_error_handler(request: Request, exc: SymphError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code,
        content=exc.to_dict(),
    )


async def validation_error_handler(
    request: Request,
    exc: RequestValidationError,
) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={
            "error": {
                "code": "validation_error",
                "message": "Request validation failed",
                "details": exc.errors(),
            }
        },
    )


async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "internal_error",
                "message": "An unexpected error occurred",
                "details": {},
            }
        },
    )
