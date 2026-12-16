from __future__ import annotations

import asyncio
import json as jsonlib
from typing import Any

import pytest

from mono import AsyncMono, Mono, MonoResponse
from mono.resources.disburse import Disburse
from tests.conftest import TEST_KEY, Recorder

BASE = "/v3/payments/disburse"
NESTED_ITEM = {
    "reference": "dist_ref_abcde",
    "recipient_email": "olamide@neem.com",
    "account": {"account_number": "0012345678", "bank_code": "044"},
    "amount": 250000,
    "narration": "salary payment",
}
FLAT_ITEM = {
    "account_number": "9876543210",
    "bank_code": "058",
    "recipient_email": "payments@acmetech.com",
    "amount": 50000,
    "narration": "vendor settlement",
    "reference": "vendor_settlement_002",
}


@pytest.fixture
def disburse(client: Mono) -> Disburse[MonoResponse]:
    return Disburse(client._transport)


def check(recorder: Recorder, method: str, url_path: str, json: Any = None) -> None:
    request = recorder.last
    assert request.method == method
    assert request.url.host == "api.withmono.com"
    assert request.url.raw_path.decode() == url_path  # also proves there is no query string
    assert recorder.last_query == {}
    assert recorder.last_json == json
    if json is None:
        assert request.content == b""
    else:
        assert request.headers["content-type"] == "application/json"
    assert request.headers["mono-sec-key"] == TEST_KEY


def test_create_source_account(disburse: Disburse[MonoResponse], recorder: Recorder) -> None:
    recorder.json = {"status": "successful", "data": {"id": "6980b77bba344a0c29b447d8"}}
    response = disburse.create_source_account(
        app="62229d670c34e0c3b9139f44",
        account_number="1122334455",
        bank_code="044",
        email="support@merchant.co",
    )
    check(
        recorder,
        "POST",
        f"{BASE}/source-accounts",
        json={
            "app": "62229d670c34e0c3b9139f44",
            "account_number": "1122334455",
            "bank_code": "044",
            "email": "support@merchant.co",
        },
    )
    assert response.data == {"id": "6980b77bba344a0c29b447d8"}


def test_update_source_account(disburse: Disburse[MonoResponse], recorder: Recorder) -> None:
    disburse.update_source_account("69ab05c4", action="disable")
    check(recorder, "PUT", f"{BASE}/source-accounts/69ab05c4/status", json={"action": "disable"})


def test_update_source_account_quotes_path(
    disburse: Disburse[MonoResponse], recorder: Recorder
) -> None:
    disburse.update_source_account(account_id="a/b c", action="enable")
    check(recorder, "PUT", f"{BASE}/source-accounts/a%2Fb%20c/status", json={"action": "enable"})


def test_fetch_all_source_accounts(disburse: Disburse[MonoResponse], recorder: Recorder) -> None:
    disburse.fetch_all_source_accounts()
    check(recorder, "GET", f"{BASE}/source-accounts")


def test_fetch_all_source_accounts_options(
    disburse: Disburse[MonoResponse], recorder: Recorder
) -> None:
    disburse.fetch_all_source_accounts(options={"query": {"page": 2}, "headers": {"x-a": "1"}})
    assert recorder.last.url.path == f"{BASE}/source-accounts"
    assert recorder.last_query == {"page": "2"}
    assert recorder.last.headers["x-a"] == "1"


def test_fetch_source_account(disburse: Disburse[MonoResponse], recorder: Recorder) -> None:
    disburse.fetch_source_account("686e4d8e")
    check(recorder, "GET", f"{BASE}/source-accounts/686e4d8e")


def test_fetch_source_account_quotes_path(
    disburse: Disburse[MonoResponse], recorder: Recorder
) -> None:
    disburse.fetch_source_account(account_id="a/b?c")
    check(recorder, "GET", f"{BASE}/source-accounts/a%2Fb%3Fc")


def test_create_instant_disbursement(disburse: Disburse[MonoResponse], recorder: Recorder) -> None:
    disburse.create_instant_disbursement(
        reference="disburse_ref_12345",
        source="mandate",
        account="688a0b672f88771f77d05cf5",
        total_amount=500000,
        description="instant disbursement payment",
        distribution=[NESTED_ITEM],
    )
    check(
        recorder,
        "POST",
        f"{BASE}/disbursements",
        json={
            "reference": "disburse_ref_12345",
            "source": "mandate",
            "account": "688a0b672f88771f77d05cf5",
            "type": "instant",
            "total_amount": 500000,
            "description": "instant disbursement payment",
            "distribution": [NESTED_ITEM],
        },
    )


def test_create_instant_disbursement_description_omitted(
    disburse: Disburse[MonoResponse], recorder: Recorder
) -> None:
    disburse.create_instant_disbursement(
        reference="r1", source="mandate", account="acc", total_amount=1, distribution=[NESTED_ITEM]
    )
    assert recorder.last_json == {
        "reference": "r1",
        "source": "mandate",
        "account": "acc",
        "type": "instant",
        "total_amount": 1,
        "distribution": [NESTED_ITEM],
    }


def test_create_scheduled_disbursement(
    disburse: Disburse[MonoResponse], recorder: Recorder
) -> None:
    disburse.create_scheduled_disbursement(
        reference="disburse_ref_67890",
        source="mandate",
        account="688a0b672f88771f77d05cf5",
        total_amount=1000000,
        description="monthly payroll disbursement",
        distribution=[NESTED_ITEM],
    )
    check(
        recorder,
        "POST",
        f"{BASE}/disbursements",
        json={
            "reference": "disburse_ref_67890",
            "source": "mandate",
            "account": "688a0b672f88771f77d05cf5",
            "type": "scheduled",
            "total_amount": 1000000,
            "description": "monthly payroll disbursement",
            "distribution": [NESTED_ITEM],
        },
    )


def test_create_scheduled_disbursement_optionals_omitted(
    disburse: Disburse[MonoResponse], recorder: Recorder
) -> None:
    disburse.create_scheduled_disbursement(
        reference="r2", source="mandate", account="acc", total_amount=10
    )
    check(
        recorder,
        "POST",
        f"{BASE}/disbursements",
        json={
            "reference": "r2",
            "source": "mandate",
            "account": "acc",
            "type": "scheduled",
            "total_amount": 10,
        },
    )


def test_disbursement_types_are_distinct(
    disburse: Disburse[MonoResponse], recorder: Recorder
) -> None:
    disburse.create_instant_disbursement(
        reference="r1", source="mandate", account="acc", total_amount=1, distribution=[NESTED_ITEM]
    )
    disburse.create_scheduled_disbursement(
        reference="r2", source="mandate", account="acc", total_amount=1
    )
    assert [jsonlib.loads(r.content)["type"] for r in recorder.requests] == [
        "instant",
        "scheduled",
    ]
    assert {r.url.path for r in recorder.requests} == {f"{BASE}/disbursements"}


def test_transition_disbursement(disburse: Disburse[MonoResponse], recorder: Recorder) -> None:
    disburse.transition_disbursement("69ab25d1", action="trigger")
    check(recorder, "POST", f"{BASE}/disbursements/69ab25d1/transition", json={"action": "trigger"})


def test_transition_disbursement_quotes_path(
    disburse: Disburse[MonoResponse], recorder: Recorder
) -> None:
    disburse.transition_disbursement(batch_id="b/1", action="cancel")
    check(recorder, "POST", f"{BASE}/disbursements/b%2F1/transition", json={"action": "cancel"})


def test_add_distributions_to_batch(disburse: Disburse[MonoResponse], recorder: Recorder) -> None:
    disburse.add_distributions_to_batch("batch1", distribution=[FLAT_ITEM])
    check(
        recorder,
        "POST",
        f"{BASE}/disbursements/batch1/distributions",
        json={"distribution": [FLAT_ITEM]},
    )


def test_add_distributions_to_batch_quotes_path(
    disburse: Disburse[MonoResponse], recorder: Recorder
) -> None:
    disburse.add_distributions_to_batch(batch_id="b 1", distribution=[FLAT_ITEM])
    check(
        recorder,
        "POST",
        f"{BASE}/disbursements/b%201/distributions",
        json={"distribution": [FLAT_ITEM]},
    )


def test_update_distribution_in_batch(disburse: Disburse[MonoResponse], recorder: Recorder) -> None:
    disburse.update_distribution_in_batch(
        "batch1",
        "dist1",
        recipient_email="accounts@example.com",
        bank_code="058",
        account_number="0987654321",
        amount=6000000,
        narration="Updated monthly salary",
        reference="salary-0042",
    )
    check(
        recorder,
        "PATCH",
        f"{BASE}/disbursements/batch1/distributions/dist1",
        json={
            "recipient_email": "accounts@example.com",
            "bank_code": "058",
            "account_number": "0987654321",
            "amount": 6000000,
            "narration": "Updated monthly salary",
            "reference": "salary-0042",
        },
    )


def test_update_distribution_in_batch_sends_only_given_fields(
    disburse: Disburse[MonoResponse], recorder: Recorder
) -> None:
    disburse.update_distribution_in_batch("batch1", "dist1", amount=6000000)
    check(
        recorder,
        "PATCH",
        f"{BASE}/disbursements/batch1/distributions/dist1",
        json={"amount": 6000000},
    )


def test_update_distribution_in_batch_quotes_path(
    disburse: Disburse[MonoResponse], recorder: Recorder
) -> None:
    disburse.update_distribution_in_batch(
        batch_id="b/1", distribution_id="d#2", narration="Haulage fee"
    )
    check(
        recorder,
        "PATCH",
        f"{BASE}/disbursements/b%2F1/distributions/d%232",
        json={"narration": "Haulage fee"},
    )


def test_delete_distribution_in_batch(disburse: Disburse[MonoResponse], recorder: Recorder) -> None:
    recorder.json = {"status": "successful", "message": "Distribution deleted", "data": None}
    response = disburse.delete_distribution_in_batch("batch1", "dist1")
    check(recorder, "DELETE", f"{BASE}/disbursements/batch1/distributions/dist1")
    assert response.data is None


def test_delete_distribution_in_batch_quotes_path(
    disburse: Disburse[MonoResponse], recorder: Recorder
) -> None:
    disburse.delete_distribution_in_batch(batch_id="b/1", distribution_id="d 2")
    check(recorder, "DELETE", f"{BASE}/disbursements/b%2F1/distributions/d%202")


def test_fetch_all_disbursements(disburse: Disburse[MonoResponse], recorder: Recorder) -> None:
    disburse.fetch_all_disbursements()
    check(recorder, "GET", f"{BASE}/disbursements")


def test_fetch_all_disbursements_options(
    disburse: Disburse[MonoResponse], recorder: Recorder
) -> None:
    disburse.fetch_all_disbursements(options={"query": {"page": 2, "limit": 10}})
    assert recorder.last.url.path == f"{BASE}/disbursements"
    assert recorder.last_query == {"page": "2", "limit": "10"}


def test_fetch_a_disbursement(disburse: Disburse[MonoResponse], recorder: Recorder) -> None:
    disburse.fetch_a_disbursement("69ab1e7c")
    check(recorder, "GET", f"{BASE}/disbursements/69ab1e7c")


def test_fetch_a_disbursement_quotes_path(
    disburse: Disburse[MonoResponse], recorder: Recorder
) -> None:
    disburse.fetch_a_disbursement(batch_id="b/1 x")
    check(recorder, "GET", f"{BASE}/disbursements/b%2F1%20x")


def test_fetch_all_distributions_in_batch(
    disburse: Disburse[MonoResponse], recorder: Recorder
) -> None:
    disburse.fetch_all_distributions_in_batch("batch1")
    check(recorder, "GET", f"{BASE}/disbursements/batch1/distributions")


def test_fetch_all_distributions_in_batch_quotes_path(
    disburse: Disburse[MonoResponse], recorder: Recorder
) -> None:
    disburse.fetch_all_distributions_in_batch(batch_id="b/1")
    check(recorder, "GET", f"{BASE}/disbursements/b%2F1/distributions")


def test_fetch_a_single_distribution(disburse: Disburse[MonoResponse], recorder: Recorder) -> None:
    disburse.fetch_a_single_distribution("batch1", "dist1")
    check(recorder, "GET", f"{BASE}/disbursements/batch1/distributions/dist1")


def test_fetch_a_single_distribution_quotes_path(
    disburse: Disburse[MonoResponse], recorder: Recorder
) -> None:
    disburse.fetch_a_single_distribution(batch_id="b/1", distribution_id="d?2")
    check(recorder, "GET", f"{BASE}/disbursements/b%2F1/distributions/d%3F2")


def test_empty_path_segment_rejected(disburse: Disburse[MonoResponse]) -> None:
    with pytest.raises(ValueError):
        disburse.fetch_a_single_distribution("batch1", "")


def test_async_disburse(async_client: AsyncMono, recorder: Recorder) -> None:
    async def run() -> None:
        disburse = Disburse(async_client._transport)
        response = await disburse.create_instant_disbursement(
            reference="r1",
            source="mandate",
            account="acc",
            total_amount=1,
            distribution=[NESTED_ITEM],
        )
        assert response.status == "successful"
        await disburse.fetch_a_disbursement("batch1")
        await disburse.delete_distribution_in_batch("batch1", "dist1")

    asyncio.run(run())
    assert [r.method for r in recorder.requests] == ["POST", "GET", "DELETE"]
    assert [r.url.path for r in recorder.requests] == [
        f"{BASE}/disbursements",
        f"{BASE}/disbursements/batch1",
        f"{BASE}/disbursements/batch1/distributions/dist1",
    ]
    assert jsonlib.loads(recorder.requests[0].content)["type"] == "instant"
    assert recorder.last.headers["mono-sec-key"] == TEST_KEY
