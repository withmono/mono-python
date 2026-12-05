"""The ``Mono`` (sync) and ``AsyncMono`` (async) clients."""

from __future__ import annotations

import os
from collections.abc import Coroutine, Mapping
from types import TracebackType
from typing import Any, Optional, Union

import httpx

from ._response import MonoResponse
from ._transport import (
    DEFAULT_BASE_URL,
    DEFAULT_TIMEOUT,
    NOT_GIVEN,
    AsyncTransport,
    NotGiven,
    RequestOptions,
    SyncTransport,
)
from .errors import MissingSecretKeyError
from .resources import (
    Connect,
    Customers,
    DirectDebit,
    Disburse,
    Lookup,
    Misc,
    MoneyOperations,
    Payments,
    Prove,
    Telco,
    WhatsAppPayments,
)

_ENV_KEY = "MONO_SEC_KEY"


# Default of the constructors' ``timeout``. Typed ``Any`` so the public signature reads
# ``Union[float, httpx.Timeout, None]``.
_TIMEOUT_NOT_GIVEN: Any = NOT_GIVEN


def _resolve_secret_key(secret_key: Optional[str]) -> str:
    """Return the stripped key from the argument or the environment.

    The error messages never echo the key.
    """
    if secret_key is not None and not isinstance(secret_key, str):
        raise TypeError("secret_key must be a str")
    candidates = [secret_key, os.environ.get(_ENV_KEY)]
    for candidate in candidates:
        key = candidate.strip() if candidate else ""
        if not key:
            continue
        if not key.isascii() or not key.isprintable():
            raise ValueError(
                "The Mono secret key contains a control, non-printable or non-ASCII "
                "character. Check the value for stray line breaks or copy/paste damage."
            )
        return key
    raise MissingSecretKeyError(
        "No Mono secret key provided. Pass secret_key=... or set the MONO_SEC_KEY "
        "environment variable."
    )


def _resolve_timeout(
    timeout: Union[float, httpx.Timeout, None, NotGiven], owns_http_client: bool
) -> Union[float, httpx.Timeout, None, NotGiven]:
    if isinstance(timeout, NotGiven) and owns_http_client:
        return DEFAULT_TIMEOUT
    return timeout


def _check_max_retries(max_retries: int) -> None:
    if max_retries < 0:
        raise ValueError("max_retries must be >= 0")


class Mono:
    """Synchronous client for the Mono API.

    Sandbox and production share one host; the secret key selects the environment.

    ``timeout`` (seconds or an ``httpx.Timeout``) applies to every request and defaults to
    30 seconds. When you pass your own ``http_client`` and leave ``timeout`` out, the SDK
    sets no per-request timeout, so the timeout configured on that client applies. An
    explicit ``timeout=`` always wins (``None`` disables timeouts), and
    ``options={"timeout": ...}`` overrides it for a single call.
    """

    def __init__(
        self,
        secret_key: Optional[str] = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: Union[float, httpx.Timeout, None] = _TIMEOUT_NOT_GIVEN,
        max_retries: int = 0,
        http_client: Optional[httpx.Client] = None,
        default_headers: Optional[Mapping[str, str]] = None,
    ) -> None:
        key = _resolve_secret_key(secret_key)
        _check_max_retries(max_retries)
        self.base_url = base_url.rstrip("/")
        self._owns_http_client = http_client is None
        # Created last: nothing below can fail, so an owned client is never leaked.
        self._http_client = http_client if http_client is not None else httpx.Client()
        self._transport = SyncTransport(
            self._http_client,
            secret_key=key,
            base_url=self.base_url,
            timeout=_resolve_timeout(timeout, self._owns_http_client),
            max_retries=max_retries,
            default_headers=default_headers,
        )

        # --- resources ---
        self.customers: Customers[MonoResponse] = Customers(self._transport)
        self.connect: Connect[MonoResponse] = Connect(self._transport)
        self.payments: Payments[MonoResponse] = Payments(self._transport)
        self.direct_debit: DirectDebit[MonoResponse] = DirectDebit(self._transport)
        self.disburse: Disburse[MonoResponse] = Disburse(self._transport)
        self.money_operations: MoneyOperations[MonoResponse] = MoneyOperations(self._transport)
        self.lookup: Lookup[MonoResponse] = Lookup(self._transport)
        self.prove: Prove[MonoResponse] = Prove(self._transport)
        self.telco: Telco[MonoResponse] = Telco(self._transport)
        self.whatsapp_payments: WhatsAppPayments[MonoResponse] = WhatsAppPayments(self._transport)
        self.misc: Misc[MonoResponse] = Misc(self._transport)
        # --- end resources ---

    def request(
        self,
        method: str,
        path: str,
        *,
        query: Optional[Mapping[str, Any]] = None,
        body: Optional[Any] = None,
        headers: Optional[Mapping[str, Optional[str]]] = None,
        options: Optional[RequestOptions] = None,
    ) -> MonoResponse:
        """Low-level escape hatch for endpoints the SDK does not cover yet."""
        return self._transport.request(
            method, path, query=query, body=body, headers=headers, options=options
        )

    def close(self) -> None:
        """Close the underlying HTTP client if the SDK created it."""
        if self._owns_http_client:
            self._http_client.close()

    def __enter__(self) -> Mono:
        return self

    def __exit__(
        self,
        exc_type: Optional[type[BaseException]],
        exc: Optional[BaseException],
        tb: Optional[TracebackType],
    ) -> None:
        self.close()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(base_url={self.base_url!r})"


class AsyncMono:
    """Asynchronous client for the Mono API. Every resource method returns an awaitable.

    ``timeout`` (seconds or an ``httpx.Timeout``) applies to every request and defaults to
    30 seconds. When you pass your own ``http_client`` and leave ``timeout`` out, the SDK
    sets no per-request timeout, so the timeout configured on that client applies. An
    explicit ``timeout=`` always wins (``None`` disables timeouts), and
    ``options={"timeout": ...}`` overrides it for a single call.
    """

    def __init__(
        self,
        secret_key: Optional[str] = None,
        *,
        base_url: str = DEFAULT_BASE_URL,
        timeout: Union[float, httpx.Timeout, None] = _TIMEOUT_NOT_GIVEN,
        max_retries: int = 0,
        http_client: Optional[httpx.AsyncClient] = None,
        default_headers: Optional[Mapping[str, str]] = None,
    ) -> None:
        key = _resolve_secret_key(secret_key)
        _check_max_retries(max_retries)
        self.base_url = base_url.rstrip("/")
        self._owns_http_client = http_client is None
        # Created last: nothing below can fail, so an owned client is never leaked.
        self._http_client = http_client if http_client is not None else httpx.AsyncClient()
        self._transport = AsyncTransport(
            self._http_client,
            secret_key=key,
            base_url=self.base_url,
            timeout=_resolve_timeout(timeout, self._owns_http_client),
            max_retries=max_retries,
            default_headers=default_headers,
        )

        # --- resources ---
        self.customers: Customers[Coroutine[Any, Any, MonoResponse]] = Customers(self._transport)
        self.connect: Connect[Coroutine[Any, Any, MonoResponse]] = Connect(self._transport)
        self.payments: Payments[Coroutine[Any, Any, MonoResponse]] = Payments(self._transport)
        self.direct_debit: DirectDebit[Coroutine[Any, Any, MonoResponse]] = DirectDebit(
            self._transport
        )
        self.disburse: Disburse[Coroutine[Any, Any, MonoResponse]] = Disburse(self._transport)
        self.money_operations: MoneyOperations[Coroutine[Any, Any, MonoResponse]] = MoneyOperations(
            self._transport
        )
        self.lookup: Lookup[Coroutine[Any, Any, MonoResponse]] = Lookup(self._transport)
        self.prove: Prove[Coroutine[Any, Any, MonoResponse]] = Prove(self._transport)
        self.telco: Telco[Coroutine[Any, Any, MonoResponse]] = Telco(self._transport)
        self.whatsapp_payments: WhatsAppPayments[Coroutine[Any, Any, MonoResponse]] = (
            WhatsAppPayments(self._transport)
        )
        self.misc: Misc[Coroutine[Any, Any, MonoResponse]] = Misc(self._transport)
        # --- end resources ---

    async def request(
        self,
        method: str,
        path: str,
        *,
        query: Optional[Mapping[str, Any]] = None,
        body: Optional[Any] = None,
        headers: Optional[Mapping[str, Optional[str]]] = None,
        options: Optional[RequestOptions] = None,
    ) -> MonoResponse:
        """Low-level escape hatch for endpoints the SDK does not cover yet."""
        return await self._transport.request(
            method, path, query=query, body=body, headers=headers, options=options
        )

    async def aclose(self) -> None:
        """Close the underlying HTTP client if the SDK created it."""
        if self._owns_http_client:
            await self._http_client.aclose()

    async def __aenter__(self) -> AsyncMono:
        return self

    async def __aexit__(
        self,
        exc_type: Optional[type[BaseException]],
        exc: Optional[BaseException],
        tb: Optional[TracebackType],
    ) -> None:
        await self.aclose()

    def __repr__(self) -> str:
        return f"{type(self).__name__}(base_url={self.base_url!r})"
