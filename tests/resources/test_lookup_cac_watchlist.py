from __future__ import annotations

import asyncio
from typing import Any

import pytest

from mono import AsyncMono, Mono, MonoResponse
from mono.resources.lookup import Cac, Lookup, Watchlist
from tests.conftest import Recorder, make_async_client, make_client

PDF = b"%PDF-1.4 fake\n%%EOF"


@pytest.fixture
def cac(client: Mono) -> Cac[MonoResponse]:
    return Lookup(client._transport).cac


@pytest.fixture
def watchlist(client: Mono) -> Watchlist[MonoResponse]:
    return Lookup(client._transport).watchlist


# -- CAC ---------------------------------------------------------------------


def test_lookup_a_business(cac: Cac[MonoResponse], recorder: Recorder) -> None:
    cac.lookup_a_business(search="mono", exact=True)
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == "/v3/lookup/cac"
    assert recorder.last_query == {"search": "mono", "exact": "true"}
    assert recorder.last.content == b""


def test_lookup_a_business_exact_omitted(cac: Cac[MonoResponse], recorder: Recorder) -> None:
    cac.lookup_a_business(search="mono")
    assert recorder.last_query == {"search": "mono"}
    cac.lookup_a_business(search="mono", exact=False)
    assert recorder.last_query == {"search": "mono", "exact": "false"}


CAC_COMPANY_ROUTES = [
    ("lookup_shareholder_details", "/v3/lookup/cac/company/{}"),
    ("lookup_the_directors", "/v3/lookup/cac/company/{}/directors"),
    ("lookup_a_secretary", "/v3/lookup/cac/company/{}/secretary"),
    ("lookup_persons_with_significant_control", "/v3/lookup/cac/company/{}/psc"),
    ("cac_status_report", "/v3/lookup/cac/company/{}/status-report"),
    ("lookup_change_of_name", "/v3/lookup/cac/company/{}/change-of-name"),
    ("lookup_previous_address", "/v3/lookup/cac/company/{}/previous-address"),
]


@pytest.mark.parametrize(("name", "template"), CAC_COMPANY_ROUTES)
def test_cac_company_routes(
    cac: Cac[MonoResponse], recorder: Recorder, name: str, template: str
) -> None:
    getattr(cac, name)("1234567")
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == template.format("1234567")
    assert recorder.last_query == {}
    assert recorder.last.content == b""
    expected_accept = PDF_ACCEPT if name == "cac_status_report" else "application/json"
    assert recorder.last.headers["accept"] == expected_accept
    assert "x-session-id" not in recorder.last.headers


@pytest.mark.parametrize(("name", "template"), CAC_COMPANY_ROUTES)
def test_cac_company_routes_quoted(
    cac: Cac[MonoResponse], recorder: Recorder, name: str, template: str
) -> None:
    getattr(cac, name)(company_id="a/b c")
    assert recorder.last.url.raw_path == template.format("a%2Fb%20c").encode()


def test_lookup_company_profile(cac: Cac[MonoResponse], recorder: Recorder) -> None:
    cac.lookup_company_profile("3333333")
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == "/v3/lookup/cac/profile/3333333"
    assert recorder.last_query == {}
    assert recorder.last.content == b""


def test_lookup_company_profile_quoted(cac: Cac[MonoResponse], recorder: Recorder) -> None:
    cac.lookup_company_profile(rc_number="RC/12 3")
    assert recorder.last.url.raw_path == b"/v3/lookup/cac/profile/RC%2F12%203"


def test_cac_status_report_pdf() -> None:
    recorder = Recorder(content=PDF, headers={"content-type": "application/pdf"})
    cac = Lookup(make_client(recorder)._transport).cac
    response = cac.cac_status_report("1234567")
    assert recorder.last.url.path == "/v3/lookup/cac/company/1234567/status-report"
    assert response.raw is None
    assert response.content == PDF


def test_async_cac(async_client: AsyncMono, recorder: Recorder) -> None:
    cac = Lookup(async_client._transport).cac

    async def run() -> None:
        response = await cac.lookup_a_business(search="mono")
        assert response.status == "successful"
        await cac.lookup_the_directors("9")

    asyncio.run(run())
    assert [r.url.path for r in recorder.requests] == [
        "/v3/lookup/cac",
        "/v3/lookup/cac/company/9/directors",
    ]


# -- Watchlist ---------------------------------------------------------------

INDIVIDUAL: dict[str, Any] = {
    "type": "individual",
    "name": "Amina Kolade",
    "date_of_birth": "1941-08-17",
    "gender": "female",
    "bvn": "22300000000",
    "country": "ng",
}
ENTITY: dict[str, Any] = {"type": "entity", "name": "Rosneft", "address": "russia", "country": "ru"}


@pytest.mark.parametrize(
    ("name", "route"),
    [
        ("submit_screening", "/v3/lookup/watchlist"),
        ("start_monitoring", "/v3/lookup/watchlist/monitor"),
    ],
)
def test_screening_bodies(
    watchlist: Watchlist[MonoResponse], recorder: Recorder, name: str, route: str
) -> None:
    getattr(watchlist, name)(**INDIVIDUAL)
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == route
    assert recorder.last_query == {}
    assert recorder.last_json == INDIVIDUAL
    # optional fields are dropped when None
    getattr(watchlist, name)(**ENTITY)
    assert recorder.last.url.path == route
    assert recorder.last_json == ENTITY


both_screening_methods = pytest.mark.parametrize("name", ["submit_screening", "start_monitoring"])


def without(arguments: dict[str, Any], *names: str) -> dict[str, Any]:
    return {name: value for name, value in arguments.items() if name not in names}


@both_screening_methods
@pytest.mark.parametrize(
    ("complete", "missing"),
    [
        (INDIVIDUAL, ["date_of_birth"]),
        (INDIVIDUAL, ["gender"]),
        (INDIVIDUAL, ["date_of_birth", "gender"]),
        (ENTITY, ["address"]),
    ],
)
def test_screening_required_fields(
    watchlist: Watchlist[MonoResponse],
    recorder: Recorder,
    name: str,
    complete: dict[str, Any],
    missing: list[str],
) -> None:
    arguments = without(complete, *missing)
    with pytest.raises(ValueError) as excinfo:
        getattr(watchlist, name)(**arguments)
    assert str(excinfo.value) == (
        f'{name} is missing {", ".join(missing)} (required when type is "{complete["type"]}")'
    )
    assert recorder.requests == []

    body = {field: complete[field] for field in missing}
    getattr(watchlist, name)(**arguments, options={"body": body})
    assert recorder.last_json == complete


@both_screening_methods
def test_screening_unknown_type_is_not_checked(
    watchlist: Watchlist[MonoResponse], recorder: Recorder, name: str
) -> None:
    arguments = {"type": "Individual", "name": "Amina Kolade", "country": "ng"}
    getattr(watchlist, name)(**arguments)
    assert recorder.last_json == arguments


@both_screening_methods
def test_async_screening_missing_field_raises_at_call_time(recorder: Recorder, name: str) -> None:
    client = make_async_client(recorder)
    with pytest.raises(ValueError, match="is missing address "):
        getattr(client.lookup.watchlist, name)(**without(ENTITY, "address"))  # no await
    assert recorder.requests == []


def test_batch_screening(watchlist: Watchlist[MonoResponse], recorder: Recorder) -> None:
    watchlist.batch_screening(entries=[INDIVIDUAL, ENTITY])
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v3/lookup/watchlist/batch"
    assert recorder.last_query == {}
    assert recorder.last_json == {"entries": [INDIVIDUAL, ENTITY]}


def test_batch_screening_entries_sent_as_is(
    watchlist: Watchlist[MonoResponse], recorder: Recorder
) -> None:
    watchlist.batch_screening(entries=({"type": "entity", "bvn": None},))
    assert recorder.last_json == {"entries": [{"type": "entity", "bvn": None}]}


WATCHLIST_ID_ROUTES = [
    ("get_screening_result", "GET", "/v3/lookup/watchlist/{}", "screening_id"),
    ("get_screening_report", "GET", "/v3/lookup/watchlist/{}/report", "screening_id"),
    ("get_audit_log", "GET", "/v3/lookup/watchlist/{}/audit-log", "screening_id"),
    ("stop_monitoring", "DELETE", "/v3/lookup/watchlist/monitor/{}", "monitor_id"),
]


@pytest.mark.parametrize(("name", "method", "template", "param"), WATCHLIST_ID_ROUTES)
def test_watchlist_id_routes(
    watchlist: Watchlist[MonoResponse],
    recorder: Recorder,
    name: str,
    method: str,
    template: str,
    param: str,
) -> None:
    getattr(watchlist, name)("aml_scr_1")
    assert recorder.last.method == method
    assert recorder.last.url.path == template.format("aml_scr_1")
    assert recorder.last_query == {}
    assert recorder.last.content == b""
    expected_accept = PDF_ACCEPT if name == "get_screening_report" else "application/json"
    assert recorder.last.headers["accept"] == expected_accept
    getattr(watchlist, name)(**{param: "a/b c"})
    assert recorder.last.url.raw_path == template.format("a%2Fb%20c").encode()


def test_get_screening_report_pdf() -> None:
    recorder = Recorder(content=PDF, headers={"content-type": "application/pdf"})
    watchlist = Lookup(make_client(recorder)._transport).watchlist
    response = watchlist.get_screening_report("aml_scr_1")
    assert recorder.last.url.path == "/v3/lookup/watchlist/aml_scr_1/report"
    assert response.raw is None
    assert response.content == PDF


def test_async_watchlist(async_client: AsyncMono, recorder: Recorder) -> None:
    watchlist = Lookup(async_client._transport).watchlist

    async def run() -> None:
        response = await watchlist.submit_screening(**ENTITY)
        assert response.status == "successful"
        await watchlist.stop_monitoring("aml_scr_1")

    asyncio.run(run())
    assert [(r.method, r.url.path) for r in recorder.requests] == [
        ("POST", "/v3/lookup/watchlist"),
        ("DELETE", "/v3/lookup/watchlist/monitor/aml_scr_1"),
    ]


PDF_ACCEPT = "application/pdf, application/json"


def test_pdf_endpoints_send_pdf_accept_header(client: Mono, recorder: Recorder) -> None:
    lookup = Lookup(client._transport)
    lookup.cac.cac_status_report("1234567")
    assert recorder.last.headers.get_list("accept") == [PDF_ACCEPT]
    lookup.watchlist.get_screening_report("aml_scr_1")
    assert recorder.last.headers.get_list("accept") == [PDF_ACCEPT]
    # options still win over the per-method header
    lookup.cac.cac_status_report("1234567", options={"headers": {"accept": "application/pdf"}})
    assert recorder.last.headers.get_list("accept") == ["application/pdf"]
