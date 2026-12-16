from __future__ import annotations

import asyncio

import pytest

from mono import AsyncMono, Mono
from mono.resources.telco import Telco
from tests.conftest import Recorder


def make(client: Mono) -> Telco:  # type: ignore[type-arg]
    return Telco(client._transport)


def test_telco_balances(client: Mono, recorder: Recorder) -> None:
    recorder.json = [{"_id": "b1", "name": "Main Balance", "type": "currency", "value": 7659}]
    response = make(client).telco_balances("acc_1")
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == "/v2/accounts/acc_1/balances"
    assert recorder.last_query == {}
    assert recorder.last.content == b""
    assert response.raw == recorder.json


def test_telco_details(client: Mono, recorder: Recorder) -> None:
    make(client).telco_details("acc_1")
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == "/v2/accounts/acc_1"
    assert recorder.last_query == {}
    assert recorder.last.content == b""


def test_telco_identity(client: Mono, recorder: Recorder) -> None:
    make(client).telco_identity("acc_1")
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == "/v2/accounts/acc_1/identity"
    assert recorder.last_query == {}
    assert recorder.last.content == b""


def test_telco_login(client: Mono, recorder: Recorder) -> None:
    make(client).telco_login(phone="08012345678", provider="airtel")
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v2/telecom/auth"
    assert recorder.last_query == {}
    assert recorder.last_json == {"provider": "airtel", "phone": "08012345678"}
    assert "x-session-id" not in recorder.last.headers


def test_telco_otp_verification(client: Mono, recorder: Recorder) -> None:
    make(client).telco_otp_verification(otp="123456", session_id="4YM7TXtvU1viUWFH")
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v2/telecom/verify"
    assert recorder.last_query == {}
    assert recorder.last_json == {"otp": "123456"}
    assert recorder.last.headers["x-session-id"] == "4YM7TXtvU1viUWFH"


def test_telco_token_exchange(client: Mono, recorder: Recorder) -> None:
    recorder.json = {"id": "5f171a530295e231abca1153"}
    response = make(client).telco_token_exchange(code="code_AwEo6hTHJtUiKE99r1ca")
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v2/accounts/auth"
    assert recorder.last_query == {}
    assert recorder.last_json == {"code": "code_AwEo6hTHJtUiKE99r1ca"}
    assert "x-session-id" not in recorder.last.headers
    assert response.raw == {"id": "5f171a530295e231abca1153"}


def test_telco_transactions(client: Mono, recorder: Recorder) -> None:
    make(client).telco_transactions(
        "acc_1",
        start="01-10-2020",
        end="07-10-2020",
        narration="VTU",
        type="debit",
        paginate=False,
        limit=20,
        page=2,
    )
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == "/v2/accounts/acc_1/transactions"
    assert recorder.last_query == {
        "start": "01-10-2020",
        "end": "07-10-2020",
        "narration": "VTU",
        "type": "debit",
        "paginate": "false",
        "limit": "20",
        "page": "2",
    }
    assert recorder.last.content == b""
    assert "x-realtime" not in recorder.last.headers


def test_telco_transactions_omits_none(client: Mono, recorder: Recorder) -> None:
    make(client).telco_transactions("acc_1")
    assert recorder.last_query == {}
    make(client).telco_transactions("acc_1", paginate=True)
    assert recorder.last_query == {"paginate": "true"}


@pytest.mark.parametrize(
    ("method", "expected"),
    [
        ("telco_balances", b"/v2/accounts/a%2Fb%20c/balances"),
        ("telco_details", b"/v2/accounts/a%2Fb%20c"),
        ("telco_identity", b"/v2/accounts/a%2Fb%20c/identity"),
        ("telco_transactions", b"/v2/accounts/a%2Fb%20c/transactions"),
    ],
)
def test_account_id_is_quoted(
    client: Mono, recorder: Recorder, method: str, expected: bytes
) -> None:
    getattr(make(client), method)("a/b c")
    assert recorder.last.url.raw_path == expected


def test_telco_options(client: Mono, recorder: Recorder) -> None:
    make(client).telco_login(
        phone="1", provider="mtn", options={"body": {"extra": 1}, "headers": {"x-a": "1"}}
    )
    assert recorder.last_json == {"provider": "mtn", "phone": "1", "extra": 1}
    assert recorder.last.headers["x-a"] == "1"


def test_async_telco(async_client: AsyncMono, recorder: Recorder) -> None:
    telco = Telco(async_client._transport)

    async def run() -> None:
        response = await telco.telco_otp_verification(otp="123456", session_id="sess")
        assert response.status == "successful"
        await telco.telco_transactions("acc_1", limit=5)

    asyncio.run(run())
    assert [r.method for r in recorder.requests] == ["POST", "GET"]
    assert recorder.requests[0].url.path == "/v2/telecom/verify"
    assert recorder.requests[0].headers["x-session-id"] == "sess"
    assert recorder.last_query == {"limit": "5"}
