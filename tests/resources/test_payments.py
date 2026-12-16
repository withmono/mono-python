from __future__ import annotations

import asyncio
from typing import Any

import pytest

from mono import AsyncMono, InternalServerError, Mono
from mono.resources.payments import Payments
from tests.conftest import TEST_KEY, Recorder, make_client


@pytest.fixture
def payments(client: Mono) -> Payments[Any]:
    return Payments(client._transport)


def assert_auth(recorder: Recorder) -> None:
    assert recorder.last.headers["mono-sec-key"] == TEST_KEY
    assert recorder.last.headers["accept"] == "application/json"


def test_initiate_onetime_payment_minimal(payments: Payments[Any], recorder: Recorder) -> None:
    recorder.json = {"status": "successful", "data": {"id": "ODW2QV0WLIDG"}}
    response = payments.initiate_onetime_payment(
        amount=20000, description="Shipping fee", reference="testing10039819098"
    )
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v2/payments/initiate"
    assert recorder.last_query == {}
    assert recorder.last_json == {
        "amount": 20000,
        "type": "onetime-debit",
        "description": "Shipping fee",
        "reference": "testing10039819098",
    }
    assert recorder.last.headers["content-type"] == "application/json"
    assert_auth(recorder)
    assert response.data == {"id": "ODW2QV0WLIDG"}


def test_initiate_onetime_payment_full(payments: Payments[Any], recorder: Recorder) -> None:
    customer = {
        "email": "samuel@neem.com",
        "phone": "08122334455",
        "address": "home address",
        "identity": {"type": "bvn", "number": "22110033445"},
        "name": "Samuel Olamide",
    }
    institution = {"id": "5f2d08bf60b92e2888287704", "auth_method": "internet_banking"}
    split = {
        "type": "percentage",
        "fee_bearer": "business",
        "distribution": [{"account": "sub_1", "value": "0.5", "max": "1000"}],
    }
    payments.initiate_onetime_payment(
        amount=20000,
        description="testing",
        reference="testing10039819098",
        method="account",
        account="678f7bc977eb9afb06fff11f",
        customer=customer,
        institution=institution,
        redirect_url="https://mono.co",
        meta={},
        split=split,
    )
    assert recorder.last_json == {
        "amount": 20000,
        "type": "onetime-debit",
        "method": "account",
        "account": "678f7bc977eb9afb06fff11f",
        "description": "testing",
        "reference": "testing10039819098",
        "customer": customer,
        "institution": institution,
        "redirect_url": "https://mono.co",
        "meta": {},
        "split": split,
    }


def test_initiate_onetime_payment_amount_not_converted(
    payments: Payments[Any], recorder: Recorder
) -> None:
    payments.initiate_onetime_payment(amount=1, description="d", reference="r")
    assert recorder.last_json["amount"] == 1


def test_initiate_onetime_payment_not_retried(recorder: Recorder) -> None:
    failing = Recorder(status_code=503)
    payments: Payments[Any] = Payments(make_client(failing, max_retries=3)._transport)
    with pytest.raises(InternalServerError):
        payments.initiate_onetime_payment(amount=20000, description="d", reference="ref1234567")
    assert len(failing.requests) == 1


def test_verify_payment_status(payments: Payments[Any], recorder: Recorder) -> None:
    payments.verify_payment_status("ref03098")
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == "/v2/payments/verify/ref03098"
    assert recorder.last_query == {}
    assert recorder.last.content == b""
    assert_auth(recorder)


def test_verify_payment_status_quotes_reference(
    payments: Payments[Any], recorder: Recorder
) -> None:
    payments.verify_payment_status("a/b c?d")
    assert recorder.last.url.raw_path == b"/v2/payments/verify/a%2Fb%20c%3Fd"


def test_verify_payment_status_rejects_empty_reference(payments: Payments[Any]) -> None:
    with pytest.raises(ValueError):
        payments.verify_payment_status("")


def test_fetch_all_payments_no_params(payments: Payments[Any], recorder: Recorder) -> None:
    payments.fetch_all_payments()
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == "/v2/payments/transactions"
    assert recorder.last_query == {}
    assert recorder.last.content == b""
    assert_auth(recorder)


def test_fetch_all_payments_all_params(payments: Payments[Any], recorder: Recorder) -> None:
    payments.fetch_all_payments(
        limit=100,
        page=1,
        start="01-01-2022",
        end="10-01-2022",
        status="successful",
        account="acc_1",
        customer="cus_1",
    )
    assert recorder.last_query == {
        "limit": "100",
        "page": "1",
        "start": "01-01-2022",
        "end": "10-01-2022",
        "status": "successful",
        "account": "acc_1",
        "customer": "cus_1",
    }


def test_options_are_forwarded(payments: Payments[Any], recorder: Recorder) -> None:
    payments.fetch_all_payments(page=2, options={"query": {"x": "1"}, "headers": {"x-a": "b"}})
    assert recorder.last_query == {"page": "2", "x": "1"}
    assert recorder.last.headers["x-a"] == "b"


def test_async_payments(async_client: AsyncMono, recorder: Recorder) -> None:
    payments: Payments[Any] = Payments(async_client._transport)

    async def run() -> None:
        response = await payments.initiate_onetime_payment(
            amount=20000, description="d", reference="ref1234567"
        )
        assert response.status == "successful"
        await payments.verify_payment_status("ref1234567")
        await payments.fetch_all_payments(page=1)

    asyncio.run(run())
    assert [r.method for r in recorder.requests] == ["POST", "GET", "GET"]
    assert [r.url.path for r in recorder.requests] == [
        "/v2/payments/initiate",
        "/v2/payments/verify/ref1234567",
        "/v2/payments/transactions",
    ]
