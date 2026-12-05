from __future__ import annotations

import asyncio

import pytest

from mono import AsyncMono, Mono, MonoResponse
from mono.resources.lookup import Bvn, Cac, Lookup, Phone, Watchlist
from tests.conftest import Recorder, make_client


@pytest.fixture
def lookup(client: Mono) -> Lookup[MonoResponse]:
    return Lookup(client._transport)


def test_sub_resources(lookup: Lookup[MonoResponse]) -> None:
    assert isinstance(lookup.bvn, Bvn)
    assert isinstance(lookup.cac, Cac)
    assert isinstance(lookup.phone, Phone)
    assert isinstance(lookup.watchlist, Watchlist)
    assert lookup.bvn._transport is lookup._transport


def test_account_number_lookup(lookup: Lookup[MonoResponse], recorder: Recorder) -> None:
    lookup.account_number_lookup(nip_code="000015", account_number="0123456789")
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v3/lookup/account-number"
    assert recorder.last_query == {}
    assert recorder.last_json == {"nip_code": "000015", "account_number": "0123456789"}
    assert "x-session-id" not in recorder.last.headers


def test_house_address_verification(lookup: Lookup[MonoResponse], recorder: Recorder) -> None:
    lookup.house_address_verification(meter_number="123", address="1 Road", disco_code="IKEJA")
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v3/lookup/address"
    assert recorder.last_query == {}
    assert recorder.last_json == {
        "meter_number": "123",
        "address": "1 Road",
        "disco_code": "IKEJA",
    }


def test_banks_listing_nip(lookup: Lookup[MonoResponse], recorder: Recorder) -> None:
    lookup.banks_listing_nip()
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == "/v3/lookup/banks"
    assert recorder.last_query == {}
    assert recorder.last.content == b""


def test_credit_history(lookup: Lookup[MonoResponse], recorder: Recorder) -> None:
    lookup.credit_history("xds", bvn="22400000012")
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v3/lookup/credit-history/xds"
    assert recorder.last_query == {}
    assert recorder.last_json == {"bvn": "22400000012"}


def test_credit_history_provider_quoted(lookup: Lookup[MonoResponse], recorder: Recorder) -> None:
    lookup.credit_history(provider="a/b c", bvn="1")
    assert recorder.last.url.raw_path == b"/v3/lookup/credit-history/a%2Fb%20c"


def test_credit_history_empty_provider(lookup: Lookup[MonoResponse], recorder: Recorder) -> None:
    with pytest.raises(ValueError):
        lookup.credit_history("", bvn="1")
    assert recorder.requests == []


def test_drivers_license_lookup(lookup: Lookup[MonoResponse], recorder: Recorder) -> None:
    lookup.drivers_license_lookup(
        license_number="AAD23208212298",
        date_of_birth="2020-06-01",
        first_name="Samuel",
        last_name="Olamide",
    )
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v3/lookup/driver_license"
    assert recorder.last_query == {}
    assert recorder.last_json == {
        "license_number": "AAD23208212298",
        "date_of_birth": "2020-06-01",
        "first_name": "Samuel",
        "last_name": "Olamide",
    }


def test_international_passport_lookup(lookup: Lookup[MonoResponse], recorder: Recorder) -> None:
    lookup.international_passport_lookup(
        passport_number="B50500882", last_name="Hassan", date_of_birth="1996-05-06"
    )
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v3/lookup/passport"
    assert recorder.last_query == {}
    assert recorder.last_json == {
        "passport_number": "B50500882",
        "last_name": "Hassan",
        "date_of_birth": "1996-05-06",
    }


def test_mashup_lookup(lookup: Lookup[MonoResponse], recorder: Recorder) -> None:
    lookup.mashup_lookup(nin="12345678901", bvn="10987654321", date_of_birth="1960-10-01")
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v3/lookup/mashup"
    assert recorder.last_query == {}
    assert recorder.last_json == {
        "nin": "12345678901",
        "bvn": "10987654321",
        "date_of_birth": "1960-10-01",
    }


def test_nin_lookup(lookup: Lookup[MonoResponse], recorder: Recorder) -> None:
    lookup.nin_lookup(nin="09876543212", date_of_birth="1990-01-01", output="pdf")
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v3/lookup/nin"
    assert recorder.last_query == {"output": "pdf"}
    assert recorder.last_json == {"nin": "09876543212", "date_of_birth": "1990-01-01"}


def test_nin_lookup_optionals_omitted(lookup: Lookup[MonoResponse], recorder: Recorder) -> None:
    lookup.nin_lookup(nin="09876543212")
    assert recorder.last_query == {}
    assert recorder.last_json == {"nin": "09876543212"}


def test_poll_nin_job(lookup: Lookup[MonoResponse], recorder: Recorder) -> None:
    lookup.poll_nin_job("5")
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == "/v3/lookup/nin/5/job"
    assert recorder.last_query == {}
    assert recorder.last.content == b""


def test_poll_nin_job_quoted(lookup: Lookup[MonoResponse], recorder: Recorder) -> None:
    lookup.poll_nin_job(job_id="a/b")
    assert recorder.last.url.raw_path == b"/v3/lookup/nin/a%2Fb/job"


def test_tin_lookup(lookup: Lookup[MonoResponse], recorder: Recorder) -> None:
    lookup.tin_lookup(number="12345075-0001", channel="TIN")
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v3/lookup/tin"
    assert recorder.last_query == {}
    assert recorder.last_json == {"number": "12345075-0001", "channel": "TIN"}


def test_lookup_options_merge(lookup: Lookup[MonoResponse], recorder: Recorder) -> None:
    lookup.tin_lookup(
        number="1",
        channel="TIN",
        options={"body": {"extra": True}, "query": {"q": "1"}, "headers": {"x-a": "b"}},
    )
    assert recorder.last_json == {"number": "1", "channel": "TIN", "extra": True}
    assert recorder.last_query == {"q": "1"}
    assert recorder.last.headers["x-a"] == "b"


def test_async_lookup(async_client: AsyncMono, recorder: Recorder) -> None:
    lookup = Lookup(async_client._transport)

    async def run() -> None:
        response = await lookup.credit_history("all", bvn="1")
        assert response.status == "successful"
        await lookup.banks_listing_nip()

    asyncio.run(run())
    assert [(r.method, r.url.path) for r in recorder.requests] == [
        ("POST", "/v3/lookup/credit-history/all"),
        ("GET", "/v3/lookup/banks"),
    ]


def test_response_data_passthrough() -> None:
    recorder = Recorder(json={"status": "successful", "data": {"banks": []}})
    lookup = Lookup(make_client(recorder)._transport)
    assert lookup.banks_listing_nip().data == {"banks": []}
