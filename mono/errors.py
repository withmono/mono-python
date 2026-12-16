"""Exception hierarchy for the Mono SDK."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from ._response import MonoResponse

__all__ = [
    "APIConnectionError",
    "APIStatusError",
    "APITimeoutError",
    "AuthenticationError",
    "BadRequestError",
    "ConflictError",
    "InternalServerError",
    "MissingSecretKeyError",
    "MonoError",
    "NotFoundError",
    "PermissionDeniedError",
    "RateLimitError",
    "UnprocessableEntityError",
    "ValidationError",
    "WebhookVerificationError",
]


class MonoError(Exception):
    """Base class for every error raised by the SDK."""


class MissingSecretKeyError(MonoError):
    """No secret key was passed and none was found in the environment."""


class APIConnectionError(MonoError):
    """The request never produced an HTTP response (network failure).

    ``cause_type`` is the class name of the underlying ``httpx`` exception (for example
    ``"ConnectError"``). The exception itself is not chained, because its text and request
    can carry the secret key.
    """

    cause_type: Optional[str]

    def __init__(self, message: str, *, cause_type: Optional[str] = None) -> None:
        super().__init__(message)
        self.cause_type = cause_type

    def __reduce__(self) -> tuple[Any, ...]:
        # Pickle and copy rebuild an exception from its positional arguments only, which
        # would lose the keyword-only ones. Rebuild through a helper instead.
        return (_rebuild_connection_error, (type(self), str(self), self.cause_type))


class APITimeoutError(APIConnectionError):
    """The request timed out."""


class APIStatusError(MonoError):
    """The API answered with a non-2xx status code.

    ``message`` is Mono's error message when the body has one, else ``"HTTP <status>"``.
    ``body`` is the decoded JSON body, or the body text when it is not JSON. ``response``
    is the full response, including the raw bytes.
    """

    status_code: int
    message: str
    body: Any
    headers: Mapping[str, str]
    response: MonoResponse

    def __init__(self, message: str, *, response: MonoResponse, body: Any = None) -> None:
        super().__init__(message)
        self.message = message
        self.response = response
        self.status_code = response.status_code
        self.headers = response.headers
        self.body = body

    def __reduce__(self) -> tuple[Any, ...]:
        # See APIConnectionError.__reduce__.
        return (_rebuild_status_error, (type(self), self.message, self.response, self.body))

    def __repr__(self) -> str:
        return f"{type(self).__name__}(status_code={self.status_code!r}, message={self.message!r})"


class ValidationError(APIStatusError):
    """The request was rejected as invalid (400 or 422)."""


class BadRequestError(ValidationError):
    """HTTP 400."""


class AuthenticationError(APIStatusError):
    """HTTP 401."""


class PermissionDeniedError(APIStatusError):
    """HTTP 403."""


class NotFoundError(APIStatusError):
    """HTTP 404."""


class ConflictError(APIStatusError):
    """HTTP 409."""


class UnprocessableEntityError(ValidationError):
    """HTTP 422."""


class RateLimitError(APIStatusError):
    """HTTP 429."""


class InternalServerError(APIStatusError):
    """HTTP 5xx."""


class WebhookVerificationError(MonoError):
    """A webhook could not be verified or its payload could not be parsed."""


# Statuses with a dedicated error class. Any 5xx maps to InternalServerError, and every
# other status falls back to APIStatusError.
_STATUS_ERRORS: dict[int, type[APIStatusError]] = {
    400: BadRequestError,
    401: AuthenticationError,
    403: PermissionDeniedError,
    404: NotFoundError,
    409: ConflictError,
    422: UnprocessableEntityError,
    429: RateLimitError,
}


def error_class_for_status(status_code: int) -> type[APIStatusError]:
    """Return the error class that represents ``status_code``."""
    if status_code >= 500:
        return InternalServerError
    return _STATUS_ERRORS.get(status_code, APIStatusError)


# -- pickle and copy support (see ``__reduce__`` above) --------------------------


def _rebuild_connection_error(
    cls: type[APIConnectionError], message: str, cause_type: Optional[str]
) -> APIConnectionError:
    return cls(message, cause_type=cause_type)


def _rebuild_status_error(
    cls: type[APIStatusError], message: str, response: MonoResponse, body: Any
) -> APIStatusError:
    return cls(message, response=response, body=body)
