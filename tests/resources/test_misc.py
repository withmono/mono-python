from __future__ import annotations

import asyncio

from mono import AsyncMono, Mono
from tests.conftest import Recorder


def test_bank_coverage(client: Mono, recorder: Recorder) -> None:
    recorder.json = {"status": "successful", "data": [{"institution": "GTBank"}]}
    response = client.misc.bank_coverage()
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == "/v3/institutions"
    assert recorder.last.content == b""
    assert response.data == [{"institution": "GTBank"}]


def test_bank_coverage_omits_filters_when_none(client: Mono, recorder: Recorder) -> None:
    client.misc.bank_coverage()
    assert recorder.last_query == {}


def test_bank_coverage_filters(client: Mono, recorder: Recorder) -> None:
    client.misc.bank_coverage(
        type="personal_banking", country="ng", scope="financial_data", auth_method="mobile_banking"
    )
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == "/v3/institutions"
    assert recorder.last_query == {
        "type": "personal_banking",
        "country": "ng",
        "scope": "financial_data",
        "auth_method": "mobile_banking",
    }
    assert recorder.last.content == b""


def test_bank_coverage_options(client: Mono, recorder: Recorder) -> None:
    client.misc.bank_coverage(options={"query": {"scope": "payments"}, "headers": {"x-a": "1"}})
    assert recorder.last_query == {"scope": "payments"}
    assert recorder.last.headers["x-a"] == "1"


def test_name_enquiry(client: Mono, recorder: Recorder) -> None:
    client.misc.name_enquiry(account_number="0123456789", bank_code="058")
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v1/misc/verify/account"
    assert recorder.last_query == {}
    assert recorder.last_json == {"account_number": "0123456789", "bank_code": "058"}


def test_name_enquiry_body_cleaned(client: Mono, recorder: Recorder) -> None:
    client.misc.name_enquiry(account_number="0123456789", bank_code=None)  # type: ignore[arg-type]
    assert recorder.last_json == {"account_number": "0123456789"}


def test_async_misc(async_client: AsyncMono, recorder: Recorder) -> None:
    async def run() -> None:
        response = await async_client.misc.name_enquiry(account_number="1", bank_code="2")
        assert response.status == "successful"
        await async_client.misc.bank_coverage()

    asyncio.run(run())
    assert [r.method for r in recorder.requests] == ["POST", "GET"]
    assert recorder.requests[0].url.path == "/v1/misc/verify/account"
