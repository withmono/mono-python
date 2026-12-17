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

# Environment variable read when no ``secret_key`` argument is passed.
_SECRET_KEY_ENV_VAR = "MONO_SEC_KEY"

# Default of the constructors' ``timeout``: it tells "left out" apart from an explicit
# ``None``. Typed ``Any`` so the public signature reads ``Union[float, httpx.Timeout, None]``.
_TIMEOUT_NOT_GIVEN: Any = NOT_GIVEN

# What a resource method of the async client returns: something to ``await``.
_AsyncResponse = Coroutine[Any, Any, MonoResponse]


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
        # Create our own HTTP client only now that the arguments are validated: nothing
        # below can fail, so a constructor error never leaves an open client behind.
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
        # Create our own HTTP client only now that the arguments are validated: nothing
        # below can fail, so a constructor error never leaves an open client behind.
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
        self.customers: Customers[_AsyncResponse] = Customers(self._transport)
        self.connect: Connect[_AsyncResponse] = Connect(self._transport)
        self.payments: Payments[_AsyncResponse] = Payments(self._transport)
        self.direct_debit: DirectDebit[_AsyncResponse] = DirectDebit(self._transport)
        self.disburse: Disburse[_AsyncResponse] = Disburse(self._transport)
        self.money_operations: MoneyOperations[_AsyncResponse] = MoneyOperations(self._transport)
        self.lookup: Lookup[_AsyncResponse] = Lookup(self._transport)
        self.prove: Prove[_AsyncResponse] = Prove(self._transport)
        self.telco: Telco[_AsyncResponse] = Telco(self._transport)
        self.whatsapp_payments: WhatsAppPayments[_AsyncResponse] = WhatsAppPayments(self._transport)
        self.misc: Misc[_AsyncResponse] = Misc(self._transport)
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


def _resolve_secret_key(secret_key: Optional[str]) -> str:
    """Return the key to use: the argument if it has one, else the environment variable.

    Surrounding whitespace is stripped, and a blank value counts as missing. The error
    messages never echo the key.
    """
    if secret_key is not None and not isinstance(secret_key, str):
        raise TypeError("secret_key must be a str")
    for candidate in (secret_key, os.environ.get(_SECRET_KEY_ENV_VAR)):
        key = candidate.strip() if candidate else ""
        if key:
            _check_secret_key_characters(key)
            return key
    raise MissingSecretKeyError(
        "No Mono secret key provided. Pass secret_key=... or set the MONO_SEC_KEY "
        "environment variable."
    )


def _check_secret_key_characters(key: str) -> None:
    """Reject a key that could not be sent as an HTTP header value."""
    if not key.isascii() or not key.isprintable():
        raise ValueError(
            "The Mono secret key contains a control, non-printable or non-ASCII "
            "character. Check the value for stray line breaks or copy/paste damage."
        )


def _resolve_timeout(
    timeout: Union[float, httpx.Timeout, None, NotGiven], owns_http_client: bool
) -> Union[float, httpx.Timeout, None, NotGiven]:
    """Pick the timeout the transport applies to every request.

    An explicit value is used as is. When it was left out, an HTTP client the SDK created
    gets the default, and an injected one keeps its own (``NOT_GIVEN`` is passed through).
    """
    if isinstance(timeout, NotGiven) and owns_http_client:
        return DEFAULT_TIMEOUT
    return timeout


def _check_max_retries(max_retries: int) -> None:
    if max_retries < 0:
        raise ValueError("max_retries must be >= 0")
