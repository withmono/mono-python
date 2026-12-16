"""Webhook verification helpers.

Mono sends the webhook secret configured in the dashboard verbatim in the
``mono-webhook-secret`` request header.
"""

from __future__ import annotations

import hmac
import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from typing import Any, Optional, Union

from .errors import WebhookVerificationError

WEBHOOK_SECRET_HEADER = "mono-webhook-secret"

Headers = Union[Mapping[Any, Any], Iterable[tuple[Any, Any]]]
"""Request headers: a mapping or an iterable of ``(name, value)`` pairs, ``str`` or ``bytes``."""


@dataclass(frozen=True)
class WebhookEvent:
    """A verified webhook payload.

    ``event`` is the event name (for example ``"mono.events.account_updated"``) or
    ``None`` when the payload has none, ``data`` is the event's ``data`` field and ``raw``
    is the whole decoded payload.
    """

    event: Optional[str]
    data: Any
    raw: Any


class Webhook:
    """Verify and parse incoming Mono webhooks."""

    def __init__(self, secret: str) -> None:
        if not isinstance(secret, str) or not secret:
            raise ValueError("webhook secret must be a non-empty string")
        self._secret = secret.encode("utf-8")

    def __repr__(self) -> str:
        return "Webhook()"

    def verify(self, headers: Headers) -> bool:
        """Return ``True`` when the ``mono-webhook-secret`` header matches the secret.

        ``headers`` is a mapping or an iterable of ``(name, value)`` pairs. Names and
        values may be ``str`` or ``bytes`` (raw ASGI style, decoded as latin-1).
        """
        received = _find_header(headers, WEBHOOK_SECRET_HEADER)
        if not isinstance(received, str):
            return False
        # Constant-time comparison, so response timing does not leak the secret.
        return hmac.compare_digest(received.encode("utf-8"), self._secret)

    def parse(
        self,
        payload: Union[str, bytes, Mapping[str, Any]],
        headers: Headers,
    ) -> WebhookEvent:
        """Verify the request and return its event.

        Raises :class:`~mono.errors.WebhookVerificationError` when the header is missing
        or wrong, or when the payload is not valid JSON.
        """
        if not self.verify(headers):
            raise WebhookVerificationError(f"missing or invalid {WEBHOOK_SECRET_HEADER} header")
        raw = _decode_payload(payload)
        if not isinstance(raw, Mapping):
            return WebhookEvent(event=None, data=None, raw=raw)
        event = raw.get("event")
        return WebhookEvent(
            event=event if isinstance(event, str) else None,
            data=raw.get("data"),
            raw=raw,
        )


def _find_header(headers: Headers, wanted_name: str) -> Any:
    """Return the value of the first header called ``wanted_name`` (lower case), else ``None``.

    Entries that are not ``(name, value)`` pairs are skipped.
    """
    pairs: Iterable[Any] = headers.items() if isinstance(headers, Mapping) else headers
    for pair in pairs:
        if not isinstance(pair, (tuple, list)) or len(pair) != 2:
            continue
        name = _decode_if_bytes(pair[0])
        if isinstance(name, str) and name.lower() == wanted_name:
            return _decode_if_bytes(pair[1])
    return None


def _decode_if_bytes(value: Any) -> Any:
    """Decode ``bytes`` the way HTTP servers expose raw headers (latin-1)."""
    if isinstance(value, (bytes, bytearray)):
        return bytes(value).decode("latin-1")
    return value


def _decode_payload(payload: Union[str, bytes, Mapping[str, Any]]) -> Any:
    """Parse a JSON payload. A payload the framework already decoded is returned as is."""
    if not isinstance(payload, (str, bytes, bytearray)):
        return payload
    try:
        return json.loads(payload)
    except ValueError as exc:
        raise WebhookVerificationError("webhook payload is not valid JSON") from exc
