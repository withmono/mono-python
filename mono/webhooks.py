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


def _text(value: Any) -> Any:
    """Decode ``bytes`` the way HTTP servers expose raw headers (latin-1)."""
    if isinstance(value, (bytes, bytearray)):
        return bytes(value).decode("latin-1")
    return value


@dataclass(frozen=True)
class WebhookEvent:
    """A verified webhook payload."""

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
        pairs: Iterable[Any] = headers.items() if isinstance(headers, Mapping) else headers
        received: Any = None
        for pair in pairs:
            if not isinstance(pair, (tuple, list)) or len(pair) != 2:
                continue
            name = _text(pair[0])
            if isinstance(name, str) and name.lower() == WEBHOOK_SECRET_HEADER:
                received = _text(pair[1])
                break
        if not isinstance(received, str):
            return False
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
        raw: Any
        if isinstance(payload, (str, bytes, bytearray)):
            try:
                raw = json.loads(payload)
            except ValueError as exc:
                raise WebhookVerificationError("webhook payload is not valid JSON") from exc
        else:
            raw = payload
        event: Any = None
        data: Any = None
        if isinstance(raw, Mapping):
            event = raw.get("event")
            data = raw.get("data")
        return WebhookEvent(event=event if isinstance(event, str) else None, data=data, raw=raw)
