"""Connect bank statement operations."""

from __future__ import annotations

from typing import Optional

from ..._transport import R, RequestOptions
from ..._utils import bool_header, clean, path
from .._base import Resource


class Statements(Resource[R]):
    """Connect statement endpoints (https://docs.mono.co/api/bank-data/bank-statement)."""

    def statements(
        self,
        account_id: str,
        *,
        period: str,
        output: Optional[str] = None,
        format: Optional[str] = None,
        realtime: Optional[bool] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Get the bank statement of a linked account, as JSON or as a PDF.

        ``GET /v2/accounts/{id}/statement``

        Docs: https://docs.mono.co/api/bank-data/bank-statement

        With ``output="PDF"`` the response is a job object (``data.id``, ``data.status``,
        ``data.path``), not the PDF bytes. Pass ``data.id`` to :meth:`poll_pdf_status` until
        the statement is built.

        Args:
            period: Number of months (1-12), written as e.g. ``"last12months"``.
            output: ``"PDF"`` to get a PDF instead of JSON.
            format: Statement format, e.g. ``"v2"``.
            realtime: Sent as the ``x-realtime`` header. ``True`` starts a real time data request.
        """
        return self._request(
            "GET",
            path("/v2/accounts/{}/statement", account_id),
            query=clean({"period": period, "output": output, "format": format}),
            headers={"x-realtime": bool_header(realtime)},
            options=options,
        )

    def poll_pdf_status(
        self,
        account_id: str,
        job_id: str,
        *,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Check whether a PDF statement is ready.

        ``GET /v2/accounts/{id}/statement/jobs/{jobId}``

        Docs: https://docs.mono.co/api/bank-data/poll-pdf-status

        Documented ``data.status`` values are ``BUILDING`` and ``BUILT``. ``data.path`` is the
        PDF URL.

        Args:
            job_id: ``data.id`` from :meth:`statements` called with ``output="PDF"``.
        """
        return self._request(
            "GET",
            path("/v2/accounts/{}/statement/jobs/{}", account_id, job_id),
            options=options,
        )
