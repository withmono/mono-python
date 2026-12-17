from __future__ import annotations

import asyncio
import warnings
from typing import Any

import pytest

from mono import AsyncMono, InternalServerError, Mono
from mono.resources.direct_debit import DirectDebit
from mono.resources.payments import Payments
from tests.conftest import TEST_KEY, Recorder, make_async_client, make_client

MANDATE = "mmc_682b9c5803c0b736078889a3"


@pytest.fixture
def dd(client: Mono) -> DirectDebit[Any]:
    return DirectDebit(client._transport)


def assert_auth(recorder: Recorder) -> None:
    assert recorder.last.headers["mono-sec-key"] == TEST_KEY
    assert recorder.last.headers["accept"] == "application/json"


def assert_bare(recorder: Recorder, method: str, url_path: str) -> None:
    """A request with no query and no body."""
    assert recorder.last.method == method
    assert recorder.last.url.path == url_path
    assert recorder.last_query == {}
    assert recorder.last.content == b""
    assert_auth(recorder)


# --- initiate_mandate_authorisation ---


def test_initiate_mandate_authorisation_variable(dd: DirectDebit[Any], recorder: Recorder) -> None:
    recorder.json = {"status": "successful", "data": {"mandate_id": MANDATE}}
    response = dd.initiate_mandate_authorisation(
        amount=9190030,
        description="Repayment for samuel@neem.com",
        reference="testO2b9O9EF903949493432",
        customer={"id": "65eb623b0000900009e5c1f21cd"},
        mandate_type="emandate",
        debit_type="variable",
        start_date="2024-03-29",
        end_date="2024-08-04",
        account_number="12345678901",
        bank_code="023",
        redirect_url="https://mono.co",
        meta={},
    )
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v2/payments/initiate"
    assert recorder.last_query == {}
    assert recorder.last_json == {
        "amount": 9190030,
        "type": "recurring-debit",
        "method": "mandate",
        "mandate_type": "emandate",
        "debit_type": "variable",
        "account_number": "12345678901",
        "bank_code": "023",
        "description": "Repayment for samuel@neem.com",
        "reference": "testO2b9O9EF903949493432",
        "redirect_url": "https://mono.co",
        "customer": {"id": "65eb623b0000900009e5c1f21cd"},
        "start_date": "2024-03-29",
        "end_date": "2024-08-04",
        "meta": {},
    }
    assert recorder.last.headers["content-type"] == "application/json"
    assert_auth(recorder)
    assert response.data == {"mandate_id": MANDATE}


def test_initiate_mandate_authorisation_fixed_and_sweep_fields(
    dd: DirectDebit[Any], recorder: Recorder
) -> None:
    dd.initiate_mandate_authorisation(
        amount=200000,
        description="Rent",
        reference="ref1234567890",
        customer={"id": "cus_1"},
        mandate_type="sweep",
        debit_type="fixed",
        start_date="2023-12-15",
        end_date="2024-05-25",
        fee_bearer="customer",
        max_linked_accounts=3,
        allow_partial_sweep=False,
        frequency="months",
        interval="2",
        retrial_frequency="3",
        initial_debit_date="2024-01-25",
        initial_debit_amount=50000,
        grace_period=5,
        minimum_due=10000,
    )
    assert recorder.last_json == {
        "amount": 200000,
        "type": "recurring-debit",
        "method": "mandate",
        "mandate_type": "sweep",
        "debit_type": "fixed",
        "description": "Rent",
        "reference": "ref1234567890",
        "customer": {"id": "cus_1"},
        "start_date": "2023-12-15",
        "end_date": "2024-05-25",
        "fee_bearer": "customer",
        "max_linked_accounts": 3,
        "allow_partial_sweep": False,
        "frequency": "months",
        "interval": "2",
        "retrial_frequency": "3",
        "initial_debit_date": "2024-01-25",
        "initial_debit_amount": 50000,
        "grace_period": 5,
        "minimum_due": 10000,
    }


def test_initiate_methods_send_distinct_types(client: Mono, recorder: Recorder) -> None:
    Payments(client._transport).initiate_onetime_payment(
        amount=20000, description="d", reference="ref1234567"
    )
    DirectDebit(client._transport).initiate_mandate_authorisation(
        amount=20000,
        description="d",
        reference="ref1234567",
        customer={"id": "cus_1"},
        mandate_type="emandate",
        debit_type="variable",
        start_date="2024-03-29",
        end_date="2024-08-04",
    )
    onetime, mandate = recorder.requests
    assert onetime.url.path == mandate.url.path == "/v2/payments/initiate"
    assert b'"type":"onetime-debit"' in onetime.content.replace(b" ", b"")
    assert b'"type":"recurring-debit"' in mandate.content.replace(b" ", b"")
    assert b'"method"' not in onetime.content
    assert b'"method":"mandate"' in mandate.content.replace(b" ", b"")


def test_initiate_mandate_authorisation_verification_method(
    dd: DirectDebit[Any], recorder: Recorder
) -> None:
    required: Any = {
        "amount": 20000,
        "description": "Monthly subscription",
        "reference": "ref1234567",
        "customer": {"id": "cus_1"},
        "mandate_type": "emandate",
        "debit_type": "variable",
        "start_date": "2024-03-29",
        "end_date": "2024-08-04",
    }
    dd.initiate_mandate_authorisation(**required)
    assert "verification_method" not in recorder.last_json
    dd.initiate_mandate_authorisation(**required, verification_method="selfie_verification")
    assert recorder.last_json["verification_method"] == "selfie_verification"


def test_initiate_mandate_authorisation_not_retried() -> None:
    failing = Recorder(status_code=503)
    dd: DirectDebit[Any] = DirectDebit(make_client(failing, max_retries=3)._transport)
    with pytest.raises(InternalServerError):
        dd.initiate_mandate_authorisation(
            amount=20000,
            description="d",
            reference="ref1234567",
            customer={"id": "cus_1"},
            mandate_type="emandate",
            debit_type="variable",
            start_date="2024-03-29",
            end_date="2024-08-04",
        )
    assert len(failing.requests) == 1


# --- create_a_mandate ---


def test_create_a_mandate_variable(dd: DirectDebit[Any], recorder: Recorder) -> None:
    dd.create_a_mandate(
        customer="68274fb5565971e625b9115c",
        mandate_type="emandate",
        debit_type="variable",
        amount=5000000,
        reference="refO2b9O9EF03944930",
        description="Test Payment",
        start_date="20-12-2025",
        end_date="20-12-2026",
        account_number="0123456789",
        bank_code="035",
        fee_bearer="business",
        verification_method="selfie_verification",
        meta={"k": "v"},
    )
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v3/payments/mandates"
    assert recorder.last_query == {}
    assert recorder.last_json == {
        "customer": "68274fb5565971e625b9115c",
        "mandate_type": "emandate",
        "debit_type": "variable",
        "amount": 5000000,
        "reference": "refO2b9O9EF03944930",
        "account_number": "0123456789",
        "bank_code": "035",
        "fee_bearer": "business",
        "description": "Test Payment",
        "start_date": "20-12-2025",
        "end_date": "20-12-2026",
        "verification_method": "selfie_verification",
        "meta": {"k": "v"},
    }
    assert_auth(recorder)


def test_create_a_mandate_fixed_with_account(dd: DirectDebit[Any], recorder: Recorder) -> None:
    dd.create_a_mandate(
        customer="cus_1",
        mandate_type="emandate",
        debit_type="fixed",
        amount=200000,
        reference="ref1234567890",
        description="Rent",
        start_date="2023-12-15",
        end_date="2024-05-25",
        account="acc_1",
        frequency="weeks",
        interval=2,
        retrial_frequency=3,
        initial_debit_date="2024-01-25",
        initial_debit_amount=50000,
        grace_period=5,
        minimum_due=10000,
    )
    assert recorder.last_json == {
        "customer": "cus_1",
        "mandate_type": "emandate",
        "debit_type": "fixed",
        "amount": 200000,
        "reference": "ref1234567890",
        "account": "acc_1",
        "description": "Rent",
        "start_date": "2023-12-15",
        "end_date": "2024-05-25",
        "frequency": "weeks",
        "interval": 2,
        "retrial_frequency": 3,
        "initial_debit_date": "2024-01-25",
        "initial_debit_amount": 50000,
        "grace_period": 5,
        "minimum_due": 10000,
    }


def test_create_a_mandate_does_not_warn(dd: DirectDebit[Any]) -> None:
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        dd.create_a_mandate(
            customer="cus_1",
            mandate_type="emandate",
            debit_type="variable",
            amount=20000,
            reference="ref1234567890",
            description="d",
            start_date="20-12-2025",
            end_date="20-12-2026",
            account_number="0123456789",
            bank_code="035",
        )


def test_create_a_mandate_not_retried() -> None:
    failing = Recorder(status_code=503)
    dd: DirectDebit[Any] = DirectDebit(make_client(failing, max_retries=3)._transport)
    with pytest.raises(InternalServerError):
        dd.create_a_mandate(
            customer="cus_1",
            mandate_type="emandate",
            debit_type="variable",
            amount=20000,
            reference="ref1234567890",
            description="d",
            start_date="20-12-2025",
            end_date="20-12-2026",
            account_number="0123456789",
            bank_code="035",
        )
    assert len(failing.requests) == 1


# --- fields that depend on debit_type ---

COMMON: dict[str, Any] = {
    "amount": 200000,
    "description": "Rent",
    "reference": "ref1234567890",
    "mandate_type": "emandate",
    "start_date": "2023-12-15",
    "end_date": "2024-05-25",
}
SCHEDULE: dict[str, Any] = {
    "frequency": "monthly",
    "retrial_frequency": 3,
    "grace_period": 5,
    "minimum_due": 10000,
}
BANK_DETAILS: dict[str, Any] = {"account_number": "0123456789", "bank_code": "035"}

# Complete fixed-mandate arguments for each method.
FIXED: dict[str, dict[str, Any]] = {
    "initiate_mandate_authorisation": {
        **COMMON,
        **SCHEDULE,
        "customer": {"id": "cus_1"},
        "debit_type": "fixed",
        "initial_debit_date": "2024-01-25",
        "initial_debit_amount": 50000,
    },
    "create_a_mandate": {
        **COMMON,
        **SCHEDULE,
        "customer": "cus_1",
        "debit_type": "fixed",
        "account": "acc_1",
    },
}
VARIABLE: dict[str, Any] = {**COMMON, "customer": "cus_1", "debit_type": "variable"}

both_methods = pytest.mark.parametrize("method", list(FIXED))
each_required_field = pytest.mark.parametrize(
    ("method", "field"),
    [(method, field) for method in FIXED for field in SCHEDULE]
    + [
        ("initiate_mandate_authorisation", "initial_debit_date"),
        ("initiate_mandate_authorisation", "initial_debit_amount"),
    ],
)


def without(arguments: dict[str, Any], *names: str) -> dict[str, Any]:
    return {name: value for name, value in arguments.items() if name not in names}


@both_methods
def test_fixed_mandate_complete(dd: DirectDebit[Any], recorder: Recorder, method: str) -> None:
    getattr(dd, method)(**FIXED[method])
    assert FIXED[method].items() <= recorder.last_json.items()


@each_required_field
def test_fixed_mandate_missing_field(
    dd: DirectDebit[Any], recorder: Recorder, method: str, field: str
) -> None:
    with pytest.raises(ValueError) as excinfo:
        getattr(dd, method)(**without(FIXED[method], field))
    assert str(excinfo.value) == (
        f'{method} is missing {field} (required when debit_type is "fixed")'
    )
    assert recorder.requests == []


@each_required_field
def test_fixed_mandate_field_in_options_body(
    dd: DirectDebit[Any], recorder: Recorder, method: str, field: str
) -> None:
    value = FIXED[method][field]
    getattr(dd, method)(**without(FIXED[method], field), options={"body": {field: value}})
    assert recorder.last_json[field] == value


@both_methods
def test_fixed_mandate_accepts_zero(dd: DirectDebit[Any], recorder: Recorder, method: str) -> None:
    getattr(dd, method)(**{**FIXED[method], "minimum_due": 0})
    assert recorder.last_json["minimum_due"] == 0


@both_methods
@pytest.mark.parametrize("frequency", ["days", "weeks", "months"])
def test_custom_frequency_needs_interval(
    dd: DirectDebit[Any], recorder: Recorder, method: str, frequency: str
) -> None:
    arguments = {**FIXED[method], "frequency": frequency}
    with pytest.raises(ValueError) as excinfo:
        getattr(dd, method)(**arguments)
    assert str(excinfo.value) == (
        f'{method} is missing interval (required when frequency is "{frequency}")'
    )
    assert recorder.requests == []
    getattr(dd, method)(**arguments, interval=2)
    assert recorder.last_json["interval"] == 2


def test_create_a_mandate_fixed_names_every_missing_field(
    dd: DirectDebit[Any], recorder: Recorder
) -> None:
    arguments = without(FIXED["create_a_mandate"], "account", "grace_period", "minimum_due")
    with pytest.raises(ValueError) as excinfo:
        dd.create_a_mandate(**{**arguments, "frequency": "weeks"})
    assert str(excinfo.value) == (
        "create_a_mandate is missing grace_period, minimum_due "
        '(required when debit_type is "fixed"); '
        'interval (required when frequency is "weeks"); '
        "account_number, bank_code (required when account is not given)"
    )
    assert recorder.requests == []


def test_create_a_mandate_fixed_account_rule(dd: DirectDebit[Any], recorder: Recorder) -> None:
    arguments = without(FIXED["create_a_mandate"], "account")
    with pytest.raises(ValueError, match="is missing bank_code "):
        dd.create_a_mandate(**arguments, account_number="0123456789")
    with pytest.raises(ValueError, match="is missing account_number "):
        dd.create_a_mandate(**arguments, bank_code="035")
    assert recorder.requests == []

    dd.create_a_mandate(**arguments, **BANK_DETAILS)
    assert BANK_DETAILS.items() <= recorder.last_json.items()
    dd.create_a_mandate(**arguments, options={"body": {"account": "acc_1"}})
    assert recorder.last_json["account"] == "acc_1"


def test_create_a_mandate_variable_needs_bank_details(
    dd: DirectDebit[Any], recorder: Recorder
) -> None:
    with pytest.raises(ValueError) as excinfo:
        dd.create_a_mandate(**VARIABLE, account="acc_1")
    assert str(excinfo.value) == (
        "create_a_mandate is missing account_number, bank_code "
        '(required when debit_type is "variable")'
    )
    with pytest.raises(ValueError, match="is missing bank_code "):
        dd.create_a_mandate(**VARIABLE, account_number="0123456789")
    assert recorder.requests == []

    dd.create_a_mandate(**VARIABLE, options={"body": BANK_DETAILS})
    assert BANK_DETAILS.items() <= recorder.last_json.items()


def test_variable_mandate_sends_fixed_only_fields_as_given(
    dd: DirectDebit[Any], recorder: Recorder
) -> None:
    dd.create_a_mandate(**VARIABLE, **BANK_DETAILS, frequency="weeks")
    assert recorder.last_json == {**VARIABLE, **BANK_DETAILS, "frequency": "weeks"}


@both_methods
def test_unknown_debit_type_is_not_checked(
    dd: DirectDebit[Any], recorder: Recorder, method: str
) -> None:
    arguments = without(
        FIXED[method], "account", "initial_debit_date", "initial_debit_amount", *SCHEDULE
    )
    getattr(dd, method)(**{**arguments, "debit_type": "Fixed"})
    assert recorder.last_json["debit_type"] == "Fixed"


@both_methods
def test_async_missing_field_raises_at_call_time(recorder: Recorder, method: str) -> None:
    client = make_async_client(recorder)
    with pytest.raises(ValueError, match="is missing frequency "):
        getattr(client.direct_debit, method)(**without(FIXED[method], "frequency"))  # no await
    assert recorder.requests == []


# --- retrieval ---


def test_retrieve_a_mandate(dd: DirectDebit[Any], recorder: Recorder) -> None:
    dd.retrieve_a_mandate(MANDATE)
    assert_bare(recorder, "GET", f"/v3/payments/mandates/{MANDATE}")


def test_retrieve_a_mandate_via_reference(dd: DirectDebit[Any], recorder: Recorder) -> None:
    dd.retrieve_a_mandate_via_reference("refO2b9O9E03m")
    assert_bare(recorder, "GET", "/v3/payments/mandates/refO2b9O9E03m")


def test_retrieve_biometric_verification_data(dd: DirectDebit[Any], recorder: Recorder) -> None:
    dd.retrieve_biometric_verification_data("a/b c")
    assert recorder.last.method == "GET"
    assert recorder.last.url.raw_path == b"/v3/mandates/a%2Fb%20c/verification_data"
    assert recorder.last.content == b""


def test_retrieve_biometric_verification_data_rejects_empty_id(
    dd: DirectDebit[Any], recorder: Recorder
) -> None:
    with pytest.raises(ValueError):
        dd.retrieve_biometric_verification_data("")
    assert recorder.requests == []


def test_retrieve_methods_accept_keyword_path_args(
    dd: DirectDebit[Any], recorder: Recorder
) -> None:
    dd.retrieve_a_mandate(mandate_id="m1")
    dd.retrieve_a_mandate_via_reference(reference="r1")
    assert [r.url.path for r in recorder.requests] == [
        "/v3/payments/mandates/m1",
        "/v3/payments/mandates/r1",
    ]


def test_get_all_mandates(dd: DirectDebit[Any], recorder: Recorder) -> None:
    dd.get_all_mandates(limit=10, page=2)
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == "/v3/payments/mandates"
    assert recorder.last_query == {"limit": "10", "page": "2"}
    assert recorder.last.content == b""
    assert_auth(recorder)


@pytest.mark.parametrize(
    ("dates", "sent"),
    [
        ({"from_": "2026-08-01"}, {"from": "2026-08-01"}),
        ({"to": "2026-09-01"}, {"to": "2026-09-01"}),
        (
            {"from_": "2026-08-01", "to": "2026-09-01"},
            {"from": "2026-08-01", "to": "2026-09-01"},
        ),
    ],
)
def test_get_all_mandates_date_filters(
    dd: DirectDebit[Any], recorder: Recorder, dates: dict[str, str], sent: dict[str, str]
) -> None:
    dd.get_all_mandates(limit=10, page=2, **dates)
    assert recorder.last_query == {"limit": "10", "page": "2", **sent}
    assert "from_" not in recorder.last_query


def test_get_banks(dd: DirectDebit[Any], recorder: Recorder) -> None:
    recorder.json = {"status": "successful", "data": {"banks": [{"bank_code": "044"}]}}
    response = dd.get_banks()
    assert_bare(recorder, "GET", "/v3/banks/list")
    assert response.data == {"banks": [{"bank_code": "044"}]}


# --- mandate state changes ---


def test_cancel_a_mandate(dd: DirectDebit[Any], recorder: Recorder) -> None:
    dd.cancel_a_mandate(MANDATE)
    assert_bare(recorder, "PATCH", f"/v3/payments/mandates/{MANDATE}/cancel")


def test_pause_a_mandate(dd: DirectDebit[Any], recorder: Recorder) -> None:
    dd.pause_a_mandate(MANDATE)
    assert_bare(recorder, "PATCH", f"/v3/payments/mandates/{MANDATE}/pause")


def test_reinstate_a_mandate(dd: DirectDebit[Any], recorder: Recorder) -> None:
    dd.reinstate_a_mandate(MANDATE)
    assert_bare(recorder, "PATCH", f"/v3/payments/mandates/{MANDATE}/reinstate")


@pytest.mark.parametrize("flag", [True, False])
def test_toggle_partial_sweep(dd: DirectDebit[Any], recorder: Recorder, flag: bool) -> None:
    dd.toggle_partial_sweep(MANDATE, allow_partial_sweep=flag)
    assert recorder.last.method == "PATCH"
    assert recorder.last.url.path == f"/v3/payments/mandates/{MANDATE}/partial-sweep/toggle"
    assert recorder.last_query == {}
    assert recorder.last_json == {"allow_partial_sweep": flag}
    assert_auth(recorder)


def test_patch_not_retried() -> None:
    failing = Recorder(status_code=503)
    dd: DirectDebit[Any] = DirectDebit(make_client(failing, max_retries=3)._transport)
    with pytest.raises(InternalServerError):
        dd.cancel_a_mandate(MANDATE)
    assert len(failing.requests) == 1


# --- balance and debits ---


def test_balance_inquiry_without_amount(dd: DirectDebit[Any], recorder: Recorder) -> None:
    dd.balance_inquiry(MANDATE)
    assert_bare(recorder, "GET", f"/v3/payments/mandates/{MANDATE}/balance-inquiry")


def test_balance_inquiry_with_amount(dd: DirectDebit[Any], recorder: Recorder) -> None:
    dd.balance_inquiry(MANDATE, amount=20000)
    assert recorder.last.url.path == f"/v3/payments/mandates/{MANDATE}/balance-inquiry"
    assert recorder.last_query == {"amount": "20000"}
    assert recorder.last.content == b""


def test_debit_account_minimal(dd: DirectDebit[Any], recorder: Recorder) -> None:
    dd.debit_account(MANDATE, amount=20000, reference="btD03191D118", narration="Subscription")
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == f"/v3/payments/mandates/{MANDATE}/debit"
    assert recorder.last_query == {}
    assert recorder.last_json == {
        "amount": 20000,
        "reference": "btD03191D118",
        "narration": "Subscription",
    }
    assert recorder.last.headers["content-type"] == "application/json"
    assert_auth(recorder)


def test_debit_account_full(dd: DirectDebit[Any], recorder: Recorder) -> None:
    beneficiary = {"nuban": "0131863463", "nip_code": "000013"}
    split = {
        "type": "fixed",
        "fee_bearer": "sub_accounts",
        "distribution": [{"account": "sub_1", "value": "5000"}],
    }
    dd.debit_account(
        MANDATE,
        amount=20000,
        reference="btD03191D118",
        narration="Subscription",
        beneficiary=beneficiary,
        fee_bearer="customer",
        split=split,
        meta={"internal_note": "x"},
    )
    assert recorder.last_json == {
        "amount": 20000,
        "reference": "btD03191D118",
        "narration": "Subscription",
        "beneficiary": beneficiary,
        "fee_bearer": "customer",
        "split": split,
        "meta": {"internal_note": "x"},
    }


def test_debit_account_not_retried() -> None:
    failing = Recorder(status_code=503)
    dd: DirectDebit[Any] = DirectDebit(make_client(failing, max_retries=3)._transport)
    with pytest.raises(InternalServerError):
        dd.debit_account(MANDATE, amount=20000, reference="btD03191D118", narration="n")
    assert len(failing.requests) == 1


def test_retrieve_a_debit(dd: DirectDebit[Any], recorder: Recorder) -> None:
    dd.retrieve_a_debit(MANDATE, "btD03191D118")
    assert_bare(recorder, "GET", f"/v3/payments/mandates/{MANDATE}/debits/btD03191D118")


def test_retrieve_all_debits_no_params(dd: DirectDebit[Any], recorder: Recorder) -> None:
    dd.retrieve_all_debits()
    assert_bare(recorder, "GET", "/v3/payments/mandates/debits")


def test_retrieve_all_debits_filters(dd: DirectDebit[Any], recorder: Recorder) -> None:
    dd.retrieve_all_debits(status="failed", start_date="2026-06-01", end_date="2026-08-09")
    assert recorder.last.url.path == "/v3/payments/mandates/debits"
    assert recorder.last_query == {
        "status": "failed",
        "start_date": "2026-06-01",
        "end_date": "2026-08-09",
    }


def test_fetch_all_debits_for_a_mandate(dd: DirectDebit[Any], recorder: Recorder) -> None:
    dd.fetch_all_debits_for_a_mandate(MANDATE)
    assert_bare(recorder, "GET", f"/v3/payments/mandates/{MANDATE}/debits")


# --- path handling ---


def test_path_segments_are_quoted(dd: DirectDebit[Any], recorder: Recorder) -> None:
    weird = "a/b c"
    quoted = b"a%2Fb%20c"
    dd.retrieve_a_mandate(weird)
    dd.retrieve_a_mandate_via_reference(weird)
    dd.cancel_a_mandate(weird)
    dd.pause_a_mandate(weird)
    dd.reinstate_a_mandate(weird)
    dd.toggle_partial_sweep(weird, allow_partial_sweep=True)
    dd.balance_inquiry(weird)
    dd.debit_account(weird, amount=1, reference="r", narration="n")
    dd.retrieve_a_debit(weird, "x/y?z")
    dd.fetch_all_debits_for_a_mandate(weird)
    base = b"/v3/payments/mandates/" + quoted
    assert [r.url.raw_path for r in recorder.requests] == [
        base,
        base,
        base + b"/cancel",
        base + b"/pause",
        base + b"/reinstate",
        base + b"/partial-sweep/toggle",
        base + b"/balance-inquiry",
        base + b"/debit",
        base + b"/debits/x%2Fy%3Fz",
        base + b"/debits",
    ]


def test_empty_path_segment_rejected(dd: DirectDebit[Any], recorder: Recorder) -> None:
    with pytest.raises(ValueError):
        dd.debit_account("", amount=1, reference="r", narration="n")
    with pytest.raises(ValueError):
        dd.retrieve_a_debit(MANDATE, "")
    assert recorder.requests == []


def test_options_are_forwarded(dd: DirectDebit[Any], recorder: Recorder) -> None:
    dd.get_all_mandates(limit=1, page=1, options={"headers": {"x-a": "b"}, "query": {"q": "1"}})
    assert recorder.last_query == {"limit": "1", "page": "1", "q": "1"}
    assert recorder.last.headers["x-a"] == "b"


# --- async ---


def test_async_direct_debit(async_client: AsyncMono, recorder: Recorder) -> None:
    dd: DirectDebit[Any] = DirectDebit(async_client._transport)

    async def run() -> None:
        response = await dd.debit_account(MANDATE, amount=20000, reference="r1", narration="n")
        assert response.status == "successful"
        await dd.retrieve_a_mandate(MANDATE)
        await dd.pause_a_mandate(MANDATE)
        await dd.get_banks()

    asyncio.run(run())
    assert [(r.method, r.url.path) for r in recorder.requests] == [
        ("POST", f"/v3/payments/mandates/{MANDATE}/debit"),
        ("GET", f"/v3/payments/mandates/{MANDATE}"),
        ("PATCH", f"/v3/payments/mandates/{MANDATE}/pause"),
        ("GET", "/v3/banks/list"),
    ]
