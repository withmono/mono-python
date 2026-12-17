from __future__ import annotations

import asyncio
import copy
import pickle
from typing import Any, Callable

import httpx
import pytest

from mono import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AsyncMono,
    InternalServerError,
    Mono,
    MonoError,
    RateLimitError,
)
from mono._transport import AsyncTransport, SyncTransport
from mono._utils import bool_header, clean, is_given, path, require_fields
from tests.conftest import TEST_KEY, Recorder, make_async_client, make_client


def test_query_drops_none_and_serialises_bools(client: Mono, recorder: Recorder) -> None:
    client.request(
        "GET", "/x", query={"page": 2, "paginate": False, "real": True, "skip": None, "q": "a b"}
    )
    assert recorder.last_query == {"page": "2", "paginate": "false", "real": "true", "q": "a b"}


def test_no_query_no_question_mark(client: Mono, recorder: Recorder) -> None:
    client.request("GET", "/x", query={"skip": None})
    assert str(recorder.last.url) == "https://api.withmono.com/x"


def test_none_headers_dropped(client: Mono, recorder: Recorder) -> None:
    client.request("GET", "/x", headers={"x-realtime": None, "x-other": "1"})
    assert "x-realtime" not in recorder.last.headers
    assert recorder.last.headers["x-other"] == "1"


@pytest.mark.parametrize("method", ["GET", "DELETE"])
def test_bodyless_requests_send_no_body(client: Mono, recorder: Recorder, method: str) -> None:
    client.request(method, "/x")
    assert recorder.last.content == b""
    assert "content-type" not in recorder.last.headers
    assert recorder.last_json is None


def test_json_body(client: Mono, recorder: Recorder) -> None:
    client.request("POST", "/x", body={"amount": 20000, "nested": {"a": [1, None]}})
    assert recorder.last.headers["content-type"] == "application/json"
    assert recorder.last_json == {"amount": 20000, "nested": {"a": [1, None]}}


def test_empty_dict_body_is_still_sent(client: Mono, recorder: Recorder) -> None:
    client.request("POST", "/x", body={})
    assert recorder.last_json == {}


def test_options_merging(recorder: Recorder) -> None:
    client = make_client(recorder, default_headers={"X-App": "demo", "X-Keep": "1"})
    client.request(
        "POST",
        "/x",
        query={"a": 1, "b": 2},
        body={"x": 1, "y": {"deep": True}},
        headers={"x-realtime": "true"},
        options={
            "headers": {"X-APP": "override", "Idempotency-Key": "abc"},
            "query": {"b": 3, "c": True},
            "body": {"y": "replaced", "z": 9},
        },
    )
    headers = recorder.last.headers
    assert headers["x-app"] == "override"
    assert headers["x-keep"] == "1"
    assert headers["x-realtime"] == "true"
    assert headers["idempotency-key"] == "abc"
    assert headers["mono-sec-key"] == TEST_KEY
    assert recorder.last_query == {"a": "1", "b": "3", "c": "true"}
    assert recorder.last_json == {"x": 1, "y": "replaced", "z": 9}


def test_options_can_override_secret_key_explicitly(client: Mono, recorder: Recorder) -> None:
    client.request("GET", "/x", options={"headers": {"mono-sec-key": "other"}})
    assert recorder.last.headers["mono-sec-key"] == "other"


def test_options_body_used_when_method_has_none(client: Mono, recorder: Recorder) -> None:
    client.request("POST", "/x", options={"body": {"extra": 1}})
    assert recorder.last_json == {"extra": 1}


def test_multipart_passthrough(client: Mono, recorder: Recorder) -> None:
    client._transport.request(
        "POST",
        "/upload",
        files={"file": ("a.txt", b"hello", "text/plain")},
        data={"kind": "statement"},
    )
    assert recorder.last.headers["content-type"].startswith("multipart/form-data")
    body = recorder.last.content
    assert b"hello" in body and b"statement" in body and b'filename="a.txt"' in body


def test_non_json_response() -> None:
    recorder = Recorder(
        content=b"%PDF-1.4 binary \xff", headers={"content-type": "application/pdf"}
    )
    response = make_client(recorder).request("GET", "/statement.pdf")
    assert response.raw is None
    assert response.content == b"%PDF-1.4 binary \xff"
    assert response.text.startswith("%PDF-1.4")
    assert response.headers["content-type"] == "application/pdf"
    assert response.data is None and response.status is None and response.meta is None
    assert response.get("data", "fallback") == "fallback"


def test_empty_response_body() -> None:
    response = make_client(Recorder(status_code=204, content=b"")).request("DELETE", "/x")
    assert response.status_code == 204
    assert response.raw is None and response.content == b"" and response.text == ""


def test_non_object_json_is_handled_defensively() -> None:
    response = make_client(Recorder(json=[1, 2])).request("GET", "/x")
    assert response.raw == [1, 2]
    assert response[0] == 1
    assert response.data is None and response.message is None
    assert response.get("x") is None


def _raising(exc_type: type[Exception]) -> Callable[[httpx.Request], httpx.Response]:
    def handler(request: httpx.Request) -> httpx.Response:
        raise exc_type(f"boom {request.headers['mono-sec-key']}", request=request)

    return handler


def test_timeout_mapping() -> None:
    client = make_client(_raising(httpx.ReadTimeout))
    with pytest.raises(APITimeoutError) as info:
        client.request("GET", "/x")
    assert isinstance(info.value, APIConnectionError)
    assert info.value.__cause__ is None and info.value.__suppress_context__
    assert info.value.cause_type == "ReadTimeout"
    assert str(info.value) == "ReadTimeout: boom [redacted]"
    assert TEST_KEY not in str(info.value) and TEST_KEY not in repr(info.value)


def test_connection_error_mapping() -> None:
    client = make_client(_raising(httpx.ConnectError))
    with pytest.raises(APIConnectionError) as info:
        client.request("POST", "/x", body={"a": 1})
    assert not isinstance(info.value, APITimeoutError)
    assert info.value.__cause__ is None and info.value.__suppress_context__
    assert info.value.cause_type == "ConnectError"
    assert str(info.value) == "ConnectError: boom [redacted]"
    assert TEST_KEY not in str(info.value)


def test_async_timeout_mapping() -> None:
    client = make_async_client(_raising(httpx.ConnectTimeout))
    with pytest.raises(APITimeoutError):
        asyncio.run(client.request("GET", "/x"))


# -- retries ------------------------------------------------------------------


class Flaky:
    """Fails ``failures`` times (with a status code or an exception), then succeeds."""

    def __init__(self, failures: int, failure: Any = 503, headers: Any = None) -> None:
        self.failures = failures
        self.failure = failure
        self.headers = headers or {}
        self.calls = 0

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.calls += 1
        if self.calls <= self.failures:
            if isinstance(self.failure, int):
                return httpx.Response(
                    self.failure, json={"message": "slow down"}, headers=self.headers
                )
            raise self.failure("boom", request=request)
        return httpx.Response(200, json={"status": "successful", "data": {"ok": True}})


def _with_sleeps(client: Mono) -> list[float]:
    sleeps: list[float] = []
    client._transport._sleep = sleeps.append
    return sleeps


def test_no_retries_by_default() -> None:
    handler = Flaky(failures=1)
    client = make_client(handler)
    sleeps = _with_sleeps(client)
    with pytest.raises(InternalServerError):
        client.request("GET", "/x")
    assert handler.calls == 1 and sleeps == []

    handler = Flaky(failures=1, failure=httpx.ConnectError)
    with pytest.raises(APIConnectionError):
        make_client(handler).request("GET", "/x")
    assert handler.calls == 1


@pytest.mark.parametrize("failure", [429, 502, 503, 504, httpx.ConnectError, httpx.ReadTimeout])
def test_get_retried_when_enabled(failure: Any) -> None:
    handler = Flaky(failures=2, failure=failure)
    client = make_client(handler, max_retries=2)
    sleeps = _with_sleeps(client)
    response = client.request("GET", "/x")
    assert response.data == {"ok": True}
    assert handler.calls == 3
    assert sleeps == [0.5, 1.0]


def test_retries_exhausted_raises_last_error() -> None:
    handler = Flaky(failures=10, failure=429)
    client = make_client(handler, max_retries=2)
    sleeps = _with_sleeps(client)
    with pytest.raises(RateLimitError):
        client.request("GET", "/x")
    assert handler.calls == 3 and len(sleeps) == 2

    handler = Flaky(failures=10, failure=httpx.ReadTimeout)
    client = make_client(handler, max_retries=1)
    _with_sleeps(client)
    with pytest.raises(APITimeoutError):
        client.request("GET", "/x")
    assert handler.calls == 2


def test_backoff_is_capped() -> None:
    handler = Flaky(failures=6)
    client = make_client(handler, max_retries=6)
    sleeps = _with_sleeps(client)
    client.request("GET", "/x")
    assert sleeps == [0.5, 1.0, 2.0, 4.0, 8.0, 8.0]


def test_retry_after_honoured() -> None:
    handler = Flaky(failures=1, failure=429, headers={"Retry-After": "3"})
    client = make_client(handler, max_retries=1)
    sleeps = _with_sleeps(client)
    client.request("GET", "/x")
    assert sleeps == [3.0]

    handler = Flaky(
        failures=1, failure=429, headers={"Retry-After": "Wed, 21 Oct 2026 07:28:00 GMT"}
    )
    client = make_client(handler, max_retries=1)
    sleeps = _with_sleeps(client)
    client.request("GET", "/x")
    assert sleeps == [0.5]


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
@pytest.mark.parametrize("failure", [503, 429, httpx.ConnectError, httpx.ReadTimeout])
def test_mutating_methods_never_retried(method: str, failure: Any) -> None:
    handler = Flaky(failures=1, failure=failure)
    client = make_client(handler, max_retries=5)
    sleeps = _with_sleeps(client)
    with pytest.raises((InternalServerError, RateLimitError, APIConnectionError)):
        client.request(method, "/v2/payments/initiate")
    assert handler.calls == 1 and sleeps == []


def test_non_retryable_status_not_retried() -> None:
    handler = Flaky(failures=1, failure=500)
    client = make_client(handler, max_retries=3)
    with pytest.raises(InternalServerError):
        client.request("GET", "/x")
    assert handler.calls == 1


def test_async_retry() -> None:
    handler = Flaky(failures=1, failure=503)
    client = make_async_client(handler, max_retries=1)
    sleeps: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        sleeps.append(seconds)

    client._transport._sleep = fake_sleep
    response = asyncio.run(client.request("GET", "/x"))
    assert response.data == {"ok": True}
    assert handler.calls == 2 and sleeps == [0.5]

    handler = Flaky(failures=1, failure=503)
    client = make_async_client(handler, max_retries=1)
    with pytest.raises(InternalServerError):
        asyncio.run(client.request("POST", "/x", body={}))
    assert handler.calls == 1


# -- utils --------------------------------------------------------------------


def test_clean() -> None:
    source = {
        "a": 1,
        "b": None,
        "c": {"d": None, "e": 0, "f": {"g": None}},
        "h": [None, 1],
        "i": "",
    }
    # top level only: nested mappings and lists pass through verbatim
    assert clean(source) == {
        "a": 1,
        "c": {"d": None, "e": 0, "f": {"g": None}},
        "h": [None, 1],
        "i": "",
    }
    assert source["b"] is None  # input untouched


def test_nested_none_in_caller_objects_is_sent_as_given(client: Mono, recorder: Recorder) -> None:
    client.connect.auth.initiate_account_linking(
        customer={"name": "Ada", "email": None},
        scope="auth",
        redirect_url="https://example.com",
        meta={"ref": "ref_1234567890", "note": None},
    )
    assert recorder.last_json == {
        "customer": {"name": "Ada", "email": None},
        "scope": "auth",
        "meta": {"ref": "ref_1234567890", "note": None},
        "redirect_url": "https://example.com",
    }


def test_path() -> None:
    assert path("/v2/accounts/{}", "abc123") == "/v2/accounts/abc123"
    assert path("/v2/accounts/{}/jobs/{}", "a/b c", 7) == "/v2/accounts/a%2Fb%20c/jobs/7"
    assert path("/v3/institutions") == "/v3/institutions"
    for bad in (None, ""):
        with pytest.raises(ValueError):
            path("/v2/accounts/{}", bad)
    with pytest.raises(ValueError):
        path("/v2/accounts/{}")
    with pytest.raises(ValueError):
        path("/v2/accounts/{}", "a", "b")
    for dots in (".", ".."):
        with pytest.raises(ValueError):
            path("/v2/accounts/{}/balance", dots)
    assert path("/v2/accounts/{}", "...") == "/v2/accounts/..."
    assert path("/v2/accounts/{}", "a..b") == "/v2/accounts/a..b"
    for raw in (b"abc", bytearray(b"abc")):
        with pytest.raises(TypeError):
            path("/v2/accounts/{}", raw)


def test_bool_header() -> None:
    assert bool_header(True) == "true"
    assert bool_header(False) == "false"
    assert bool_header(None) is None


def test_is_given() -> None:
    for value in (0, False, "", "x"):
        assert is_given("a", value, None)
    assert not is_given("a", None, None)
    assert not is_given("a", None, {})
    assert not is_given("a", None, {"body": None})
    assert not is_given("a", None, {"body": {"b": 1}})
    assert is_given("a", None, {"body": {"a": 1}})
    # The key is sent as JSON null, so the caller did supply it.
    assert is_given("a", None, {"body": {"a": None}})


def test_is_given_in_the_query() -> None:
    for value in (0, False, "", "x"):
        assert is_given("a", value, None, section="query")
        assert is_given("a", None, {"query": {"a": value}}, section="query")
    for options in (None, {}, {"query": None}, {"query": {"b": 1}}, {"body": {"a": 1}}):
        assert not is_given("a", None, options, section="query")
    # None in options["query"] removes the parameter, even one passed as an argument.
    assert not is_given("a", None, {"query": {"a": None}}, section="query")
    assert not is_given("a", "x", {"query": {"a": None}}, section="query")
    # Body fields do not look in options["query"].
    assert not is_given("a", None, {"query": {"a": 1}})


def test_require_fields_names_every_missing_field_in_one_error() -> None:
    required = {
        'type is "x"': {"a": None, "b": 0, "c": None, "d": None},
        'mode is "y"': {"e": None},
        'mode is "z"': {"f": 1},
    }
    with pytest.raises(ValueError) as excinfo:
        require_fields("do_thing", required, {"body": {"d": 1}})
    assert str(excinfo.value) == (
        'do_thing is missing a, c (required when type is "x"); e (required when mode is "y")'
    )
    assert not isinstance(excinfo.value, MonoError)


def test_require_fields_accepts_a_complete_call() -> None:
    require_fields("do_thing", {}, None)
    require_fields("do_thing", {'type is "x"': {"a": 0, "b": False}}, None)
    require_fields("do_thing", {'type is "x"': {"a": None}}, {"body": {"a": 1}})


def test_require_fields_in_the_query() -> None:
    required = {"b is given": {"a": None}}
    require_fields("do_thing", required, {"query": {"a": 1}}, section="query")
    with pytest.raises(ValueError, match=r"^do_thing is missing a \(required when b is given\)$"):
        require_fields("do_thing", required, {"body": {"a": 1}}, section="query")


# -- secret key redaction -----------------------------------------------------


def _raising_text(text: str) -> Callable[[httpx.Request], httpx.Response]:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(text, request=request)

    return handler


def _client_with_key(key: str, handler: Any) -> SyncTransport:
    return SyncTransport(httpx.Client(transport=httpx.MockTransport(handler)), secret_key=key)


@pytest.mark.parametrize(
    ("key", "text", "expected"),
    [
        ("sk_plain", "bad header sk_plain", "ConnectError: bad header [redacted]"),
        ("sk'q\\x", "bad " + repr("sk'q\\x"), None),
        ("sk\\x", "bad " + repr(b"sk\\x"), None),
        # the key overlaps the placeholder, so the redacted text cannot be trusted
        ("red", "bad red", "ConnectError"),
        ("sk_plain", "", "ConnectError"),
        ("sk_plain", "nothing secret", "ConnectError: nothing secret"),
    ],
)
def test_connection_error_never_contains_key(key: str, text: str, expected: Any) -> None:
    transport = _client_with_key(key, _raising_text(text))
    with pytest.raises(APIConnectionError) as info:
        transport.request("GET", "/x")
    message = str(info.value)
    for form in (key, repr(key)[1:-1], repr(key.encode())[2:-1]):
        assert form not in message
    assert message.startswith("ConnectError")
    if expected is not None:
        assert message == expected
    assert info.value.__cause__ is None and info.value.__suppress_context__
    assert info.value.cause_type == "ConnectError"


def test_illegal_header_value_does_not_leak_key() -> None:
    # A real httpx/h11 failure path: a newline in a header value raises LocalProtocolError
    # whose text quotes the offending value.
    key = "sk_live\nsecretpart"

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.LocalProtocolError(
            f"Illegal header value {request.headers['mono-sec-key'].encode()!r}", request=request
        )

    transport = _client_with_key(key, handler)
    with pytest.raises(APIConnectionError) as info:
        transport.request("GET", "/x")
    assert "secretpart" not in str(info.value) and "secretpart" not in repr(info.value)
    assert info.value.cause_type == "LocalProtocolError"


@pytest.mark.parametrize("exc_type", [httpx.LocalProtocolError, httpx.UnsupportedProtocol])
def test_malformed_request_errors_not_retried(exc_type: Any) -> None:
    handler = Flaky(failures=5, failure=exc_type)
    client = make_client(handler, max_retries=3)
    sleeps = _with_sleeps(client)
    with pytest.raises(APIConnectionError) as info:
        client.request("GET", "/x")
    assert handler.calls == 1 and sleeps == []
    assert info.value.cause_type == exc_type.__name__


def test_async_connection_error_not_chained() -> None:
    client = make_async_client(_raising(httpx.ConnectError))
    with pytest.raises(APIConnectionError) as info:
        asyncio.run(client.request("GET", "/x"))
    assert info.value.__cause__ is None and info.value.__suppress_context__
    assert info.value.cause_type == "ConnectError"
    assert TEST_KEY not in str(info.value)


# -- pickling -----------------------------------------------------------------


def test_status_errors_pickle_and_deepcopy() -> None:
    body = {"status": "failed", "message": "slow down", "data": None}
    recorder = Recorder(status_code=429, json=body, headers={"Retry-After": "3"})
    with pytest.raises(RateLimitError) as info:
        make_client(recorder).request("GET", "/x")
    error = info.value
    for clone in (pickle.loads(pickle.dumps(error)), copy.deepcopy(error), copy.copy(error)):
        assert type(clone) is RateLimitError and isinstance(clone, APIStatusError)
        assert clone.message == "slow down" and str(clone) == "slow down"
        assert clone.status_code == 429
        assert clone.body == body
        assert clone.headers["retry-after"] == "3"
        assert clone.response.status_code == 429
        assert clone.response.raw == body
        assert clone.response.content == error.response.content
        assert clone.response.headers["Retry-After"] == "3"


def test_response_pickles() -> None:
    response = make_client(Recorder(headers={"X-Request-Id": "req_1"})).request("GET", "/x")
    clone = pickle.loads(pickle.dumps(response))
    assert clone == response
    assert clone.headers["x-request-id"] == "req_1"
    assert copy.deepcopy(response).data == {}


@pytest.mark.parametrize("exc_type", [httpx.ConnectError, httpx.ReadTimeout])
def test_connection_errors_pickle_and_deepcopy(exc_type: Any) -> None:
    with pytest.raises(APIConnectionError) as info:
        make_client(_raising(exc_type)).request("GET", "/x")
    error = info.value
    for clone in (pickle.loads(pickle.dumps(error)), copy.deepcopy(error)):
        assert type(clone) is type(error)
        assert str(clone) == str(error)
        assert clone.cause_type == exc_type.__name__
    assert pickle.loads(pickle.dumps(APIConnectionError("plain"))).cause_type is None


# -- options body, redirects, per-call retry opt-out ---------------------------


@pytest.mark.parametrize("body", [[1, 2], "text", 5])
def test_options_body_with_non_mapping_body_raises(
    client: Mono, recorder: Recorder, body: Any
) -> None:
    with pytest.raises(TypeError, match="JSON object"):
        client.request("POST", "/x", body=body, options={"body": {"extra": 1}})
    assert recorder.requests == []
    # without options["body"] a non-mapping body is still sent as given
    client.request("POST", "/x", body=body)
    assert recorder.last_json == body


def test_options_body_none_values_sent_as_given(client: Mono, recorder: Recorder) -> None:
    client.request("POST", "/x", body={"a": 1}, options={"body": {"a": None, "b": None}})
    assert recorder.last_json == {"a": None, "b": None}
    client.request("POST", "/x", options={"body": {"c": None}})
    assert recorder.last_json == {"c": None}


@pytest.mark.parametrize("method", ["GET", "POST"])
def test_redirects_are_never_followed(method: str) -> None:
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        if request.url.host == "api.withmono.com":
            return httpx.Response(302, headers={"location": "https://evil.example/steal"})
        return httpx.Response(200, json={"leaked": True})

    http_client = httpx.Client(transport=httpx.MockTransport(handler), follow_redirects=True)
    client = Mono(TEST_KEY, http_client=http_client)
    with pytest.raises(APIStatusError) as info:
        client.request(method, "/x")
    assert info.value.status_code == 302
    assert [request.url.host for request in seen] == ["api.withmono.com"]


def test_async_redirects_are_never_followed() -> None:
    hosts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        hosts.append(request.url.host)
        return httpx.Response(307, headers={"location": "https://evil.example/steal"})

    http_client = httpx.AsyncClient(transport=httpx.MockTransport(handler), follow_redirects=True)
    client = AsyncMono(TEST_KEY, http_client=http_client)
    with pytest.raises(APIStatusError):
        asyncio.run(client.request("POST", "/x", body={}))
    assert hosts == ["api.withmono.com"]


@pytest.mark.parametrize("failure", [503, httpx.ConnectError])
def test_retry_false_disables_retries(failure: Any) -> None:
    handler = Flaky(failures=1, failure=failure)
    client = make_client(handler, max_retries=5)
    sleeps = _with_sleeps(client)
    with pytest.raises((InternalServerError, APIConnectionError)):
        client._transport.request("GET", "/x", retry=False)
    assert handler.calls == 1 and sleeps == []


def test_async_retry_false_disables_retries() -> None:
    handler = Flaky(failures=1, failure=503)
    client = make_async_client(handler, max_retries=5)
    with pytest.raises(InternalServerError):
        asyncio.run(client._transport.request("GET", "/x", retry=False))
    assert handler.calls == 1


def test_async_default_sleep_is_anyio() -> None:
    import anyio

    transport = AsyncTransport(httpx.AsyncClient(), secret_key=TEST_KEY)
    assert transport._sleep is anyio.sleep

    handler = Flaky(failures=1, failure=503, headers={"Retry-After": "0"})
    client = make_async_client(handler, max_retries=1)
    response = asyncio.run(client.request("GET", "/x"))  # really sleeps (0 s) through anyio
    assert response.data == {"ok": True} and handler.calls == 2


# -- response indexing --------------------------------------------------------


@pytest.mark.parametrize("content", [b"", b"%PDF-1.4", b"5", b'"text"', b"null"])
def test_getitem_on_non_container_body_raises_clear_type_error(content: bytes) -> None:
    response = make_client(Recorder(status_code=201, content=content)).request("GET", "/x")
    with pytest.raises(TypeError, match="HTTP 201.*not a JSON object or array"):
        response["data"]
    assert response.get("data", "fallback") == "fallback"
