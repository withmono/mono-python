from __future__ import annotations

import asyncio
import json as jsonlib
from typing import Any

import pytest

from mono import AsyncMono, Mono, MonoResponse
from mono.resources.whatsapp_payments import WhatsAppPayments
from tests.conftest import TEST_KEY, Recorder

SCHEDULE = {
    "period": "day",
    "interval": 11,
    "start_date": "2025-07-27T14:13:08.014Z",
    "end_date": "2025-08-25T14:13:08.014Z",
}
BENEFICIARY = {"name": "MARY JANE", "nip_code": "000013", "account_number": "0123456789"}


@pytest.fixture
def owo(client: Mono) -> WhatsAppPayments[MonoResponse]:
    return WhatsAppPayments(client._transport)


def check(
    recorder: Recorder, method: str, url_path: str, query: Any = None, json: Any = None
) -> None:
    request = recorder.last
    assert request.method == method
    assert request.url.host == "api.withmono.com"
    assert request.url.raw_path.decode().split("?")[0] == url_path
    assert recorder.last_query == (query or {})
    assert recorder.last_json == json
    if json is None:
        assert request.content == b""
    else:
        assert request.headers["content-type"] == "application/json"
    assert request.headers["mono-sec-key"] == TEST_KEY


def test_check_user_status(owo: WhatsAppPayments[MonoResponse], recorder: Recorder) -> None:
    recorder.json = {"status": "successful", "data": {"exists": True, "status": "active"}}
    response = owo.check_user_status(phone="2349136923755")
    check(recorder, "GET", "/owo/v1/users/status", query={"phone": "2349136923755"})
    assert response.data == {"exists": True, "status": "active"}


def test_check_user_status_requires_phone(owo: WhatsAppPayments[MonoResponse]) -> None:
    with pytest.raises(TypeError):
        owo.check_user_status()  # type: ignore[call-arg]


def test_link(owo: WhatsAppPayments[MonoResponse], recorder: Recorder) -> None:
    fund_request = {
        "reference": "ABCDEFabcdef123456",
        "description": "Weekly savings top-up",
        "amount": 1000000,
        "currency": "NGN",
        "type": "recurring",
        "schedule": {"period": "week", "interval": 1, "start_date": "2026-01-01"},
    }
    owo.link(
        phone="2349136923755",
        bvn="12345678901",
        fund_beneficiary=BENEFICIARY,
        fund_request=fund_request,
    )
    check(
        recorder,
        "POST",
        "/owo/v1/beneficiaries/link",
        json={
            "phone": "2349136923755",
            "bvn": "12345678901",
            "fund_beneficiary": BENEFICIARY,
            "fund_request": fund_request,
        },
    )


def test_link_optionals_omitted(owo: WhatsAppPayments[MonoResponse], recorder: Recorder) -> None:
    owo.link(phone="2349136923755", fund_beneficiary=BENEFICIARY)
    check(
        recorder,
        "POST",
        "/owo/v1/beneficiaries/link",
        json={"phone": "2349136923755", "fund_beneficiary": BENEFICIARY},
    )


def test_unlink(owo: WhatsAppPayments[MonoResponse], recorder: Recorder) -> None:
    recorder.json = {"status": "processing", "message": "Beneficiary unlinking initiated"}
    response = owo.unlink(id="ben_b0TSrl7gucHg")
    check(recorder, "POST", "/owo/v1/beneficiaries/unlink", json={"id": "ben_b0TSrl7gucHg"})
    assert response.status == "processing"


def test_get_beneficiary(owo: WhatsAppPayments[MonoResponse], recorder: Recorder) -> None:
    owo.get_beneficiary("ben_TYxCAKx5U6sR")
    check(recorder, "GET", "/owo/v1/beneficiaries/ben_TYxCAKx5U6sR")


def test_get_beneficiary_quotes_path(
    owo: WhatsAppPayments[MonoResponse], recorder: Recorder
) -> None:
    owo.get_beneficiary(beneficiary_id="ben/1 ?")
    check(recorder, "GET", "/owo/v1/beneficiaries/ben%2F1%20%3F")


def test_get_all_beneficiaries(owo: WhatsAppPayments[MonoResponse], recorder: Recorder) -> None:
    owo.get_all_beneficiaries(phone="2348087426765", limit=15, offset=30)
    check(
        recorder,
        "GET",
        "/owo/v1/beneficiaries",
        query={"phone": "2348087426765", "limit": "15", "offset": "30"},
    )


def test_get_all_beneficiaries_no_params(
    owo: WhatsAppPayments[MonoResponse], recorder: Recorder
) -> None:
    owo.get_all_beneficiaries(options={"query": {"offset": 15}, "headers": {"x-a": "1"}})
    check(recorder, "GET", "/owo/v1/beneficiaries", query={"offset": "15"})
    assert recorder.last.headers["x-a"] == "1"


def test_all_fund_requests(owo: WhatsAppPayments[MonoResponse], recorder: Recorder) -> None:
    owo.all_fund_requests(limit=3, phone="2349136923755", offset=6)
    check(
        recorder,
        "GET",
        "/owo/v1/fund-requests",
        query={"limit": "3", "phone": "2349136923755", "offset": "6"},
    )


def test_all_fund_requests_no_params(
    owo: WhatsAppPayments[MonoResponse], recorder: Recorder
) -> None:
    owo.all_fund_requests()
    check(recorder, "GET", "/owo/v1/fund-requests")


def test_get_funding_request_by_id(owo: WhatsAppPayments[MonoResponse], recorder: Recorder) -> None:
    owo.get_funding_request_by_id("frq_VJq1KstpUSUC")
    check(recorder, "GET", "/owo/v1/fund-requests/frq_VJq1KstpUSUC")


def test_get_funding_request_by_id_quotes_path(
    owo: WhatsAppPayments[MonoResponse], recorder: Recorder
) -> None:
    owo.get_funding_request_by_id(fund_request_id="frq/1#x")
    check(recorder, "GET", "/owo/v1/fund-requests/frq%2F1%23x")


def test_initiate_one_time_fund_request(
    owo: WhatsAppPayments[MonoResponse], recorder: Recorder
) -> None:
    owo.initiate_one_time_fund_request(
        phone="2349136923755",
        reference="ghcxtrrgxcji",
        description="Single Fund Request",
        amount=20000,
        currency="NGN",
    )
    check(
        recorder,
        "POST",
        "/owo/v1/fund-requests",
        json={
            "phone": "2349136923755",
            "reference": "ghcxtrrgxcji",
            "type": "onetime",
            "description": "Single Fund Request",
            "amount": 20000,
            "currency": "NGN",
        },
    )


def test_fund_requests_require_description(
    owo: WhatsAppPayments[MonoResponse], recorder: Recorder
) -> None:
    with pytest.raises(TypeError, match="description"):
        owo.initiate_one_time_fund_request(  # type: ignore[call-arg]
            phone="234", reference="ref00001", amount=1, currency="NGN"
        )
    with pytest.raises(TypeError, match="description"):
        owo.initiate_recurring_fund_request(  # type: ignore[call-arg]
            phone="234", reference="ref00002", amount=1, currency="NGN", schedule=SCHEDULE
        )
    assert recorder.requests == []


def test_initiate_recurring_fund_request(
    owo: WhatsAppPayments[MonoResponse], recorder: Recorder
) -> None:
    owo.initiate_recurring_fund_request(
        phone="2349136923755",
        reference="nlEhET3XhI9A",
        description="Weekly savings top-up",
        amount=67877,
        currency="NGN",
        schedule=SCHEDULE,
    )
    check(
        recorder,
        "POST",
        "/owo/v1/fund-requests",
        json={
            "phone": "2349136923755",
            "reference": "nlEhET3XhI9A",
            "type": "recurring",
            "description": "Weekly savings top-up",
            "amount": 67877,
            "currency": "NGN",
            "schedule": SCHEDULE,
        },
    )


def test_initiate_recurring_fund_request_description_omitted(
    owo: WhatsAppPayments[MonoResponse], recorder: Recorder
) -> None:
    schedule = {"period": "month", "interval": 2, "start_date": "2026-01-01"}
    owo.initiate_recurring_fund_request(
        phone="2349136923755",
        reference="nlEhET3XhI9A",
        description="Weekly savings top-up",
        amount=67877,
        currency="NGN",
        schedule=schedule,
    )
    assert recorder.last_json == {
        "phone": "2349136923755",
        "reference": "nlEhET3XhI9A",
        "type": "recurring",
        "description": "Weekly savings top-up",
        "amount": 67877,
        "currency": "NGN",
        "schedule": schedule,
    }


def test_fund_request_types_are_distinct(
    owo: WhatsAppPayments[MonoResponse], recorder: Recorder
) -> None:
    owo.initiate_one_time_fund_request(
        phone="234", reference="ref00001", description="Rent", amount=1, currency="NGN"
    )
    owo.initiate_recurring_fund_request(
        phone="234",
        reference="ref00002",
        description="Rent",
        amount=1,
        currency="NGN",
        schedule=SCHEDULE,
    )
    bodies = [jsonlib.loads(r.content) for r in recorder.requests]
    assert [b["type"] for b in bodies] == ["onetime", "recurring"]
    assert "schedule" not in bodies[0]
    assert {r.url.path for r in recorder.requests} == {"/owo/v1/fund-requests"}


def test_all_fund_request_payments(owo: WhatsAppPayments[MonoResponse], recorder: Recorder) -> None:
    owo.all_fund_request_payments("frq_cC2qG3bGLjit")
    check(recorder, "GET", "/owo/v1/fund-requests/frq_cC2qG3bGLjit/payments")


def test_all_fund_request_payments_pagination(
    owo: WhatsAppPayments[MonoResponse], recorder: Recorder
) -> None:
    owo.all_fund_request_payments("frq_cC2qG3bGLjit", limit=20, offset=40)
    check(
        recorder,
        "GET",
        "/owo/v1/fund-requests/frq_cC2qG3bGLjit/payments",
        query={"limit": "20", "offset": "40"},
    )


def test_all_fund_request_payments_quotes_path_and_options(
    owo: WhatsAppPayments[MonoResponse], recorder: Recorder
) -> None:
    owo.all_fund_request_payments(fund_request_id="frq/1", options={"query": {"limit": 5}})
    check(recorder, "GET", "/owo/v1/fund-requests/frq%2F1/payments", query={"limit": "5"})


def test_get_a_specific_payment_detail(
    owo: WhatsAppPayments[MonoResponse], recorder: Recorder
) -> None:
    owo.get_a_specific_payment_detail("frq_SlX61VRsrLP9", "tx_nXSbkwOXixNp")
    check(recorder, "GET", "/owo/v1/fund-requests/frq_SlX61VRsrLP9/payments/tx_nXSbkwOXixNp")


def test_get_a_specific_payment_detail_quotes_path(
    owo: WhatsAppPayments[MonoResponse], recorder: Recorder
) -> None:
    owo.get_a_specific_payment_detail(fund_request_id="frq/1", payment_id="tx 2")
    check(recorder, "GET", "/owo/v1/fund-requests/frq%2F1/payments/tx%202")


def test_empty_path_segment_rejected(owo: WhatsAppPayments[MonoResponse]) -> None:
    with pytest.raises(ValueError):
        owo.get_beneficiary("")


def test_async_whatsapp_payments(async_client: AsyncMono, recorder: Recorder) -> None:
    async def run() -> None:
        owo = WhatsAppPayments(async_client._transport)
        response = await owo.check_user_status(phone="2349136923755")
        assert response.status == "successful"
        await owo.unlink(id="ben_1")
        await owo.get_a_specific_payment_detail("frq_1", "tx_1")

    asyncio.run(run())
    assert [r.method for r in recorder.requests] == ["GET", "POST", "GET"]
    assert [r.url.path for r in recorder.requests] == [
        "/owo/v1/users/status",
        "/owo/v1/beneficiaries/unlink",
        "/owo/v1/fund-requests/frq_1/payments/tx_1",
    ]
    assert recorder.requests[0].url.params["phone"] == "2349136923755"
    assert recorder.last.headers["mono-sec-key"] == TEST_KEY
