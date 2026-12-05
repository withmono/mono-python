"""Small helpers shared by the resource modules."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional
from urllib.parse import quote

_PLACEHOLDER = "{}"


def clean(mapping: Mapping[str, Any]) -> dict[str, Any]:
    """Return a copy of ``mapping`` without the keys whose value is ``None``.

    Only the top level is filtered: nested mappings and lists pass through verbatim, so a
    caller-supplied object such as ``{"meta": {"note": None}}`` is sent as given.
    """
    return {key: value for key, value in mapping.items() if value is not None}


def path(template: str, *segments: object) -> str:
    """Fill the ``{}`` placeholders of ``template`` with URL-quoted path segments.

    Raises ``ValueError`` when a segment is ``None``, empty, ``.`` or ``..`` (dot segments
    would be normalised away and change the endpoint), or when the number of segments does
    not match the number of placeholders. Raises ``TypeError`` for ``bytes`` segments.
    """
    parts = template.split(_PLACEHOLDER)
    if len(parts) - 1 != len(segments):
        raise ValueError(
            f"path template {template!r} expects {len(parts) - 1} segment(s), got {len(segments)}"
        )
    result = [parts[0]]
    for segment, tail in zip(segments, parts[1:]):
        if isinstance(segment, (bytes, bytearray)):
            raise TypeError(f"path segment for {template!r} must be a str, not bytes")
        text = "" if segment is None else str(segment)
        if not text:
            raise ValueError(f"path segment for {template!r} must not be None or empty")
        if text in (".", ".."):
            raise ValueError(f"path segment for {template!r} must not be '.' or '..'")
        result.append(quote(text, safe=""))
        result.append(tail)
    return "".join(result)


def bool_header(value: Optional[bool]) -> Optional[str]:
    """Serialise an optional boolean header value as ``"true"``/``"false"``/``None``."""
    if value is None:
        return None
    return "true" if value else "false"
