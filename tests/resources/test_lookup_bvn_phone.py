from __future__ import annotations

import asyncio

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


def test_verify_bvn_otp_phone_number_omitted(bvn: Bvn[MonoResponse], recorder: Recorder) -> None:
    bvn.verify_bvn_otp(session_id="sess-1", method="email")
    assert recorder.last_json == {"method": "email"}
    assert recorder.last.headers["x-session-id"] == "sess-1"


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
    phone.phone_number_nin_lookup(phone_number="0701", body={"extra": "x"})
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v3/lookup/phone"
    assert recorder.last_query == {}
    assert recorder.last_json == {"extra": "x", "phone_number": "0701"}


def test_phone_number_nin_lookup_variants(phone: Phone[MonoResponse], recorder: Recorder) -> None:
    phone.phone_number_nin_lookup(phone_number="0701")
    assert recorder.last_json == {"phone_number": "0701"}
    phone.phone_number_nin_lookup(body={"a": 1})
    assert recorder.last_json == {"a": 1}
    phone.phone_number_nin_lookup()
    assert recorder.last.content == b""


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
