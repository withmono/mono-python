from __future__ import annotations

import asyncio
import io

import pytest

from mono import AsyncMono, Mono
from mono.resources.connect.enrichment import Enrichment
from tests.conftest import Recorder

CSV = b"type,narration\ndebit,POS purchase\n"


def make(client: Mono) -> Enrichment:  # type: ignore[type-arg]
    return Enrichment(client._transport)


def assert_multipart_file(recorder: Recorder, filename: str) -> None:
    assert recorder.last.headers["content-type"].startswith("multipart/form-data; boundary=")
    body = recorder.last.content
    assert f'name="file"; filename="{filename}"'.encode() in body
    assert CSV in body
    assert recorder.last_json is None


def test_transaction_categorisation(client: Mono, recorder: Recorder) -> None:
    recorder.json = {
        "status": "processing",
        "message": "m",
        "data": {"jobId": "j1", "jobStatus": "processing"},
    }
    response = make(client).transaction_categorisation("acc_1")
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v2/accounts/acc_1/transactions/categorise"
    assert recorder.last_query == {}
    assert recorder.last.content == b""
    assert "x-realtime" not in recorder.last.headers
    assert response.data == {"jobId": "j1", "jobStatus": "processing"}


def test_transaction_categorisation_upload_bytes(client: Mono, recorder: Recorder) -> None:
    make(client).transaction_categorisation_upload(file=CSV)
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v2/enrichments/transaction-categorisation"
    assert recorder.last_query == {}
    assert_multipart_file(recorder, "upload")


def test_transaction_categorisation_upload_tuple(client: Mono, recorder: Recorder) -> None:
    make(client).transaction_categorisation_upload(file=("txns.csv", CSV, "text/csv"))
    assert_multipart_file(recorder, "txns.csv")
    assert b"Content-Type: text/csv" in recorder.last.content


def test_transaction_metadata(client: Mono, recorder: Recorder) -> None:
    make(client).transaction_metadata("acc_1")
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v2/accounts/acc_1/transactions/metadata"
    assert recorder.last_query == {}
    assert recorder.last.content == b""


def test_transaction_metadata_upload_file_object(client: Mono, recorder: Recorder) -> None:
    make(client).transaction_metadata_upload(file=("txns.csv", io.BytesIO(CSV)))
    assert recorder.last.method == "POST"
    assert recorder.last.url.path == "/v2/enrichments/transaction-metadata"
    assert recorder.last_query == {}
    assert_multipart_file(recorder, "txns.csv")


def test_transaction_metadata_upload_bytes(client: Mono, recorder: Recorder) -> None:
    make(client).transaction_metadata_upload(file=CSV)
    assert_multipart_file(recorder, "upload")


def test_statement_insights(client: Mono, recorder: Recorder) -> None:
    make(client).statement_insights("acc_1")
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == "/v2/accounts/acc_1/statement/insights"
    assert recorder.last_query == {}
    assert recorder.last.content == b""


def test_enrichment_records(client: Mono, recorder: Recorder) -> None:
    make(client).enrichment_records("job_1", page=2)
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == "/v2/enrichments/record/job_1"
    assert recorder.last_query == {"page": "2"}
    assert recorder.last.content == b""


def test_job_tracker(client: Mono, recorder: Recorder) -> None:
    make(client).job_tracker("job_1")
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == "/v2/accounts/jobs/job_1"
    assert recorder.last_query == {}
    assert recorder.last.content == b""


def test_statement_insights_records(client: Mono, recorder: Recorder) -> None:
    make(client).statement_insights_records("acc_1", page=3)
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == "/v2/enrichments/acc_1/statement-insights/records"
    assert recorder.last_query == {"page": "3"}
    assert recorder.last.content == b""


def test_transaction_categorisation_records(client: Mono, recorder: Recorder) -> None:
    make(client).transaction_categorisation_records(page=2)
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == "/v1/enrichments/transaction-categorisation/records"
    assert recorder.last_query == {"page": "2"}
    assert recorder.last.content == b""


def test_transaction_metadata_records(client: Mono, recorder: Recorder) -> None:
    make(client).transaction_metadata_records(page=2)
    assert recorder.last.method == "GET"
    assert recorder.last.url.path == "/v1/enrichments/transaction-metadata/records"
    assert recorder.last_query == {"page": "2"}
    assert recorder.last.content == b""


def test_records_omit_page_when_none(client: Mono, recorder: Recorder) -> None:
    enrichment = make(client)
    enrichment.enrichment_records("job_1")
    enrichment.statement_insights_records("acc_1")
    enrichment.transaction_categorisation_records()
    enrichment.transaction_metadata_records()
    assert [dict(r.url.params) for r in recorder.requests] == [{}, {}, {}, {}]


@pytest.mark.parametrize(
    ("method", "expected"),
    [
        ("transaction_categorisation", b"/v2/accounts/a%2Fb%20c/transactions/categorise"),
        ("transaction_metadata", b"/v2/accounts/a%2Fb%20c/transactions/metadata"),
        ("statement_insights", b"/v2/accounts/a%2Fb%20c/statement/insights"),
        ("enrichment_records", b"/v2/enrichments/record/a%2Fb%20c"),
        ("job_tracker", b"/v2/accounts/jobs/a%2Fb%20c"),
        ("statement_insights_records", b"/v2/enrichments/a%2Fb%20c/statement-insights/records"),
    ],
)
def test_path_segments_are_quoted(
    client: Mono, recorder: Recorder, method: str, expected: bytes
) -> None:
    getattr(make(client), method)("a/b c")
    assert recorder.last.url.raw_path == expected


def test_enrichment_options(client: Mono, recorder: Recorder) -> None:
    make(client).job_tracker("job_1", options={"headers": {"x-a": "1"}})
    assert recorder.last.headers["x-a"] == "1"


def test_async_enrichment(async_client: AsyncMono, recorder: Recorder) -> None:
    enrichment = Enrichment(async_client._transport)

    async def run() -> None:
        response = await enrichment.job_tracker("job_1")
        assert response.status == "successful"
        await enrichment.transaction_categorisation_upload(file=("txns.csv", CSV, "text/csv"))

    asyncio.run(run())
    assert [r.method for r in recorder.requests] == ["GET", "POST"]
    assert recorder.requests[0].url.path == "/v2/accounts/jobs/job_1"
    assert recorder.last.url.path == "/v2/enrichments/transaction-categorisation"
    assert_multipart_file(recorder, "txns.csv")
