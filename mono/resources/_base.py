"""Base class for resource groups."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Generic, Optional

from .._transport import R, RequestOptions, Transport


class Resource(Generic[R]):
    """A group of related API operations.

    Methods are plain ``def`` returning ``R``: a ``MonoResponse`` with :class:`mono.Mono`
    and an awaitable of one with :class:`mono.AsyncMono`.
    """

    def __init__(self, transport: Transport[R]) -> None:
        self._transport = transport

    def _request(
        self,
        method: str,
        path: str,
        *,
        query: Optional[Mapping[str, Any]] = None,
        body: Optional[Any] = None,
        headers: Optional[Mapping[str, Optional[str]]] = None,
        files: Optional[Any] = None,
        data: Optional[Mapping[str, Any]] = None,
        options: Optional[RequestOptions] = None,
        retry: bool = True,
    ) -> R:
        return self._transport.request(
            method,
            path,
            query=query,
            body=body,
            headers=headers,
            files=files,
            data=data,
            options=options,
            retry=retry,
        )
