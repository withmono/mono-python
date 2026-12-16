from __future__ import annotations

import asyncio
from typing import Any

import httpx
import pytest

from mono import AsyncMono, Mono, MonoError, RequestOptions
from mono.resources.connect import (
    Accounts,
    Auth,
    Connect,
    Investments,
    Partners,
    Statements,
    Transactions,
)
from tests.conftest import Recorder, make_client

ACCOUNT = "65c4c03aa66a95b572cb5a86"
ODD = "a/b c?d"
ODD_QUOTED = "a%2Fb%20c%3Fd"
CUSTOMER = {"name": "Samuel Olamide", "email": "samuel@neem.com"}


@pytest.fixture
def connect(client: Mono) -> Connect[Any]:
    return Connect(client._transport)


@pytest.fixture
def async_connect(async_client: AsyncMono) -> Connect[Any]:
    return Connect(async_client._transport)


def test_container_attributes(connect: Connect[Any]) -> None:
    assert isinstance(connect.auth, Auth)
    assert isinstance(connect.accounts, Accounts)
    assert isinstance(connect.transactions, Transactions)
    assert isinstance(connect.statements, Statements)
    assert isinstance(connect.investments, Investments)
    assert isinstance(connect.partners, Partners)


# -- Auth ---------------------------------------------------------------------


def test_exchange_token(connect: Connect[Any], recorder: Recorder) -> None:
    recorder.json = {"status": "successful", "data": {"id": ACCOUNT}}
    response = connect.auth.exchange_token(code="code_abc")
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v2/accounts/auth"
    assert recorder.last_query == {}
    assert recorder.last_json == {"code": "code_abc"}
    assert recorder.last.headers["content-type"] == "application/json"
    assert response.data == {"id": ACCOUNT}


def test_initiate_account_linking(connect: Connect[Any], recorder: Recorder) -> None:
    connect.auth.initiate_account_linking(
        customer=CUSTOMER,
        scope="auth",
        redirect_url="https://mono.co",
        institution={"id": "5f2d08bf", "auth_method": "mobile_banking"},
        meta={"ref": "99008877TEST"},
    )
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v2/accounts/initiate"
    assert recorder.last_query == {}
    assert recorder.last_json == {
        "customer": CUSTOMER,
        "scope": "auth",
        "institution": {"id": "5f2d08bf", "auth_method": "mobile_banking"},
        "meta": {"ref": "99008877TEST"},
        "redirect_url": "https://mono.co",
    }


def test_initiate_account_linking_optional_omitted(
    connect: Connect[Any], recorder: Recorder
) -> None:
    connect.auth.initiate_account_linking(
        customer={"id": "cus_1"}, scope="auth", redirect_url="https://mono.co"
    )
    assert recorder.last_json == {
        "customer": {"id": "cus_1"},
        "scope": "auth",
        "redirect_url": "https://mono.co",
    }


def test_account_reauthorisation(connect: Connect[Any], recorder: Recorder) -> None:
    connect.auth.account_reauthorisation(
        account=ACCOUNT, redirect_url="https://mono.co", meta={"ref": "099777"}
    )
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v2/accounts/initiate"
    assert recorder.last_query == {}
    assert recorder.last_json == {
        "account": ACCOUNT,
        "scope": "reauth",
        "meta": {"ref": "099777"},
        "redirect_url": "https://mono.co",
    }


def test_account_reauthorisation_optional_omitted(
    connect: Connect[Any], recorder: Recorder
) -> None:
    connect.auth.account_reauthorisation(account=ACCOUNT, redirect_url="https://mono.co")
    assert recorder.last_json == {
        "account": ACCOUNT,
        "scope": "reauth",
        "redirect_url": "https://mono.co",
    }


def test_account_reauthorisation_scope_override(connect: Connect[Any], recorder: Recorder) -> None:
    connect.auth.account_reauthorisation(
        account=ACCOUNT, redirect_url="https://mono.co", scope="other"
    )
    assert recorder.last_json["scope"] == "other"


def test_async_auth(async_connect: Connect[Any], recorder: Recorder) -> None:
    async def run() -> None:
        response = await async_connect.auth.exchange_token(code="code_abc")
        assert response.status == "successful"
        await async_connect.auth.initiate_account_linking(
            customer=CUSTOMER, scope="auth", redirect_url="https://mono.co"
        )
        await async_connect.auth.account_reauthorisation(
            account=ACCOUNT, redirect_url="https://mono.co"
        )

    asyncio.run(run())
    assert [r.url.path for r in recorder.requests] == [
        "/v2/accounts/auth",
        "/v2/accounts/initiate",
        "/v2/accounts/initiate",
    ]
    assert all(r.method == "POST" for r in recorder.requests)


# -- Accounts -----------------------------------------------------------------


def test_account_details(connect: Connect[Any], recorder: Recorder) -> None:
    connect.accounts.account_details(ACCOUNT, realtime=True)
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == f"/v2/accounts/{ACCOUNT}"
    assert recorder.last_query == {}
    assert recorder.last.content == b""
    assert recorder.last.headers["x-realtime"] == "true"


def test_account_details_realtime_false_and_omitted(
    connect: Connect[Any], recorder: Recorder
) -> None:
    connect.accounts.account_details(account_id=ACCOUNT, realtime=False)
    assert recorder.last.headers["x-realtime"] == "false"
    connect.accounts.account_details(ACCOUNT)
    assert "x-realtime" not in recorder.last.headers


def test_account_identity(connect: Connect[Any], recorder: Recorder) -> None:
    connect.accounts.account_identity(ACCOUNT)
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == f"/v2/accounts/{ACCOUNT}/identity"
    assert recorder.last_query == {}
    assert recorder.last.content == b""
    assert "x-realtime" not in recorder.last.headers


def test_account_balance(connect: Connect[Any], recorder: Recorder) -> None:
    connect.accounts.account_balance(ACCOUNT, realtime=True)
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == f"/v2/accounts/{ACCOUNT}/balance"
    assert recorder.last_query == {}
    assert recorder.last.content == b""
    assert recorder.last.headers["x-realtime"] == "true"


def test_account_balance_realtime_omitted(connect: Connect[Any], recorder: Recorder) -> None:
    connect.accounts.account_balance(ACCOUNT)
    assert "x-realtime" not in recorder.last.headers


def test_income(connect: Connect[Any], recorder: Recorder) -> None:
    connect.accounts.income(ACCOUNT, period=6)
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == f"/v2/accounts/{ACCOUNT}/income"
    assert recorder.last_query == {"period": "6"}
    assert recorder.last.content == b""


def test_income_period_omitted(connect: Connect[Any], recorder: Recorder) -> None:
    connect.accounts.income(ACCOUNT)
    assert recorder.last_query == {}


def test_income_records(connect: Connect[Any], recorder: Recorder) -> None:
    connect.accounts.income_records(ACCOUNT, page="2")
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == f"/v2/accounts/{ACCOUNT}/income-records"
    assert recorder.last_query == {"page": "2"}
    assert recorder.last.content == b""


def test_income_records_page_omitted(connect: Connect[Any], recorder: Recorder) -> None:
    connect.accounts.income_records(ACCOUNT)
    assert recorder.last_query == {}


def test_get_customer_accounts(connect: Connect[Any], recorder: Recorder) -> None:
    connect.accounts.get_customer_accounts()
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == "/v2/accounts"
    assert recorder.last_query == {}
    assert recorder.last.content == b""


def test_get_customer_accounts_page_via_options(connect: Connect[Any], recorder: Recorder) -> None:
    connect.accounts.get_customer_accounts(options={"query": {"page": 2}})
    assert recorder.last_query == {"page": "2"}


def test_credit_worthiness(connect: Connect[Any], recorder: Recorder) -> None:
    loans = [
        {
            "tenor": 10,
            "date_opened": "2023-10-31",
            "institution": "PROVIDUS BANK PLC",
            "closed_date": None,
            "repayment_schedule": {"10-2023": "paid", "12-2023": "failed"},
        }
    ]
    connect.accounts.credit_worthiness(
        ACCOUNT,
        bvn="12345678901",
        principal=30000000,
        interest_rate=5,
        term=12,
        run_credit_check=False,
        existing_loans=loans,
    )
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == f"/v2/accounts/{ACCOUNT}/creditworthiness"
    assert recorder.last_query == {}
    # Amounts stay in minor units, False is kept, and list items are sent untouched.
    assert recorder.last_json == {
        "bvn": "12345678901",
        "principal": 30000000,
        "interest_rate": 5,
        "term": 12,
        "run_credit_check": False,
        "existing_loans": loans,
    }


def test_credit_worthiness_optional_omitted(connect: Connect[Any], recorder: Recorder) -> None:
    connect.accounts.credit_worthiness(
        ACCOUNT, bvn="1", principal=100, interest_rate=2.5, term=3, run_credit_check=True
    )
    assert recorder.last_json == {
        "bvn": "1",
        "principal": 100,
        "interest_rate": 2.5,
        "term": 3,
        "run_credit_check": True,
    }


def test_unlink(connect: Connect[Any], recorder: Recorder) -> None:
    connect.accounts.unlink(ACCOUNT)
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == f"/v2/accounts/{ACCOUNT}/unlink"
    assert recorder.last_query == {}
    assert recorder.last.content == b""


def test_accounts_path_quoting(connect: Connect[Any], recorder: Recorder) -> None:
    accounts = connect.accounts
    accounts.account_details(ODD)
    accounts.account_identity(ODD)
    accounts.account_balance(ODD)
    accounts.income(ODD)
    accounts.income_records(ODD)
    accounts.credit_worthiness(
        ODD, bvn="1", principal=1, interest_rate=1, term=1, run_credit_check=True
    )
    accounts.unlink(ODD)
    assert [r.url.raw_path.decode() for r in recorder.requests] == [
        f"/v2/accounts/{ODD_QUOTED}",
        f"/v2/accounts/{ODD_QUOTED}/identity",
        f"/v2/accounts/{ODD_QUOTED}/balance",
        f"/v2/accounts/{ODD_QUOTED}/income",
        f"/v2/accounts/{ODD_QUOTED}/income-records",
        f"/v2/accounts/{ODD_QUOTED}/creditworthiness",
        f"/v2/accounts/{ODD_QUOTED}/unlink",
    ]


def test_accounts_empty_id_rejected(connect: Connect[Any], recorder: Recorder) -> None:
    with pytest.raises(ValueError):
        connect.accounts.account_details("")
    assert recorder.requests == []


def test_async_accounts(async_connect: Connect[Any], recorder: Recorder) -> None:
    async def run() -> None:
        accounts = async_connect.accounts
        response = await accounts.account_details(ACCOUNT, realtime=True)
        assert response.status == "successful"
        await accounts.account_identity(ACCOUNT)
        await accounts.account_balance(ACCOUNT)
        await accounts.income(ACCOUNT, period=3)
        await accounts.income_records(ACCOUNT)
        await accounts.get_customer_accounts()
        await accounts.credit_worthiness(
            ACCOUNT, bvn="1", principal=1, interest_rate=1, term=1, run_credit_check=True
        )
        await accounts.unlink(ACCOUNT)

    asyncio.run(run())
    assert [(r.method, r.url.path) for r in recorder.requests] == [
        ("GET", f"/v2/accounts/{ACCOUNT}"),
        ("GET", f"/v2/accounts/{ACCOUNT}/identity"),
        ("GET", f"/v2/accounts/{ACCOUNT}/balance"),
        ("GET", f"/v2/accounts/{ACCOUNT}/income"),
        ("GET", f"/v2/accounts/{ACCOUNT}/income-records"),
        ("GET", "/v2/accounts"),
        ("POST", f"/v2/accounts/{ACCOUNT}/creditworthiness"),
        ("POST", f"/v2/accounts/{ACCOUNT}/unlink"),
    ]
    assert recorder.requests[0].headers["x-realtime"] == "true"


# -- Transactions -------------------------------------------------------------


def test_transactions(connect: Connect[Any], recorder: Recorder) -> None:
    connect.transactions.transactions(
        ACCOUNT,
        start="01-10-2020",
        end="07-10-2020",
        narration="Uber",
        type="debit",
        paginate=False,
        limit=50,
        realtime=True,
    )
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == f"/v2/accounts/{ACCOUNT}/transactions"
    assert recorder.last_query == {
        "start": "01-10-2020",
        "end": "07-10-2020",
        "narration": "Uber",
        "type": "debit",
        "paginate": "false",
        "limit": "50",
    }
    assert recorder.last.content == b""
    assert recorder.last.headers["x-realtime"] == "true"


def test_transactions_optional_omitted(connect: Connect[Any], recorder: Recorder) -> None:
    connect.transactions.transactions(ACCOUNT)
    assert recorder.last_query == {}
    assert "x-realtime" not in recorder.last.headers


@pytest.mark.parametrize(
    "options",
    [None, {"query": {"limit": 5}}, {"query": {"end": None}}, {"body": {"end": "07-10-2020"}}],
)
def test_transactions_start_needs_end(
    connect: Connect[Any], recorder: Recorder, options: Any
) -> None:
    with pytest.raises(ValueError) as excinfo:
        connect.transactions.transactions(ACCOUNT, start="01-10-2020", options=options)
    assert str(excinfo.value) == "transactions is missing end (required when start is given)"
    assert recorder.requests == []


@pytest.mark.parametrize(
    ("arguments", "query"),
    [
        ({"end": "07-10-2020"}, {"end": "07-10-2020"}),
        (
            {"start": "01-10-2020", "end": "07-10-2020"},
            {"start": "01-10-2020", "end": "07-10-2020"},
        ),
        (
            {"start": "01-10-2020", "options": {"query": {"end": "07-10-2020"}}},
            {"start": "01-10-2020", "end": "07-10-2020"},
        ),
        # The check reads `start` from the argument only.
        ({"options": {"query": {"start": "01-10-2020"}}}, {"start": "01-10-2020"}),
    ],
)
def test_transactions_accepted_dates(
    connect: Connect[Any], recorder: Recorder, arguments: dict[str, Any], query: dict[str, str]
) -> None:
    connect.transactions.transactions(ACCOUNT, **arguments)
    assert recorder.last_query == query


def test_async_transactions_start_needs_end_at_call_time(
    async_connect: Connect[Any], recorder: Recorder
) -> None:
    with pytest.raises(ValueError, match="is missing end "):
        async_connect.transactions.transactions(ACCOUNT, start="01-10-2020")  # no await
    assert recorder.requests == []


def test_credits(connect: Connect[Any], recorder: Recorder) -> None:
    connect.transactions.credits(ACCOUNT)
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == f"/v2/accounts/{ACCOUNT}/credits"
    assert recorder.last_query == {}
    assert recorder.last.content == b""
    assert "x-realtime" not in recorder.last.headers


def test_debits(connect: Connect[Any], recorder: Recorder) -> None:
    connect.transactions.debits(ACCOUNT)
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == f"/v2/accounts/{ACCOUNT}/debits"
    assert recorder.last_query == {}
    assert recorder.last.content == b""


def test_transactions_path_quoting(connect: Connect[Any], recorder: Recorder) -> None:
    connect.transactions.transactions(ODD)
    connect.transactions.credits(ODD)
    connect.transactions.debits(ODD)
    assert [r.url.raw_path.decode() for r in recorder.requests] == [
        f"/v2/accounts/{ODD_QUOTED}/transactions",
        f"/v2/accounts/{ODD_QUOTED}/credits",
        f"/v2/accounts/{ODD_QUOTED}/debits",
    ]


def test_async_transactions(async_connect: Connect[Any], recorder: Recorder) -> None:
    async def run() -> None:
        response = await async_connect.transactions.transactions(ACCOUNT, type="credit")
        assert response.status == "successful"
        await async_connect.transactions.credits(ACCOUNT)
        await async_connect.transactions.debits(ACCOUNT)

    asyncio.run(run())
    assert [(r.method, r.url.path) for r in recorder.requests] == [
        ("GET", f"/v2/accounts/{ACCOUNT}/transactions"),
        ("GET", f"/v2/accounts/{ACCOUNT}/credits"),
        ("GET", f"/v2/accounts/{ACCOUNT}/debits"),
    ]
    assert dict(recorder.requests[0].url.params) == {"type": "credit"}


# -- Statements ---------------------------------------------------------------


def test_statements(connect: Connect[Any], recorder: Recorder) -> None:
    connect.statements.statements(ACCOUNT, period="last12months", format="v2", realtime=True)
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == f"/v2/accounts/{ACCOUNT}/statement"
    assert recorder.last_query == {"period": "last12months", "format": "v2"}
    assert recorder.last.content == b""
    assert recorder.last.headers["x-realtime"] == "true"


def test_statements_optional_omitted(connect: Connect[Any], recorder: Recorder) -> None:
    connect.statements.statements(ACCOUNT, period="last6months")
    assert recorder.last_query == {"period": "last6months"}
    assert "x-realtime" not in recorder.last.headers


def test_statements_pdf_returns_job(connect: Connect[Any], recorder: Recorder) -> None:
    job = {"id": "2ojHeRva4Bfk9vvIuCuO", "status": "BUILDING", "path": "https://x/y.pdf"}
    recorder.status_code = 201
    recorder.json = {"status": "successful", "message": "ok", "data": job}
    response = connect.statements.statements(ACCOUNT, period="last3months", output="PDF")
    assert recorder.last_query == {"period": "last3months", "output": "PDF"}
    assert response.data == job


def test_poll_pdf_status(connect: Connect[Any], recorder: Recorder) -> None:
    connect.statements.poll_pdf_status(ACCOUNT, "2ojHeRva4Bfk9vvIuCuO")
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == f"/v2/accounts/{ACCOUNT}/statement/jobs/2ojHeRva4Bfk9vvIuCuO"
    assert recorder.last_query == {}
    assert recorder.last.content == b""


def test_statements_path_quoting(connect: Connect[Any], recorder: Recorder) -> None:
    connect.statements.statements(ODD, period="last1months")
    connect.statements.poll_pdf_status(account_id=ODD, job_id="j/1")
    assert [r.url.raw_path.decode().split("?")[0] for r in recorder.requests] == [
        f"/v2/accounts/{ODD_QUOTED}/statement",
        f"/v2/accounts/{ODD_QUOTED}/statement/jobs/j%2F1",
    ]


def test_async_statements(async_connect: Connect[Any], recorder: Recorder) -> None:
    async def run() -> None:
        response = await async_connect.statements.statements(ACCOUNT, period="last2months")
        assert response.status == "successful"
        await async_connect.statements.poll_pdf_status(ACCOUNT, "job1")

    asyncio.run(run())
    assert [(r.method, r.url.path) for r in recorder.requests] == [
        ("GET", f"/v2/accounts/{ACCOUNT}/statement"),
        ("GET", f"/v2/accounts/{ACCOUNT}/statement/jobs/job1"),
    ]


# -- Investments --------------------------------------------------------------


@pytest.mark.parametrize("name", ["assets", "earnings"])
def test_investments(connect: Connect[Any], recorder: Recorder, name: str) -> None:
    getattr(connect.investments, name)(ACCOUNT)
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == f"/v2/accounts/{ACCOUNT}/{name}"
    assert recorder.last_query == {}
    assert recorder.last.content == b""
    assert "x-realtime" not in recorder.last.headers


@pytest.mark.parametrize("name", ["assets", "earnings"])
def test_investments_path_quoting(connect: Connect[Any], recorder: Recorder, name: str) -> None:
    getattr(connect.investments, name)(account_id=ODD)
    assert recorder.last.url.raw_path.decode() == f"/v2/accounts/{ODD_QUOTED}/{name}"


def test_async_investments(async_connect: Connect[Any], recorder: Recorder) -> None:
    async def run() -> None:
        response = await async_connect.investments.assets(ACCOUNT)
        assert response.status == "successful"
        await async_connect.investments.earnings(ACCOUNT)

    asyncio.run(run())
    assert [(r.method, r.url.path) for r in recorder.requests] == [
        ("GET", f"/v2/accounts/{ACCOUNT}/assets"),
        ("GET", f"/v2/accounts/{ACCOUNT}/earnings"),
    ]


# -- Partners -----------------------------------------------------------------

SESSION = "sess_vmx9qk1qmwmw8tgmad460fg7"


def test_create_account_linking_session(connect: Connect[Any], recorder: Recorder) -> None:
    connect.partners.create_account_linking_session(
        customer=CUSTOMER,
        scope="financial_data",
        institution="5f2d08bf60b92e2888287704",
        auth_method="mobile_banking",
    )
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v2/connect/session"
    assert recorder.last_query == {}
    assert recorder.last_json == {
        "customer": CUSTOMER,
        "scope": "financial_data",
        "institution": "5f2d08bf60b92e2888287704",
        "auth_method": "mobile_banking",
    }
    assert "x-session-id" not in recorder.last.headers


def test_create_account_linking_session_optional_omitted(
    connect: Connect[Any], recorder: Recorder
) -> None:
    connect.partners.create_account_linking_session(customer=CUSTOMER, scope="financial_data")
    assert recorder.last_json == {"customer": CUSTOMER, "scope": "financial_data"}


def test_login(connect: Connect[Any], recorder: Recorder) -> None:
    connect.partners.login(session_id=SESSION, username="2000123456", password="secret")
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v2/connect/login"
    assert recorder.last_query == {}
    assert recorder.last_json == {"username": "2000123456", "password": "secret"}
    assert recorder.last.headers["x-session-id"] == SESSION


def test_partners_extra_bank_fields_go_through_options(
    connect: Connect[Any], recorder: Recorder
) -> None:
    extra: RequestOptions = {"body": {"pin": "1234"}}
    connect.partners.login(session_id=SESSION, username="u", password="p", options=extra)
    assert recorder.last_json == {"username": "u", "password": "p", "pin": "1234"}
    connect.partners.commit_session(session_id=SESSION, account_number="1", options=extra)
    assert recorder.last_json == {"accountNumber": "1", "pin": "1234"}


def test_commit_session(connect: Connect[Any], recorder: Recorder) -> None:
    connect.partners.commit_session(
        session_id=SESSION, account_number="2000123456", otp="123456", answer="dog"
    )
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v2/connect/commit"
    assert recorder.last_query == {}
    assert recorder.last_json == {"accountNumber": "2000123456", "otp": "123456", "answer": "dog"}
    assert recorder.last.headers["x-session-id"] == SESSION


def test_commit_session_optional_omitted(connect: Connect[Any], recorder: Recorder) -> None:
    connect.partners.commit_session(session_id=SESSION, account_number="2000123456")
    assert recorder.last_json == {"accountNumber": "2000123456"}


def test_reauth_session(connect: Connect[Any], recorder: Recorder) -> None:
    connect.partners.reauth_session(account=ACCOUNT)
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v2/connect/reauth/session"
    assert recorder.last_query == {}
    assert recorder.last_json == {"account": ACCOUNT}
    assert "x-session-id" not in recorder.last.headers


def test_reauth_session_takes_no_session_id(connect: Connect[Any]) -> None:
    with pytest.raises(TypeError):
        connect.partners.reauth_session(account=ACCOUNT, session_id=SESSION)  # type: ignore[call-arg]


def test_reauth_login(connect: Connect[Any], recorder: Recorder) -> None:
    connect.partners.reauth_login(session_id=SESSION, username="2000123456", password="secret")
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v2/connect/reauth/login"
    assert recorder.last_query == {}
    assert recorder.last_json == {"username": "2000123456", "password": "secret"}
    assert recorder.last.headers["x-session-id"] == SESSION


def test_retrieve_sandbox_credentials(connect: Connect[Any], recorder: Recorder) -> None:
    connect.partners.retrieve_sandbox_credentials(session_id=SESSION)
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == "/v2/connect/sandbox"
    assert recorder.last_query == {}
    assert recorder.last.content == b""
    assert recorder.last.headers["x-session-id"] == SESSION


def test_async_partners(async_connect: Connect[Any], recorder: Recorder) -> None:
    async def run() -> None:
        partners = async_connect.partners
        response = await partners.create_account_linking_session(
            customer=CUSTOMER, scope="financial_data"
        )
        assert response.status == "successful"
        await partners.login(session_id=SESSION, username="u", password="p")
        await partners.commit_session(session_id=SESSION, account_number="1")
        await partners.reauth_session(account=ACCOUNT)
        await partners.reauth_login(session_id=SESSION, username="u", password="p")
        await partners.retrieve_sandbox_credentials(session_id=SESSION)

    asyncio.run(run())
    assert [(r.method, r.url.path) for r in recorder.requests] == [
        ("POST", "/v2/connect/session"),
        ("POST", "/v2/connect/login"),
        ("POST", "/v2/connect/commit"),
        ("POST", "/v2/connect/reauth/session"),
        ("POST", "/v2/connect/reauth/login"),
        ("GET", "/v2/connect/sandbox"),
    ]
    assert recorder.requests[1].headers["x-session-id"] == SESSION


@pytest.mark.parametrize("failure", [503, httpx.ConnectError])
def test_job_starting_gets_are_never_retried(failure: Any) -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.url.path)
        if isinstance(failure, int):
            return httpx.Response(failure, json={"message": "busy"})
        raise failure("boom", request=request)

    client = make_client(handler, max_retries=3)
    client._transport._sleep = lambda seconds: None
    with pytest.raises(MonoError):
        client.connect.accounts.income(ACCOUNT)
    with pytest.raises(MonoError):
        client.connect.enrichment.statement_insights(ACCOUNT)
    assert calls == [f"/v2/accounts/{ACCOUNT}/income", f"/v2/accounts/{ACCOUNT}/statement/insights"]
    # an ordinary GET on the same client is retried
    with pytest.raises(MonoError):
        client.connect.accounts.income_records(ACCOUNT)
    assert len(calls) == 2 + 4
