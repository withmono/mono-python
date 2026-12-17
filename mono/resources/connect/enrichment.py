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
    """Data Enrichment endpoints.

    Categorisation, metadata and statement insights are asynchronous. The call answers
    ``status="processing"`` with ``data.jobId``, and a webhook announces the result
    (``mono.events.transaction_categorisation``, ``mono.events.transaction_metadata`` or
    ``mono.events.statement_insights``), so the app must have a webhook configured. Use
    :meth:`job_tracker` for the job state. Read the results of the uploads and of statement
    insights with :meth:`enrichment_records`; for the per-account jobs, fetch the account's
    transactions again.
    """

    def transaction_categorisation(
        self, account_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Start categorising the transactions of a linked account.

        ``POST /v2/accounts/{id}/transactions/categorise``

        Docs: https://docs.mono.co/api/bank-data/enrichment/transaction-categorisation

        This is an asynchronous job. Once the webhook arrives, fetch the account's
        transactions again to read their categories.
        """
        return self._request(
            "POST", path("/v2/accounts/{}/transactions/categorise", account_id), options=options
        )

    def transaction_categorisation_upload(
        self, *, transactions: UploadFile, options: Optional[RequestOptions] = None
    ) -> R:
        """Start categorising the transactions in a CSV file.

        ``POST /v2/enrichments/transaction-categorisation``

        Docs: https://docs.mono.co/api/bank-data/enrichment/transaction-categorisation-upload

        This is an asynchronous job. Read the results with :meth:`enrichment_records`,
        passing ``data.jobId``. Mono keeps them for one hour.

        Args:
            transactions: CSV with ``type`` (credit or debit) and ``narration`` columns. Pass
                bytes, a binary file object or a ``(filename, content, content_type)`` tuple.
                Sent as the multipart part ``transactions``. The API reference does not name
                the part; the name comes from the guide and was accepted by the sandbox:
                https://docs.mono.co/docs/financial-data/enrichment/transaction-categorisation
        """
        return self._request(
            "POST",
            "/v2/enrichments/transaction-categorisation",
            files={"transactions": transactions},
            options=options,
        )

    def transaction_metadata(
        self, account_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Start adding metadata to the transactions of a linked account.

        ``POST /v2/accounts/{id}/transactions/metadata``

        Docs: https://docs.mono.co/api/bank-data/enrichment/transaction-metadata

        This is an asynchronous job. Once the webhook arrives, fetch the account's
        transactions again to read their metadata.
        """
        return self._request(
            "POST", path("/v2/accounts/{}/transactions/metadata", account_id), options=options
        )

    def transaction_metadata_upload(
        self, *, transactions: UploadFile, options: Optional[RequestOptions] = None
    ) -> R:
        """Start adding metadata to the transactions in a CSV file.

        ``POST /v2/enrichments/transaction-metadata``

        Docs: https://docs.mono.co/api/bank-data/enrichment/transaction-metadata-upload

        This is an asynchronous job. Read the results with :meth:`enrichment_records`,
        passing ``data.jobId``. Mono keeps them for one hour.

        Args:
            transactions: CSV with ``type`` (credit or debit) and ``narration`` columns. Pass
                bytes, a binary file object or a ``(filename, content, content_type)`` tuple.
                Sent as the multipart part ``transactions``. The API reference does not name
                the part; the name comes from the guide and was accepted by the sandbox:
                https://docs.mono.co/docs/financial-data/enrichment/transaction-metadata
        """
        return self._request(
            "POST",
            "/v2/enrichments/transaction-metadata",
            files={"transactions": transactions},
            options=options,
        )

    def statement_insights(self, account_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Start generating statement insights for a linked account.

        ``GET /v2/accounts/{id}/statement/insights``

        Docs: https://docs.mono.co/api/bank-data/enrichment/statement-insights

        Although this is a ``GET``, it starts an asynchronous job. After the webhook, the
        insights can be read with :meth:`enrichment_records` for 60 minutes.

        A second request could start a second job, so this call is never retried, whatever
        the client's ``max_retries``.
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
        """Get the results of an enrichment job.

        ``GET /v2/enrichments/record/{jobId}``

        Docs: https://docs.mono.co/api/bank-data/enrichment/enrichment-records

        Args:
            job_id: ``data.jobId`` returned by an enrichment operation.
            page: Page number. Not in the reference; implied by the response ``meta``.
        """
        return self._request(
            "GET",
            path("/v2/enrichments/record/{}", job_id),
            query=clean({"page": page}),
            options=options,
        )

    def job_tracker(self, job_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Check the state of an enrichment job.

        ``GET /v2/accounts/jobs/{id}``

        Docs: https://docs.mono.co/api/bank-data/enrichment/job-tracker

        The state is in ``data.job_status``.

        Args:
            job_id: ``data.jobId`` returned by an enrichment operation.
        """
        return self._request("GET", path("/v2/accounts/jobs/{}", job_id), options=options)
