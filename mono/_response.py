"""The response wrapper returned by every SDK method."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass(frozen=True)
class MonoResponse:
    """A successful (2xx) Mono API response.

    ``raw`` is the decoded JSON body (``None`` when the body is empty or not JSON) and
    ``content`` always holds the untouched body bytes. The convenience properties read the
    standard Mono envelope defensively: they return ``None`` rather than raising when the
    body is not an object or a field is absent.
    """

    status_code: int
    headers: Mapping[str, str]
    raw: Any
    content: bytes = field(repr=False)

    @property
    def status(self) -> Optional[str]:
        """The envelope's ``status`` field, such as ``"successful"``. Not the HTTP status."""
        return self._str_field("status")

    @property
    def message(self) -> Optional[str]:
        """The envelope's ``message`` field."""
        return self._str_field("message")

    @property
    def timestamp(self) -> Optional[str]:
        """The envelope's ``timestamp`` field, as sent."""
        return self._str_field("timestamp")

    @property
    def data(self) -> Any:
        """The envelope's ``data`` field: the payload of most endpoints."""
        return self._field("data")

    @property
    def meta(self) -> Any:
        """The envelope's ``meta`` field, where list endpoints put paging details."""
        return self._field("meta")

    @property
    def text(self) -> str:
        """The body decoded as UTF-8. Undecodable bytes become the replacement character."""
        return self.content.decode("utf-8", errors="replace")

    def __getitem__(self, key: Any) -> Any:
        """Index into the JSON body: ``response["data"]`` is ``response.raw["data"]``."""
        if not isinstance(self.raw, (dict, list)):
            raise TypeError(
                f"response body (HTTP {self.status_code}) is not a JSON object or array "
                f"and cannot be indexed; use .content or .text"
            )
        return self.raw[key]

    def get(self, key: Any, default: Any = None) -> Any:
        """Like ``dict.get`` on the JSON body. Returns ``default`` when it is not an object."""
        if isinstance(self.raw, dict):
            return self.raw.get(key, default)
        return default

    def _field(self, key: str) -> Any:
        if isinstance(self.raw, dict):
            return self.raw.get(key)
        return None

    def _str_field(self, key: str) -> Optional[str]:
        value = self._field(key)
        return value if isinstance(value, str) else None
