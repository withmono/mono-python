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
    literal_parts = template.split(_PLACEHOLDER)
    placeholder_count = len(literal_parts) - 1
    if placeholder_count != len(segments):
        raise ValueError(
            f"path template {template!r} expects {placeholder_count} segment(s), "
            f"got {len(segments)}"
        )
    pieces = [literal_parts[0]]
    for segment, literal_after in zip(segments, literal_parts[1:]):
        pieces.append(_quote_segment(template, segment))
        pieces.append(literal_after)
    return "".join(pieces)


def bool_header(value: Optional[bool]) -> Optional[str]:
    """Serialise an optional boolean header value as ``"true"``/``"false"``/``None``."""
    if value is None:
        return None
    return "true" if value else "false"


def is_given(
    name: str, value: Any, options: Optional[Mapping[str, Any]], *, section: str = "body"
) -> bool:
    """Whether the caller supplied a field, as an argument or in ``options[section]``.

    ``section`` is where the field is sent: ``"body"`` or ``"query"``. Only a ``None``
    argument counts as not given, so ``0``, ``False`` and ``""`` do count. A ``None`` in
    ``options["body"]`` is sent as JSON ``null`` and counts as given. A ``None`` in
    ``options["query"]`` removes the parameter, so it does not count.
    """
    extra = (options or {}).get(section) or {}
    if section == "query" and name in extra:
        return extra[name] is not None
    return value is not None or name in extra


def require_fields(
    operation: str,
    required: Mapping[str, Mapping[str, Any]],
    options: Optional[Mapping[str, Any]],
    *,
    section: str = "body",
) -> None:
    """Raise one ``ValueError`` naming every required field the caller left out.

    ``required`` maps each condition that applies to this call to the fields it makes
    required, with their values::

        require_fields("create_x", {'type is "individual"': {"bvn": bvn}}, options)

    See :func:`is_given` for ``section`` and for what counts as left out.
    """
    problems = []
    for condition, fields in required.items():
        missing = [
            name
            for name, value in fields.items()
            if not is_given(name, value, options, section=section)
        ]
        if missing:
            problems.append(f"{', '.join(missing)} (required when {condition})")
    if problems:
        raise ValueError(f"{operation} is missing {'; '.join(problems)}")


def _quote_segment(template: str, segment: object) -> str:
    """Validate one path segment and return it URL-quoted (``/`` included)."""
    if isinstance(segment, (bytes, bytearray)):
        raise TypeError(f"path segment for {template!r} must be a str, not bytes")
    text = "" if segment is None else str(segment)
    if not text:
        raise ValueError(f"path segment for {template!r} must not be None or empty")
    if text in (".", ".."):
        raise ValueError(f"path segment for {template!r} must not be '.' or '..'")
    return quote(text, safe="")
