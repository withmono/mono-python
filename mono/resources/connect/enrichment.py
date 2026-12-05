"""Connect data enrichment operations."""

from __future__ import annotations

from typing import IO, Optional, Union

from ..._transport import R, RequestOptions
from ..._utils import clean, path
from .._base import Resource

_FileContent = Union[bytes, IO[bytes]]
UploadFile = Union[
    _FileContent,
    tuple[Optional[str], _FileContent],
    tuple[Optional[str], _FileContent, Optional[str]],
]
"""A CSV upload: raw bytes, a binary file object, or a ``(filename, content[, content_type])``
tuple, exactly as accepted by ``httpx`` for a multipart file."""


class Enrichment(Resource[R]):
    """Data Enrichment endpoints (https://docs.mono.co/api/bank-data/enrichment).

    The enrichment operations (categorisation, metadata, statement insights) are asynchronous:
    they answer ``status="processing"`` with ``data.jobId`` and the result is announced by
    webhook (``mono.events.transaction_categorisation``, ``mono.events.transaction_metadata``,
    ``mono.events.statement_insights``). The app must have a webhook configured. Use
    :meth:`job_tracker` for the job state and the ``*_records`` methods for results.
    """

    def transaction_categorisation(
        self, account_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Transaction Categorisation.

        ``POST /v2/accounts/{id}/transactions/categorise``

        Docs: https://docs.mono.co/api/bank-data/enrichment/transaction-categorisation

        Starts an asynchronous job; once the webhook arrives, fetch the account's
        transactions again to read their categories.
        """
        return self._request(
            "POST", path("/v2/accounts/{}/transactions/categorise", account_id), options=options
        )

    def transaction_categorisation_upload(
        self, *, file: UploadFile, options: Optional[RequestOptions] = None
    ) -> R:
        """Transaction Categorisation (Upload).

        ``POST /v2/enrichments/transaction-categorisation``

        Docs: https://docs.mono.co/api/bank-data/enrichment/transaction-categorisation-upload

        Starts an asynchronous job; read results with
        :meth:`transaction_categorisation_records`.

        Args:
            file: CSV with ``type`` (credit or debit) and ``narration`` columns, as bytes, a
                binary file object or a ``(filename, content, content_type)`` tuple. Sent as
                the multipart part ``file``.
        """
        return self._request(
            "POST",
            "/v2/enrichments/transaction-categorisation",
            files={"file": file},
            options=options,
        )

    def transaction_metadata(
        self, account_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Transaction Metadata.

        ``POST /v2/accounts/{id}/transactions/metadata``

        Docs: https://docs.mono.co/api/bank-data/enrichment/transaction-metadata

        Starts an asynchronous job; once the webhook arrives, fetch the account's
        transactions again to read their metadata.
        """
        return self._request(
            "POST", path("/v2/accounts/{}/transactions/metadata", account_id), options=options
        )

    def transaction_metadata_upload(
        self, *, file: UploadFile, options: Optional[RequestOptions] = None
    ) -> R:
        """Transaction Metadata (Upload).

        ``POST /v2/enrichments/transaction-metadata``

        Docs: https://docs.mono.co/api/bank-data/enrichment/transaction-metadata-upload

        Starts an asynchronous job; read results with :meth:`transaction_metadata_records`.

        Args:
            file: CSV with ``type`` (credit or debit) and ``narration`` columns, as bytes, a
                binary file object or a ``(filename, content, content_type)`` tuple. Sent as
                the multipart part ``file``.
        """
        return self._request(
            "POST",
            "/v2/enrichments/transaction-metadata",
            files={"file": file},
            options=options,
        )

    def statement_insights(self, account_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Statement Insights.

        ``GET /v2/accounts/{id}/statement/insights``

        Docs: https://docs.mono.co/api/bank-data/enrichment/statement-insights

        Although a ``GET``, this starts an asynchronous job. After the webhook, the insights
        stay retrievable through :meth:`enrichment_records` for 60 minutes.

        Because a second request could start a second job, this call is never retried,
        whatever the client's ``max_retries``.
        """
        return self._request(
            "GET",
            path("/v2/accounts/{}/statement/insights", account_id),
            options=options,
            retry=False,
        )

    def enrichment_records(
        self,
        job_id: str,
        *,
        page: Optional[int] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Enrichment Records.

        ``GET /v2/enrichments/record/{jobId}``

        Docs: https://docs.mono.co/api/bank-data/enrichment/enrichment-records

        Args:
            job_id: ``data.jobId`` returned by an enrichment operation.
            page: Page number (not in the reference; implied by the response ``meta``).
        """
        return self._request(
            "GET",
            path("/v2/enrichments/record/{}", job_id),
            query=clean({"page": page}),
            options=options,
        )

    def job_tracker(self, job_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Job Tracker.

        ``GET /v2/accounts/jobs/{id}``

        Docs: https://docs.mono.co/api/bank-data/enrichment/job-tracker

        Args:
            job_id: Job id returned from any Data Enrichment endpoint. The state is in
                ``data.job_status``.
        """
        return self._request("GET", path("/v2/accounts/jobs/{}", job_id), options=options)

    def statement_insights_records(
        self,
        account_id: str,
        *,
        page: Optional[int] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Statement Insights Records.

        ``GET /v2/enrichments/{id}/statement-insights/records``

        Docs: https://docs.mono.co/api/bank-data/enrichment/statement-insights-records

        Args:
            page: Page number (not in the reference; implied by the response ``meta``).
        """
        return self._request(
            "GET",
            path("/v2/enrichments/{}/statement-insights/records", account_id),
            query=clean({"page": page}),
            options=options,
        )

    def transaction_categorisation_records(
        self, *, page: Optional[int] = None, options: Optional[RequestOptions] = None
    ) -> R:
        """Transaction Categorisation Records.

        ``GET /v1/enrichments/transaction-categorisation/records``

        Docs: https://docs.mono.co/api/bank-data/enrichment/transaction-categorisation-records

        Lists the results of uploaded (CSV) categorisations for the app.

        Args:
            page: Page number (not in the reference; implied by the response ``meta``).
        """
        return self._request(
            "GET",
            "/v1/enrichments/transaction-categorisation/records",
            query=clean({"page": page}),
            options=options,
        )

    def transaction_metadata_records(
        self, *, page: Optional[int] = None, options: Optional[RequestOptions] = None
    ) -> R:
        """Transaction Metadata Records.

        ``GET /v1/enrichments/transaction-metadata/records``

        Docs: https://docs.mono.co/api/bank-data/enrichment/transaction-metadata-records

        Lists the results of uploaded (CSV) metadata enrichments for the app.

        Args:
            page: Page number (not in the reference; implied by the response ``meta``).
        """
        return self._request(
            "GET",
            "/v1/enrichments/transaction-metadata/records",
            query=clean({"page": page}),
            options=options,
        )
