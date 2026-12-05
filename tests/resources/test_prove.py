from __future__ import annotations

import asyncio

import pytest

from mono import AsyncMono, Mono, MonoResponse
from mono.resources.prove import Prove
from tests.conftest import Recorder

CUSTOMER = {
    "name": "Samuel Olamide",
    "phone": "08100110000",
    "address": "Lagos State",
    "email": "samuel@neem.co",
    "identity": {"number": "12345678901", "type": "bvn"},
}


@pytest.fixture
def prove(client: Mono) -> Prove[MonoResponse]:
    return Prove(client._transport)


def test_initiate_prove(prove: Prove[MonoResponse], recorder: Recorder) -> None:
    prove.initiate_prove(
        customer=CUSTOMER,
        reference="refId001",
        kyc_level="custom",
        identities=["bvn", "address"],
        redirect_url="http://mono.co",
        bank_accounts=False,
    )
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v1/prove/initiate"
    assert recorder.last_query == {}
    assert recorder.last_json == {
        "customer": CUSTOMER,
        "reference": "refId001",
        "redirect_url": "http://mono.co",
        "kyc_level": "custom",
        "identities": ["bvn", "address"],
        "bank_accounts": False,
    }


def test_initiate_prove_optionals_omitted(prove: Prove[MonoResponse], recorder: Recorder) -> None:
    customer = {"name": "Samuel Olamide", "phone": "08100110000"}
    prove.initiate_prove(customer=customer, reference="r1", kyc_level="tier_1")
    assert recorder.last_json == {"customer": customer, "reference": "r1", "kyc_level": "tier_1"}


def test_fetch_customer_details(prove: Prove[MonoResponse], recorder: Recorder) -> None:
    prove.fetch_customer_details("ref-9")
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == "/v1/prove/customers/ref-9"
    assert recorder.last_query == {}
    assert recorder.last.content == b""


def test_fetch_all_shared_customers_details(prove: Prove[MonoResponse], recorder: Recorder) -> None:
    prove.fetch_all_shared_customers_details(page=2, include_identity_images=True)
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == "/v1/prove/customers"
    assert recorder.last_query == {"page": "2", "include_identity_images": "true"}
    assert recorder.last.content == b""


def test_fetch_all_shared_customers_details_no_params(
    prove: Prove[MonoResponse], recorder: Recorder
) -> None:
    prove.fetch_all_shared_customers_details()
    assert recorder.last.url.path == "/v1/prove/customers"
    assert recorder.last_query == {}


def test_blacklist_customer(prove: Prove[MonoResponse], recorder: Recorder) -> None:
    prove.blacklist_customer(reference="ref-9", reason="Legal Violations", code="101")
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v1/prove/customers/blacklist"
    assert recorder.last_query == {}
    assert recorder.last_json == {"reference": "ref-9", "reason": "Legal Violations", "code": "101"}


def test_whitelist_customer(prove: Prove[MonoResponse], recorder: Recorder) -> None:
    prove.whitelist_customer(reference="ref-9")
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v1/prove/customers/whitelist"
    assert recorder.last_query == {}
    assert recorder.last_json == {"reference": "ref-9"}


def test_revoke_data_access(prove: Prove[MonoResponse], recorder: Recorder) -> None:
    prove.revoke_data_access("ref-9")
    assert recorder.last.method == "DELETE"
    assert recorder.last.url.path == "/v1/prove/customers/ref-9"
    assert recorder.last_query == {}
    assert recorder.last.content == b""


@pytest.mark.parametrize("name", ["fetch_customer_details", "revoke_data_access"])
def test_reference_quoted(prove: Prove[MonoResponse], recorder: Recorder, name: str) -> None:
    getattr(prove, name)(reference="a/b c")
    assert recorder.last.url.raw_path == b"/v1/prove/customers/a%2Fb%20c"
    with pytest.raises(ValueError):
        getattr(prove, name)("")


def test_async_prove(async_client: AsyncMono, recorder: Recorder) -> None:
    prove = Prove(async_client._transport)

    async def run() -> None:
        response = await prove.whitelist_customer(reference="ref-9")
        assert response.status == "successful"
        await prove.revoke_data_access("ref-9")

    asyncio.run(run())
    assert [(r.method, r.url.path) for r in recorder.requests] == [
        ("POST", "/v1/prove/customers/whitelist"),
        ("DELETE", "/v1/prove/customers/ref-9"),
    ]
