from __future__ import annotations

import asyncio
from typing import Any

import pytest

from mono import AsyncMono, InternalServerError, Mono
from mono.resources.money_operations import MoneyOperations
from tests.conftest import TEST_KEY, Recorder, make_client


@pytest.fixture
def money(client: Mono) -> MoneyOperations[Any]:
    return MoneyOperations(client._transport)


def assert_auth(recorder: Recorder) -> None:
    assert recorder.last.headers["mono-sec-key"] == TEST_KEY
    assert recorder.last.headers["accept"] == "application/json"


def test_create_a_subaccount(money: MoneyOperations[Any], recorder: Recorder) -> None:
    money.create_a_subaccount(nip_code="000000", account_number="1234567890")
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v2/payments/payout/sub-account"
    assert recorder.last_query == {}
    assert recorder.last_json == {"nip_code": "000000", "account_number": "1234567890"}
    assert recorder.last.headers["content-type"] == "application/json"
    assert_auth(recorder)


def test_create_a_subaccount_requires_account_number(
    money: MoneyOperations[Any], recorder: Recorder
) -> None:
    with pytest.raises(TypeError, match="account_number"):
        money.create_a_subaccount(nip_code="000000")  # type: ignore[call-arg]
    assert recorder.requests == []


def test_fetch_all_subaccounts(money: MoneyOperations[Any], recorder: Recorder) -> None:
    recorder.json = {"status": "successful", "data": [{"id": "sub_1"}]}
    response = money.fetch_all_subaccounts()
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == "/v2/payments/payout/sub-accounts"
    assert recorder.last_query == {}
    assert recorder.last.content == b""
    assert_auth(recorder)
    assert response.data == [{"id": "sub_1"}]


def test_payouts(money: MoneyOperations[Any], recorder: Recorder) -> None:
    money.payouts(status="settled")
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == "/v2/payments/payouts"
    assert recorder.last_query == {"status": "settled"}
    assert recorder.last.content == b""
    assert_auth(recorder)


def test_payouts_extra_query_via_options(money: MoneyOperations[Any], recorder: Recorder) -> None:
    money.payouts(status="settled", options={"query": {"page": 2}})
    assert recorder.last_query == {"status": "settled", "page": "2"}


def test_payout_transactions(money: MoneyOperations[Any], recorder: Recorder) -> None:
    money.payout_transactions("63f2a17899ea4c2f", account="63f4e49a61d5")
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == "/v2/payments/payout/63f2a17899ea4c2f/transactions"
    assert recorder.last_query == {"account": "63f4e49a61d5"}
    assert recorder.last.content == b""
    assert_auth(recorder)


def test_payout_transactions_quotes_payout_id(
    money: MoneyOperations[Any], recorder: Recorder
) -> None:
    money.payout_transactions("a/b c", account="acc")
    assert recorder.last.url.raw_path.startswith(b"/v2/payments/payout/a%2Fb%20c/transactions")


def test_payout_transactions_rejects_empty_id(money: MoneyOperations[Any]) -> None:
    with pytest.raises(ValueError):
        money.payout_transactions("", account="acc")


def test_refund(money: MoneyOperations[Any], recorder: Recorder) -> None:
    money.refund(reference="ref-123-456", source="wallet")
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v2/payments/refund"
    assert recorder.last_query == {}
    assert recorder.last_json == {"reference": "ref-123-456", "source": "wallet"}
    assert_auth(recorder)


def test_refund_omits_source(money: MoneyOperations[Any], recorder: Recorder) -> None:
    money.refund(reference="ref-123-456")
    assert recorder.last_json == {"reference": "ref-123-456"}


def test_refund_not_retried() -> None:
    failing = Recorder(status_code=503)
    money: MoneyOperations[Any] = MoneyOperations(make_client(failing, max_retries=3)._transport)
    with pytest.raises(InternalServerError):
        money.refund(reference="ref-123-456")
    assert len(failing.requests) == 1


def test_async_money_operations(async_client: AsyncMono, recorder: Recorder) -> None:
    money: MoneyOperations[Any] = MoneyOperations(async_client._transport)

    async def run() -> None:
        response = await money.refund(reference="ref-123-456")
        assert response.status == "successful"
        await money.create_a_subaccount(nip_code="000000", account_number="1234567890")
        await money.fetch_all_subaccounts()
        await money.payouts(status="settled")
        await money.payout_transactions("p1", account="a1")

    asyncio.run(run())
    assert [(r.method, r.url.path) for r in recorder.requests] == [
        ("POST", "/v2/payments/refund"),
        ("POST", "/v2/payments/payout/sub-account"),
        ("GET", "/v2/payments/payout/sub-accounts"),
        ("GET", "/v2/payments/payouts"),
        ("GET", "/v2/payments/payout/p1/transactions"),
    ]
