from __future__ import annotations

import asyncio
from typing import Any

import pytest

from mono import AsyncMono, Mono, MonoResponse
from mono.resources.lookup import Bvn, Lookup, Phone
from tests.conftest import Recorder


@pytest.fixture
def bvn(client: Mono) -> Bvn[MonoResponse]:
    return Lookup(client._transport).bvn


@pytest.fixture
def phone(client: Mono) -> Phone[MonoResponse]:
    return Lookup(client._transport).phone


# -- BVN ---------------------------------------------------------------------


def test_initiate_bvn_lookup(bvn: Bvn[MonoResponse], recorder: Recorder) -> None:
    bvn.initiate_bvn_lookup(bvn="12345678901", scope="bank_accounts")
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v3/lookup/bvn/initiate"
    assert recorder.last_query == {}
    assert recorder.last_json == {"bvn": "12345678901", "scope": "bank_accounts"}
    assert "x-session-id" not in recorder.last.headers


def test_initiate_bvn_lookup_scope_omitted(bvn: Bvn[MonoResponse], recorder: Recorder) -> None:
    bvn.initiate_bvn_lookup(bvn="12345678901")
    assert recorder.last_json == {"bvn": "12345678901"}


def test_verify_bvn_otp(bvn: Bvn[MonoResponse], recorder: Recorder) -> None:
    bvn.verify_bvn_otp(session_id="sess-1", method="alternate_phone", phone_number="0801")
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v3/lookup/bvn/verify"
    assert recorder.last_query == {}
    assert recorder.last_json == {"method": "alternate_phone", "phone_number": "0801"}
    assert recorder.last.headers["x-session-id"] == "sess-1"


needs_phone_number = pytest.mark.parametrize("method", ["phone", "phone_1", "alternate_phone"])


@needs_phone_number
@pytest.mark.parametrize("options", [None, {"query": {"phone_number": "0801"}}])
def test_verify_bvn_otp_needs_phone_number(
    bvn: Bvn[MonoResponse], recorder: Recorder, method: str, options: Any
) -> None:
    with pytest.raises(ValueError) as excinfo:
        bvn.verify_bvn_otp(session_id="sess-1", method=method, options=options)
    assert str(excinfo.value) == (
        f'verify_bvn_otp is missing phone_number (required when method is "{method}")'
    )
    assert recorder.requests == []


@needs_phone_number
def test_verify_bvn_otp_phone_number_given(
    bvn: Bvn[MonoResponse], recorder: Recorder, method: str
) -> None:
    bvn.verify_bvn_otp(session_id="sess-1", method=method, phone_number="0801")
    assert recorder.last_json == {"method": method, "phone_number": "0801"}
    bvn.verify_bvn_otp(
        session_id="sess-1", method=method, options={"body": {"phone_number": "0801"}}
    )
    assert recorder.last_json == {"method": method, "phone_number": "0801"}


# The valid methods are whatever initiate_bvn_lookup returned, so others are not checked.
@pytest.mark.parametrize("method", ["email", "Phone", "phone_2", "whatsapp"])
def test_verify_bvn_otp_other_methods_are_not_checked(
    bvn: Bvn[MonoResponse], recorder: Recorder, method: str
) -> None:
    bvn.verify_bvn_otp(session_id="sess-1", method=method)
    assert recorder.last_json == {"method": method}
    assert recorder.last.headers["x-session-id"] == "sess-1"


def test_verify_bvn_otp_phone_number_sent_with_other_methods(
    bvn: Bvn[MonoResponse], recorder: Recorder
) -> None:
    bvn.verify_bvn_otp(session_id="sess-1", method="email", phone_number="0801")
    assert recorder.last_json == {"method": "email", "phone_number": "0801"}


def test_fetch_bvn_details(bvn: Bvn[MonoResponse], recorder: Recorder) -> None:
    bvn.fetch_bvn_details(session_id="sess-1", otp="123456")
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v3/lookup/bvn/details"
    assert recorder.last_query == {}
    assert recorder.last_json == {"otp": "123456"}
    assert recorder.last.headers["x-session-id"] == "sess-1"


def test_fetch_bvn_details_direct(bvn: Bvn[MonoResponse], recorder: Recorder) -> None:
    bvn.fetch_bvn_details_direct(bvn="12345678901", body={"bvn": "old", "extra": 1})
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v3/lookup/bvn"
    assert recorder.last_query == {}
    assert recorder.last_json == {"bvn": "12345678901", "extra": 1}
    assert "x-session-id" not in recorder.last.headers


def test_fetch_bvn_details_direct_variants(bvn: Bvn[MonoResponse], recorder: Recorder) -> None:
    bvn.fetch_bvn_details_direct(bvn="1")
    assert recorder.last_json == {"bvn": "1"}
    bvn.fetch_bvn_details_direct(body={"anything": None})
    assert recorder.last_json == {"anything": None}
    bvn.fetch_bvn_details_direct()
    assert recorder.last.url.path == "/v3/lookup/bvn"
    assert recorder.last.content == b""


def test_async_bvn(async_client: AsyncMono, recorder: Recorder) -> None:
    bvn = Lookup(async_client._transport).bvn

    async def run() -> None:
        response = await bvn.initiate_bvn_lookup(bvn="1")
        assert response.status == "successful"
        await bvn.fetch_bvn_details(session_id="s", otp="2")

    asyncio.run(run())
    assert [r.url.path for r in recorder.requests] == [
        "/v3/lookup/bvn/initiate",
        "/v3/lookup/bvn/details",
    ]
    assert recorder.last.headers["x-session-id"] == "s"


@needs_phone_number
def test_async_verify_bvn_otp_raises_at_call_time(
    async_client: AsyncMono, recorder: Recorder, method: str
) -> None:
    bvn = Lookup(async_client._transport).bvn
    with pytest.raises(ValueError, match="is missing phone_number "):
        bvn.verify_bvn_otp(session_id="s", method=method)  # no await
    assert recorder.requests == []


# -- Phone -------------------------------------------------------------------


def test_initiate_phone_number_nin_lookup(phone: Phone[MonoResponse], recorder: Recorder) -> None:
    phone.initiate_phone_number_nin_lookup(phone_number="+2347012300000")
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v3/lookup/phone/initiate"
    assert recorder.last_query == {}
    assert recorder.last_json == {"phone_number": "+2347012300000"}
    assert "x-session-id" not in recorder.last.headers


def test_verify_phone_number_nin_otp(phone: Phone[MonoResponse], recorder: Recorder) -> None:
    phone.verify_phone_number_nin_otp(reference="ref-1", otp="449127")
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v3/lookup/phone/verify"
    assert recorder.last_query == {}
    assert recorder.last_json == {"reference": "ref-1", "otp": "449127"}
    assert "x-session-id" not in recorder.last.headers


def test_phone_number_nin_lookup(phone: Phone[MonoResponse], recorder: Recorder) -> None:
    phone.phone_number_nin_lookup(phone_number="07012300000")
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v3/lookup/phone"
    assert recorder.last_query == {}
    assert recorder.last_json == {"phone_number": "07012300000"}


def test_phone_number_nin_lookup_requires_phone_number(
    phone: Phone[MonoResponse], recorder: Recorder
) -> None:
    with pytest.raises(TypeError):
        phone.phone_number_nin_lookup()  # type: ignore[call-arg]
    assert recorder.requests == []


def test_async_phone(async_client: AsyncMono, recorder: Recorder) -> None:
    phone = Lookup(async_client._transport).phone

    async def run() -> None:
        await phone.initiate_phone_number_nin_lookup(phone_number="0701")
        response = await phone.verify_phone_number_nin_otp(reference="r", otp="1")
        assert response.status == "successful"

    asyncio.run(run())
    assert [r.url.path for r in recorder.requests] == [
        "/v3/lookup/phone/initiate",
        "/v3/lookup/phone/verify",
    ]
