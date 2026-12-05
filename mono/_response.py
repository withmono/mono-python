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

    def _field(self, key: str) -> Any:
        if isinstance(self.raw, dict):
            return self.raw.get(key)
        return None

    def _str_field(self, key: str) -> Optional[str]:
        value = self._field(key)
        return value if isinstance(value, str) else None

    @property
    def status(self) -> Optional[str]:
        return self._str_field("status")

    @property
    def message(self) -> Optional[str]:
        return self._str_field("message")

    @property
    def timestamp(self) -> Optional[str]:
        return self._str_field("timestamp")

    @property
    def data(self) -> Any:
        return self._field("data")

    @property
    def meta(self) -> Any:
        return self._field("meta")

    @property
    def text(self) -> str:
        return self.content.decode("utf-8", errors="replace")

    def __getitem__(self, key: Any) -> Any:
        if not isinstance(self.raw, (dict, list)):
            raise TypeError(
                f"response body (HTTP {self.status_code}) is not a JSON object or array "
                f"and cannot be indexed; use .content or .text"
            )
        return self.raw[key]

    def get(self, key: Any, default: Any = None) -> Any:
        if isinstance(self.raw, dict):
            return self.raw.get(key, default)
        return default
