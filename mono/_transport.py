"""Shared HTTP transport: headers, serialisation, response parsing, errors and retries."""

from __future__ import annotations

import time
from abc import ABC, abstractmethod
from collections.abc import Awaitable, Coroutine, Mapping
from typing import Any, Callable, Generic, Optional, TypedDict, TypeVar, Union

import anyio
import httpx

from ._response import MonoResponse
from ._version import __version__
from .errors import APIConnectionError, APITimeoutError, MonoError, error_class_for_status

DEFAULT_BASE_URL = "https://api.withmono.com"
DEFAULT_TIMEOUT = 30.0
SECRET_KEY_HEADER = "mono-sec-key"
USER_AGENT = f"mono-python/{__version__}"

# Replaces the secret key wherever it would otherwise appear in an error message.
_REDACTED = "[redacted]"

# Retries are opt-in (``max_retries``) and limited to GET, so a payment or any other
# mutating call is never sent twice.
_RETRY_METHODS = frozenset({"GET"})
_RETRY_STATUSES = frozenset({429, 502, 503, 504})
# Errors raised before anything is sent because the request itself is malformed (for
# example an illegal header value or URL scheme). Retrying cannot fix them.
_NO_RETRY_EXCEPTIONS = (httpx.LocalProtocolError, httpx.UnsupportedProtocol)

# Wait 0.5s, 1s, 2s, ... between attempts, never more than 8s. A ``Retry-After`` header
# from the server replaces that wait, up to 60s.
_BACKOFF_BASE_SECONDS = 0.5
_BACKOFF_MAX_SECONDS = 8.0
_RETRY_AFTER_MAX_SECONDS = 60.0


class NotGiven:
    """Type of :data:`NOT_GIVEN`, the marker for "no timeout was configured".

    ``None`` cannot play that role because it already means "disable the timeout".
    """

    _instance: Optional[NotGiven] = None

    def __new__(cls) -> NotGiven:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __bool__(self) -> bool:
        return False

    def __repr__(self) -> str:
        return "NOT_GIVEN"


NOT_GIVEN = NotGiven()


class RequestOptions(TypedDict, total=False):
    """Per-call overrides accepted by every SDK method through ``options=``.

    The layers do not treat ``None`` the same way: a ``None`` value in ``query`` (or
    ``headers``) removes that parameter from the request, while the values in ``body``
    are sent as given, so ``None`` there is serialised as JSON ``null``.
    """

    headers: Mapping[str, str]
    """Merged over the default and per-method headers."""
    query: Mapping[str, Any]
    """Merged over the method's query parameters. A ``None`` value removes the parameter."""
    body: Mapping[str, Any]
    """Merged (top level) over the method's JSON body. Values are sent as given."""
    timeout: float
    """Timeout in seconds for this call only. ``None`` means "use the client timeout"."""


# What ``Transport.request`` returns: a ``MonoResponse`` for the sync transport and a
# coroutine resolving to one for the async transport. Resource classes are generic over
# it, which is how one class serves both clients.
R = TypeVar("R")


class Transport(ABC, Generic[R]):
    """Everything about a request that does not depend on sync vs async I/O."""

    def __init__(
        self,
        *,
        secret_key: str,
        base_url: str = DEFAULT_BASE_URL,
        timeout: Union[float, httpx.Timeout, None, NotGiven] = DEFAULT_TIMEOUT,
        max_retries: int = 0,
        default_headers: Optional[Mapping[str, str]] = None,
    ) -> None:
        if max_retries < 0:
            raise ValueError("max_retries must be >= 0")
        self._secret_key = secret_key
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_retries = max_retries
        self._default_headers = dict(default_headers or {})

    @abstractmethod
    def request(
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
        """Send a request and return the (possibly awaitable) response.

        ``retry=False`` opts this call out of retries whatever ``max_retries`` is.
        """

    # -- request construction -------------------------------------------------

    def _build_request(
        self,
        method: str,
        path: str,
        *,
        query: Optional[Mapping[str, Any]],
        body: Optional[Any],
        headers: Optional[Mapping[str, Optional[str]]],
        files: Optional[Any],
        data: Optional[Mapping[str, Any]],
        options: Optional[RequestOptions],
    ) -> dict[str, Any]:
        """Return the keyword arguments for ``httpx.Client.request``."""
        request_options: RequestOptions = options or {}

        kwargs: dict[str, Any] = {
            "method": method.upper(),
            "url": f"{self.base_url}/{path.lstrip('/')}",
            "headers": self._merge_headers(headers, request_options.get("headers")),
            # Never let an injected client follow a redirect: it would forward the secret
            # key header to another origin and can turn a POST into a GET.
            "follow_redirects": False,
        }

        timeout: Union[float, httpx.Timeout, None, NotGiven] = request_options.get("timeout")
        if timeout is None:
            timeout = self.timeout
        # NOT_GIVEN means "send no timeout", which leaves the HTTP client's own in force.
        if not isinstance(timeout, NotGiven):
            kwargs["timeout"] = timeout

        params = _merge_query(query, request_options.get("query"))
        if params:
            kwargs["params"] = params

        extra_body = request_options.get("body")
        is_form_request = files is not None or data is not None
        if is_form_request:
            form = dict(data or {})
            if extra_body:
                form.update(extra_body)
            if files is not None:
                kwargs["files"] = files
            if form:
                kwargs["data"] = form
        else:
            json_body = _merge_json_body(body, extra_body)
            if json_body is not None:
                kwargs["json"] = json_body
        return kwargs

    def _merge_headers(
        self,
        method_headers: Optional[Mapping[str, Optional[str]]],
        option_headers: Optional[Mapping[str, str]],
    ) -> httpx.Headers:
        """Layer the headers: SDK defaults, client defaults, the method's, then the call's.

        A later layer overrides an earlier one. A ``None`` value is skipped, so it never
        removes a header set by an earlier layer.
        """
        merged = httpx.Headers(
            {
                SECRET_KEY_HEADER: self._secret_key,
                "Accept": "application/json",
                "User-Agent": USER_AGENT,
            }
        )
        layers: tuple[Optional[Mapping[str, Optional[str]]], ...] = (
            self._default_headers,
            method_headers,
            option_headers,
        )
        for layer in layers:
            for name, value in (layer or {}).items():
                if value is not None:
                    merged[name] = value
        return merged

    # -- response handling ----------------------------------------------------

    def _secret_forms(self) -> list[str]:
        """The spellings of the secret key that can show up in an exception text."""
        key = self._secret_key
        if not key:
            return []
        # ``repr`` escapes unusual characters, and an exception text may quote the key as
        # a ``str`` or as ``bytes``. Slicing drops the quotes (and the ``b`` prefix).
        as_str_repr = repr(key)[1:-1]
        as_bytes_repr = repr(key.encode("utf-8", "backslashreplace"))[2:-1]
        forms = {key, as_str_repr, as_bytes_repr}
        # Longest first, so a form is replaced whole before any shorter form inside it.
        return sorted((form for form in forms if form), key=len, reverse=True)

    def _redact(self, text: str) -> Optional[str]:
        """Return ``text`` without the secret key, or ``None`` when that cannot be ensured."""
        forms = self._secret_forms()
        for form in forms:
            text = text.replace(form, _REDACTED)
        if any(form in text for form in forms):
            return None
        return text

    def _handle_response(self, response: httpx.Response) -> MonoResponse:
        """Convert an ``httpx.Response``; raise a typed error for non-2xx statuses."""
        raw = _decode_json(response)
        result = MonoResponse(
            status_code=response.status_code,
            headers=response.headers,
            raw=raw,
            content=response.content,
        )
        if 200 <= result.status_code < 300:
            return result

        fallback_message = f"HTTP {result.status_code}"
        message = _api_error_message(raw) or fallback_message
        error_class = error_class_for_status(result.status_code)
        raise error_class(
            self._redact(message) or fallback_message,
            response=result,
            body=raw if raw is not None else result.text,
        )

    def _connection_error(self, exc: httpx.RequestError) -> MonoError:
        """Convert an ``httpx`` error. Callers raise the result ``from None``.

        The ``httpx`` exception is deliberately not chained: its text and its request can
        hold the secret key. Its class name is kept in ``cause_type`` instead.
        """
        name = type(exc).__name__
        detail = self._redact(str(exc))
        message = f"{name}: {detail}" if detail else name
        if isinstance(exc, httpx.TimeoutException):
            return APITimeoutError(message, cause_type=name)
        return APIConnectionError(message, cause_type=name)

    # -- retries --------------------------------------------------------------

    def _can_retry(self, method: str, attempt: int, retry: bool) -> bool:
        """Whether another attempt is allowed. ``attempt`` counts from 0."""
        return retry and attempt < self.max_retries and method.upper() in _RETRY_METHODS

    def _retry_delay(self, attempt: int, response: Optional[httpx.Response] = None) -> float:
        """Seconds to wait before the next attempt.

        The server's ``Retry-After`` wins when it sends a usable one. Otherwise the wait
        doubles with each attempt.
        """
        if response is not None:
            retry_after = _retry_after_seconds(response)
            if retry_after is not None:
                return min(retry_after, _RETRY_AFTER_MAX_SECONDS)
        return float(min(_BACKOFF_BASE_SECONDS * 2**attempt, _BACKOFF_MAX_SECONDS))

    def _should_retry_exception(
        self, method: str, attempt: int, exc: httpx.RequestError, retry: bool
    ) -> bool:
        return (
            isinstance(exc, httpx.TransportError)
            and not isinstance(exc, _NO_RETRY_EXCEPTIONS)
            and self._can_retry(method, attempt, retry)
        )

    def _should_retry_response(
        self, method: str, attempt: int, response: httpx.Response, retry: bool
    ) -> bool:
        return response.status_code in _RETRY_STATUSES and self._can_retry(method, attempt, retry)


class SyncTransport(Transport[MonoResponse]):
    """Transport backed by an ``httpx.Client``."""

    def __init__(
        self,
        client: httpx.Client,
        *,
        secret_key: str,
        base_url: str = DEFAULT_BASE_URL,
        timeout: Union[float, httpx.Timeout, None, NotGiven] = DEFAULT_TIMEOUT,
        max_retries: int = 0,
        default_headers: Optional[Mapping[str, str]] = None,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        super().__init__(
            secret_key=secret_key,
            base_url=base_url,
            timeout=timeout,
            max_retries=max_retries,
            default_headers=default_headers,
        )
        self._client = client
        self._sleep = sleep

    def request(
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
    ) -> MonoResponse:
        kwargs = self._build_request(
            method,
            path,
            query=query,
            body=body,
            headers=headers,
            files=files,
            data=data,
            options=options,
        )
        attempt = 0
        while True:
            try:
                response = self._client.request(**kwargs)
            except httpx.RequestError as exc:
                if self._should_retry_exception(method, attempt, exc, retry):
                    self._sleep(self._retry_delay(attempt))
                    attempt += 1
                    continue
                raise self._connection_error(exc) from None
            if self._should_retry_response(method, attempt, response, retry):
                self._sleep(self._retry_delay(attempt, response))
                attempt += 1
                continue
            return self._handle_response(response)


class AsyncTransport(Transport[Coroutine[Any, Any, MonoResponse]]):
    """Transport backed by an ``httpx.AsyncClient``."""

    def __init__(
        self,
        client: httpx.AsyncClient,
        *,
        secret_key: str,
        base_url: str = DEFAULT_BASE_URL,
        timeout: Union[float, httpx.Timeout, None, NotGiven] = DEFAULT_TIMEOUT,
        max_retries: int = 0,
        default_headers: Optional[Mapping[str, str]] = None,
        sleep: Callable[[float], Awaitable[None]] = anyio.sleep,
    ) -> None:
        super().__init__(
            secret_key=secret_key,
            base_url=base_url,
            timeout=timeout,
            max_retries=max_retries,
            default_headers=default_headers,
        )
        self._client = client
        self._sleep = sleep

    async def request(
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
    ) -> MonoResponse:
        kwargs = self._build_request(
            method,
            path,
            query=query,
            body=body,
            headers=headers,
            files=files,
            data=data,
            options=options,
        )
        attempt = 0
        while True:
            try:
                response = await self._client.request(**kwargs)
            except httpx.RequestError as exc:
                if self._should_retry_exception(method, attempt, exc, retry):
                    await self._sleep(self._retry_delay(attempt))
                    attempt += 1
                    continue
                raise self._connection_error(exc) from None
            if self._should_retry_response(method, attempt, response, retry):
                await self._sleep(self._retry_delay(attempt, response))
                attempt += 1
                continue
            return self._handle_response(response)


# -- helpers that need no transport state --------------------------------------


def _query_value(value: Any) -> Any:
    """Format a query value for the wire: booleans as ``true``/``false``, lists without ``None``."""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (list, tuple)):
        return [_query_value(item) for item in value if item is not None]
    return value


def _merge_query(
    method_query: Optional[Mapping[str, Any]], option_query: Optional[Mapping[str, Any]]
) -> dict[str, Any]:
    """Merge the call's query over the method's. A ``None`` value removes the parameter."""
    params: dict[str, Any] = {}
    for layer in (method_query, option_query):
        for name, value in (layer or {}).items():
            if value is None:
                params.pop(name, None)
            else:
                params[name] = _query_value(value)
    return params


def _merge_json_body(body: Optional[Any], extra_body: Optional[Mapping[str, Any]]) -> Any:
    """Merge ``options["body"]`` over the top level of the method's JSON body."""
    if extra_body is None:
        return body
    if body is None:
        return dict(extra_body)
    if isinstance(body, Mapping):
        return {**body, **extra_body}
    raise TypeError(
        f'options["body"] can only be merged into a JSON object body, not {type(body).__name__}'
    )


def _decode_json(response: httpx.Response) -> Any:
    """Return the decoded JSON body, or ``None`` when the body is empty or not JSON."""
    if not response.content:
        return None
    try:
        return response.json()
    except ValueError:
        return None


def _api_error_message(raw: Any) -> Optional[str]:
    """Return the ``message`` field of a Mono error body, if it has a usable one."""
    if not isinstance(raw, dict):
        return None
    message = raw.get("message")
    if isinstance(message, str) and message:
        return message
    return None


def _retry_after_seconds(response: httpx.Response) -> Optional[float]:
    """Read ``Retry-After`` as a number of seconds.

    Returns ``None`` when the header is absent or is not a finite, non-negative number
    (the HTTP-date form is not supported).
    """
    header = response.headers.get("retry-after")
    if header is None:
        return None
    try:
        seconds = float(header)
    except ValueError:
        return None
    if 0 <= seconds < float("inf"):
        return seconds
    return None
