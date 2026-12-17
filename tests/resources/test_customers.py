from __future__ import annotations

import asyncio

from mono import AsyncMono, Mono
from mono.resources.customers import Customers
from tests.conftest import Recorder

IDENTITY = {"type": "bvn", "number": "0123456789011"}


def make(client: Mono) -> Customers:  # type: ignore[type-arg]
    return Customers(client._transport)


def test_create_a_customer_individual(client: Mono, recorder: Recorder) -> None:
    recorder.json = {"status": "successful", "message": "ok", "data": {"id": "c1"}}
    response = make(client).create_a_customer_individual(
        email="samuel@olamide.com",
        first_name="Samuel",
        last_name="Olamide",
        address="23 shittu animashaun street",
        phone="08012345678",
        identity=IDENTITY,
    )
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v2/customers"
    assert recorder.last_query == {}
    assert recorder.last_json == {
        "identity": {"type": "bvn", "number": "0123456789011"},
        "email": "samuel@olamide.com",
        "type": "individual",
        "first_name": "Samuel",
        "last_name": "Olamide",
        "address": "23 shittu animashaun street",
        "phone": "08012345678",
    }
    assert response.data == {"id": "c1"}


def test_create_a_customer_business(client: Mono, recorder: Recorder) -> None:
    make(client).create_a_customer_business(
        email="only@nomo.co",
        business_name="Nomo Global Systems",
        address="1 Nomo Street, Yaba",
        phone="01042658500",
        identity={"type": "bvn", "number": "12461501556"},
    )
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v2/customers"
    assert recorder.last_query == {}
    assert recorder.last_json == {
        "identity": {"type": "bvn", "number": "12461501556"},
        "email": "only@nomo.co",
        "type": "business",
        "business_name": "Nomo Global Systems",
        "address": "1 Nomo Street, Yaba",
        "phone": "01042658500",
    }


def test_create_a_customer_date_of_birth(client: Mono, recorder: Recorder) -> None:
    customers = make(client)
    common = {"email": "a@b.co", "address": "A", "phone": "1", "date_of_birth": "1990-04-12"}
    customers.create_a_customer_individual(
        first_name="Samuel", last_name="Olamide", identity=IDENTITY, **common
    )
    assert recorder.last_json["date_of_birth"] == "1990-04-12"
    customers.create_a_customer_business(business_name="B", identity=IDENTITY, **common)
    assert recorder.last_json["date_of_birth"] == "1990-04-12"


def test_retrieve_a_customer(client: Mono, recorder: Recorder) -> None:
    make(client).retrieve_a_customer("6578295bbf09b0a505bc567c")
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == "/v2/customers/6578295bbf09b0a505bc567c"
    assert recorder.last_query == {}
    assert recorder.last.content == b""


def test_customer_id_is_quoted(client: Mono, recorder: Recorder) -> None:
    customers = make(client)
    customers.retrieve_a_customer("a/b c")
    assert recorder.last.url.raw_path == b"/v2/customers/a%2Fb%20c"
    customers.delete_a_customer("a/b")
    assert recorder.last.url.raw_path == b"/v2/customers/a%2Fb"
    customers.update_a_customer("a/b", phone="1")
    assert recorder.last.url.raw_path == b"/v2/customers/a%2Fb"
    customers.get_all_customer_transactions("a/b", period="last12months", page=1)
    assert recorder.last.url.raw_path.startswith(b"/v2/customers/a%2Fb/transactions?")


def test_list_all_customers(client: Mono, recorder: Recorder) -> None:
    make(client).list_all_customers(page=2, phone="08011223366", email="a@b.co")
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == "/v2/customers"
    assert recorder.last_query == {"page": "2", "phone": "08011223366", "email": "a@b.co"}
    assert recorder.last.content == b""


def test_list_all_customers_omits_none(client: Mono, recorder: Recorder) -> None:
    make(client).list_all_customers()
    assert recorder.last.url.path == "/v2/customers"
    assert recorder.last_query == {}


def test_get_all_customer_transactions(client: Mono, recorder: Recorder) -> None:
    make(client).get_all_customer_transactions(
        "cust_1", period="last12months", page=1, account="acc_1"
    )
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == "/v2/customers/cust_1/transactions"
    assert recorder.last_query == {"period": "last12months", "page": "1", "account": "acc_1"}
    assert recorder.last.content == b""


def test_get_all_customer_transactions_omits_account(client: Mono, recorder: Recorder) -> None:
    make(client).get_all_customer_transactions("cust_1", period="last5months", page=4)
    assert recorder.last_query == {"period": "last5months", "page": "4"}


def test_fetch_all_linked_accounts(client: Mono, recorder: Recorder) -> None:
    make(client).fetch_all_linked_accounts(
        account_number="2002451234", page=2, name="OLAMIDE", institution="5f2d08bf60b92e2888287704"
    )
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == "/v2/accounts"
    assert recorder.last_query == {
        "account_number": "2002451234",
        "page": "2",
        "name": "OLAMIDE",
        "institution": "5f2d08bf60b92e2888287704",
    }
    assert recorder.last.content == b""


def test_fetch_all_linked_accounts_omits_none(client: Mono, recorder: Recorder) -> None:
    make(client).fetch_all_linked_accounts()
    assert recorder.last.url.path == "/v2/accounts"
    assert recorder.last_query == {}


def test_update_a_customer(client: Mono, recorder: Recorder) -> None:
    make(client).update_a_customer(
        "cust_1",
        address="1 Nomo Street",
        phone="01042658500",
        type="individual",
        first_name="Samuel",
        last_name="Olamide",
        business_name="Nomo",
        identity=IDENTITY,
    )
    assert recorder.last.method == "PATCH"
    assert recorder.last.url.path == "/v2/customers/cust_1"
    assert recorder.last_query == {}
    assert recorder.last_json == {
        "identity": {"type": "bvn", "number": "0123456789011"},
        "address": "1 Nomo Street",
        "phone": "01042658500",
        "type": "individual",
        "first_name": "Samuel",
        "last_name": "Olamide",
        "business_name": "Nomo",
    }


def test_update_a_customer_omits_none(client: Mono, recorder: Recorder) -> None:
    make(client).update_a_customer("cust_1", type="business", business_name="Nomo")
    assert recorder.last_json == {"type": "business", "business_name": "Nomo"}


def test_delete_a_customer(client: Mono, recorder: Recorder) -> None:
    make(client).delete_a_customer("cust_1")
    assert recorder.last.method == "DELETE"
    assert recorder.last.url.path == "/v2/customers/cust_1"
    assert recorder.last_query == {}
    assert recorder.last.content == b""


def test_customers_options(client: Mono, recorder: Recorder) -> None:
    make(client).list_all_customers(page=1, options={"query": {"page": 3}, "headers": {"x-a": "1"}})
    assert recorder.last_query == {"page": "3"}
    assert recorder.last.headers["x-a"] == "1"


def test_async_customers(async_client: AsyncMono, recorder: Recorder) -> None:
    customers = Customers(async_client._transport)

    async def run() -> None:
        response = await customers.retrieve_a_customer("cust_1")
        assert response.status == "successful"
        await customers.create_a_customer_business(
            email="a@b.co", business_name="B", address="A", phone="1", identity=IDENTITY
        )

    asyncio.run(run())
    assert [r.method for r in recorder.requests] == ["GET", "POST"]
    assert recorder.requests[0].url.path == "/v2/customers/cust_1"
    assert recorder.last_json["type"] == "business"
