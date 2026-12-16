from __future__ import annotations

import asyncio
from typing import Any

import httpx
import pytest

import mono
from mono import AsyncMono, MissingSecretKeyError, Mono, MonoResponse
from tests.conftest import TEST_KEY, Recorder, make_async_client, make_client


@pytest.fixture(autouse=True)
def _no_env_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("MONO_SEC_KEY", raising=False)


def test_public_exports() -> None:
    for name in mono.__all__:
        assert hasattr(mono, name)
    assert mono.__version__ == "0.1.0"


def test_default_headers(client: Mono, recorder: Recorder) -> None:
    client.request("GET", "/v3/institutions")
    headers = recorder.last.headers
    assert headers["mono-sec-key"] == TEST_KEY
    assert headers["user-agent"] == f"mono-python/{mono.__version__}"
    assert headers["accept"] == "application/json"


def test_client_default_headers(recorder: Recorder) -> None:
    client = make_client(recorder, default_headers={"X-App": "demo"})
    client.request("GET", "/x")
    assert recorder.last.headers["x-app"] == "demo"
    assert recorder.last.headers["mono-sec-key"] == TEST_KEY


def test_explicit_key_wins_over_env(monkeypatch: pytest.MonkeyPatch, recorder: Recorder) -> None:
    monkeypatch.setenv("MONO_SEC_KEY", "env_key")
    make_client(recorder).request("GET", "/x")
    assert recorder.last.headers["mono-sec-key"] == TEST_KEY


def test_key_from_env(monkeypatch: pytest.MonkeyPatch, recorder: Recorder) -> None:
    monkeypatch.setenv("MONO_SEC_KEY", "env_key")
    client = Mono(http_client=httpx.Client(transport=httpx.MockTransport(recorder)))
    client.request("GET", "/x")
    assert recorder.last.headers["mono-sec-key"] == "env_key"


def test_missing_key() -> None:
    with pytest.raises(MissingSecretKeyError):
        Mono()
    with pytest.raises(MissingSecretKeyError):
        AsyncMono("")


def test_default_base_url(client: Mono, recorder: Recorder) -> None:
    client.request("GET", "/v3/institutions")
    assert str(recorder.last.url) == "https://api.withmono.com/v3/institutions"


def test_base_url_override(recorder: Recorder) -> None:
    client = make_client(recorder, base_url="http://localhost:8080/mock/")
    client.request("GET", "/v3/institutions")
    assert str(recorder.last.url) == "http://localhost:8080/mock/v3/institutions"


def test_timeout_wiring(recorder: Recorder) -> None:
    client = make_client(recorder, timeout=7.5)
    client.request("GET", "/x")
    assert recorder.last.extensions["timeout"]["read"] == 7.5
    client.request("GET", "/x", options={"timeout": 1.25})
    assert recorder.last.extensions["timeout"]["read"] == 1.25

    client = make_client(recorder, timeout=httpx.Timeout(10.0, connect=2.0))
    client.request("GET", "/x")
    assert recorder.last.extensions["timeout"]["connect"] == 2.0
    assert recorder.last.extensions["timeout"]["read"] == 10.0


def test_default_timeout_with_owned_client() -> None:
    with Mono(TEST_KEY) as client:
        assert client._transport.timeout == 30.0
        kwargs = client._transport._build_request(
            "GET", "/x", query=None, body=None, headers=None, files=None, data=None, options=None
        )
        assert kwargs["timeout"] == 30.0
        assert "timeout" not in repr(client)


def test_injected_client_keeps_its_own_timeout(recorder: Recorder) -> None:
    http_client = httpx.Client(transport=httpx.MockTransport(recorder), timeout=12.0)
    client = Mono(TEST_KEY, http_client=http_client)
    client.request("GET", "/x")
    assert recorder.last.extensions["timeout"]["read"] == 12.0
    # a per-call timeout still overrides it, and None falls back to it
    client.request("GET", "/x", options={"timeout": 1.5})
    assert recorder.last.extensions["timeout"]["read"] == 1.5
    client.request("GET", "/x", options={"timeout": None})  # type: ignore[typeddict-item]
    assert recorder.last.extensions["timeout"]["read"] == 12.0


def test_explicit_timeout_wins_over_injected_client(recorder: Recorder) -> None:
    http_client = httpx.Client(transport=httpx.MockTransport(recorder), timeout=12.0)
    client = Mono(TEST_KEY, http_client=http_client, timeout=3.0)
    client.request("GET", "/x")
    assert recorder.last.extensions["timeout"]["read"] == 3.0

    client = Mono(TEST_KEY, http_client=http_client, timeout=None)
    client.request("GET", "/x")
    assert recorder.last.extensions["timeout"]["read"] is None


def test_options_timeout_none_falls_back_to_client_timeout(recorder: Recorder) -> None:
    client = make_client(recorder, timeout=7.5)
    client.request("GET", "/x", options={"timeout": None})  # type: ignore[typeddict-item]
    assert recorder.last.extensions["timeout"]["read"] == 7.5


def test_async_timeout_semantics(recorder: Recorder) -> None:
    async def run() -> None:
        http_client = httpx.AsyncClient(transport=httpx.MockTransport(recorder), timeout=12.0)
        await AsyncMono(TEST_KEY, http_client=http_client).request("GET", "/x")
        assert recorder.last.extensions["timeout"]["read"] == 12.0
        await AsyncMono(TEST_KEY, http_client=http_client, timeout=3.0).request("GET", "/x")
        assert recorder.last.extensions["timeout"]["read"] == 3.0
        async with AsyncMono(TEST_KEY) as owned:
            assert owned._transport.timeout == 30.0

    asyncio.run(run())


def test_injected_client_not_closed(recorder: Recorder) -> None:
    http_client = httpx.Client(transport=httpx.MockTransport(recorder))
    with Mono(TEST_KEY, http_client=http_client) as client:
        client.request("GET", "/x")
    assert not http_client.is_closed
    http_client.close()


def test_owned_client_closed() -> None:
    client = Mono(TEST_KEY)
    owned = client._http_client
    assert not owned.is_closed
    client.close()
    assert owned.is_closed

    with Mono(TEST_KEY) as client:
        owned = client._http_client
    assert owned.is_closed


def test_repr_hides_key(client: Mono, async_client: AsyncMono) -> None:
    assert repr(client) == "Mono(base_url='https://api.withmono.com')"
    assert repr(async_client) == "AsyncMono(base_url='https://api.withmono.com')"
    for obj in (client, async_client, client.misc, client._transport):
        assert TEST_KEY not in repr(obj)
        assert TEST_KEY not in str(obj)


def test_negative_max_retries_rejected(recorder: Recorder) -> None:
    with pytest.raises(ValueError):
        make_client(recorder, max_retries=-1)


def test_request_returns_mono_response(recorder: Recorder) -> None:
    recorder.json = {
        "status": "successful",
        "message": "done",
        "timestamp": "2024-01-01T00:00:00Z",
        "data": {"id": "abc"},
        "meta": {"total": 1},
    }
    response = make_client(recorder).request("GET", "/x")
    assert isinstance(response, MonoResponse)
    assert response.status_code == 200
    assert response.status == "successful"
    assert response.message == "done"
    assert response.timestamp == "2024-01-01T00:00:00Z"
    assert response.data == {"id": "abc"}
    assert response.meta == {"total": 1}
    assert response["data"]["id"] == "abc"
    assert response.get("missing", 3) == 3
    assert response.raw == recorder.json
    assert response.content


def test_async_client_parity(recorder: Recorder) -> None:
    async def run() -> MonoResponse:
        async with make_async_client(recorder, default_headers={"X-App": "demo"}) as client:
            return await client.request(
                "POST", "/v1/thing", query={"a": True, "b": None}, body={"k": 1}
            )

    response = asyncio.run(run())
    assert response.data == {}
    assert recorder.last.method == "POST"
    assert recorder.last.headers["mono-sec-key"] == TEST_KEY
    assert recorder.last.headers["x-app"] == "demo"
    assert recorder.last_query == {"a": "true"}
    assert recorder.last_json == {"k": 1}


def test_async_client_ownership(recorder: Recorder) -> None:
    async def run() -> None:
        injected = httpx.AsyncClient(transport=httpx.MockTransport(recorder))
        async with AsyncMono(TEST_KEY, http_client=injected) as client:
            await client.request("GET", "/x")
        assert not injected.is_closed
        await injected.aclose()

        client = AsyncMono(TEST_KEY)
        owned = client._http_client
        await client.aclose()
        assert owned.is_closed

    asyncio.run(run())


# -- secret key validation ----------------------------------------------------


def test_secret_key_is_stripped(recorder: Recorder) -> None:
    http_client = httpx.Client(transport=httpx.MockTransport(recorder))
    Mono(f"  {TEST_KEY}\n", http_client=http_client).request("GET", "/x")
    assert recorder.last.headers["mono-sec-key"] == TEST_KEY

    async def run() -> None:
        async_http = httpx.AsyncClient(transport=httpx.MockTransport(recorder))
        await AsyncMono(f"\t{TEST_KEY} ", http_client=async_http).request("GET", "/x")

    asyncio.run(run())
    assert recorder.last.headers["mono-sec-key"] == TEST_KEY


def test_env_secret_key_is_stripped(monkeypatch: pytest.MonkeyPatch, recorder: Recorder) -> None:
    monkeypatch.setenv("MONO_SEC_KEY", f"{TEST_KEY}\r\n")
    http_client = httpx.Client(transport=httpx.MockTransport(recorder))
    Mono(http_client=http_client).request("GET", "/x")
    assert recorder.last.headers["mono-sec-key"] == TEST_KEY


@pytest.mark.parametrize("cls", [Mono, AsyncMono])
@pytest.mark.parametrize("blank", ["", "   ", "\n", "\t \r\n"])
def test_blank_secret_key_is_missing(cls: Any, blank: str, monkeypatch: pytest.MonkeyPatch) -> None:
    with pytest.raises(MissingSecretKeyError):
        cls(blank)
    monkeypatch.setenv("MONO_SEC_KEY", blank)
    with pytest.raises(MissingSecretKeyError):
        cls()


@pytest.mark.parametrize("cls", [Mono, AsyncMono])
@pytest.mark.parametrize(
    "bad",
    ["sk_live\nsecretpart", "sk_live\x00secretpart", "sk_live\x7fsecretpart", "sk_sécretpart"],
)
def test_malformed_secret_key_rejected_without_echo(
    cls: Any, bad: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    with pytest.raises(ValueError) as info:
        cls(bad)
    assert not isinstance(info.value, MissingSecretKeyError)
    for text in (str(info.value), repr(info.value)):
        assert "secretpart" not in text and "sk_" not in text
    if "\x00" in bad:  # the OS refuses NUL in an environment variable
        return
    monkeypatch.setenv("MONO_SEC_KEY", bad)
    with pytest.raises(ValueError) as info:
        cls()
    assert "secretpart" not in str(info.value)


# -- constructor failures do not leak an owned client -------------------------


@pytest.mark.parametrize(
    ("cls", "http_cls"), [(Mono, httpx.Client), (AsyncMono, httpx.AsyncClient)]
)
def test_invalid_max_retries_creates_no_http_client(
    cls: Any, http_cls: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    created: list[Any] = []
    original = http_cls.__init__

    def tracking_init(self: Any, *args: Any, **kwargs: Any) -> None:
        created.append(self)
        original(self, *args, **kwargs)

    monkeypatch.setattr(http_cls, "__init__", tracking_init)
    with pytest.raises(ValueError, match="max_retries"):
        cls(TEST_KEY, max_retries=-1)
    assert created == []
