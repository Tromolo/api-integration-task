from __future__ import annotations

from typing import Any


class APIError(Exception):
    status_code: int = 500
    
    def __init__(self, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.details = details or {}


class BadRequestError(APIError):
    status_code: int = 400


class AuthenticationError(APIError):
    status_code: int = 401


class DownstreamError(APIError):
    status_code: int = 502


class ServiceUnavailableError(APIError):
    status_code: int = 503
