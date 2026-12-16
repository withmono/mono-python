from __future__ import annotations

import json

import httpx
import pytest

from mono import Webhook, WebhookEvent, WebhookVerificationError

SECRET = "whsec_super_secret"
PAYLOAD = {"event": "mono.events.account_updated", "data": {"account": {"_id": "abc"}}}


def test_verify() -> None:
    webhook = Webhook(SECRET)
    assert webhook.verify({"mono-webhook-secret": SECRET})
    assert webhook.verify({"Mono-Webhook-Secret": SECRET})
    assert webhook.verify({"MONO-WEBHOOK-SECRET": SECRET, "content-type": "application/json"})
    assert webhook.verify(httpx.Headers({"Mono-Webhook-Secret": SECRET}))
    assert not webhook.verify({"mono-webhook-secret": "wrong"})
    assert not webhook.verify({"mono-webhook-secret": ""})
    assert not webhook.verify({"mono-webhook-secret": SECRET + "x"})
    assert not webhook.verify({})
    assert not webhook.verify({"mono-webhook-secret": "sécret"})


def test_empty_secret_rejected() -> None:
    with pytest.raises(ValueError):
        Webhook("")


@pytest.mark.parametrize("payload", [json.dumps(PAYLOAD), json.dumps(PAYLOAD).encode(), PAYLOAD])
def test_parse(payload: object) -> None:
    event = Webhook(SECRET).parse(payload, {"Mono-Webhook-Secret": SECRET})  # type: ignore[arg-type]
    assert isinstance(event, WebhookEvent)
    assert event.event == "mono.events.account_updated"
    assert event.data == {"account": {"_id": "abc"}}
    assert event.raw == PAYLOAD


def test_parse_is_defensive_about_shape() -> None:
    event = Webhook(SECRET).parse("[1, 2]", {"mono-webhook-secret": SECRET})
    assert event.event is None and event.data is None and event.raw == [1, 2]
    event = Webhook(SECRET).parse({"data": 1}, {"mono-webhook-secret": SECRET})
    assert event.event is None and event.data == 1


@pytest.mark.parametrize("headers", [{}, {"mono-webhook-secret": "wrong"}, {"other": SECRET}])
def test_parse_rejects_bad_secret(headers: dict[str, str]) -> None:
    with pytest.raises(WebhookVerificationError) as info:
        Webhook(SECRET).parse(json.dumps(PAYLOAD), headers)
    assert SECRET not in str(info.value)


def test_parse_rejects_invalid_json() -> None:
    with pytest.raises(WebhookVerificationError) as info:
        Webhook(SECRET).parse("{not json", {"mono-webhook-secret": SECRET})
    assert SECRET not in str(info.value)


def test_secret_not_in_repr() -> None:
    assert SECRET not in repr(Webhook(SECRET))


def test_verify_accepts_bytes_headers() -> None:
    webhook = Webhook(SECRET)
    secret = SECRET.encode()
    assert webhook.verify({b"mono-webhook-secret": secret})
    assert webhook.verify({b"Mono-Webhook-Secret": SECRET})
    assert webhook.verify({"mono-webhook-secret": secret})
    assert webhook.verify({"mono-webhook-secret": bytearray(secret)})
    assert not webhook.verify({b"mono-webhook-secret": b"wrong"})
    assert not webhook.verify({b"other": secret})
    assert not webhook.verify({b"mono-webhook-secret": b"\xff\xfe"})
    assert not webhook.verify({"mono-webhook-secret": 5})


def test_verify_accepts_header_pairs() -> None:
    webhook = Webhook(SECRET)
    asgi_headers = [
        (b"content-type", b"application/json"),
        (b"mono-webhook-secret", SECRET.encode()),
    ]
    assert webhook.verify(asgi_headers)
    assert webhook.verify(tuple(asgi_headers))
    assert webhook.verify(iter([("Mono-Webhook-Secret", SECRET)]))
    assert not webhook.verify([(b"mono-webhook-secret", b"wrong")])
    assert not webhook.verify([])
    assert not webhook.verify([("malformed",), "mono-webhook-secret"])  # type: ignore[list-item]
    event = webhook.parse(json.dumps(PAYLOAD).encode(), asgi_headers)
    assert event.event == "mono.events.account_updated"


def test_latin1_secret_matches_bytes_header() -> None:
    # A str header holding the latin-1 decoding of a UTF-8 secret is not the same secret.
    webhook = Webhook("sécret")
    assert webhook.verify({"mono-webhook-secret": "sécret"})
    assert not webhook.verify({b"mono-webhook-secret": "sécret".encode()})
