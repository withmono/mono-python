"""Connect transaction operations."""

from __future__ import annotations

from typing import Optional

from ..._transport import R, RequestOptions
from ..._utils import bool_header, clean, path
from .._base import Resource


class Transactions(Resource[R]):
    """Connect transaction endpoints (https://docs.mono.co/api/bank-data/transactions)."""

    def transactions(
        self,
        account_id: str,
        *,
        start: Optional[str] = None,
        end: Optional[str] = None,
        narration: Optional[str] = None,
        type: Optional[str] = None,
        paginate: Optional[bool] = None,
        limit: Optional[int] = None,
        realtime: Optional[bool] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Transactions.

        ``GET /v2/accounts/{id}/transactions``

        Docs: https://docs.mono.co/api/bank-data/transactions

        Args:
            start: Beginning date, e.g. ``"01-10-2020"``. When omitted (with ``end``), the
                most recent transactions are returned.
            end: End date, e.g. ``"07-10-2020"``; must come after ``start`` and must be
                supplied whenever ``start`` is.
            narration: Filter by narration.
            type: ``"debit"`` or ``"credit"``.
            paginate: Results are paginated by default; ``False`` returns all at once.
            limit: Number of transactions per call.
            realtime: Sent as the ``x-realtime`` header; ``True`` initiates a real time data
                request.
        """
        return self._request(
            "GET",
            path("/v2/accounts/{}/transactions", account_id),
            query=clean(
                {
                    "start": start,
                    "end": end,
                    "narration": narration,
                    "type": type,
                    "paginate": paginate,
                    "limit": limit,
                }
            ),
            headers={"x-realtime": bool_header(realtime)},
            options=options,
        )

    def credits(self, account_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Credits (all inflows, grouped by month).

        ``GET /v2/accounts/{id}/credits``

        Docs: https://docs.mono.co/api/bank-data/credits
        """
        return self._request("GET", path("/v2/accounts/{}/credits", account_id), options=options)

    def debits(self, account_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Debits (all outflows, grouped by month).

        ``GET /v2/accounts/{id}/debits``

        Docs: https://docs.mono.co/api/bank-data/debits
        """
        return self._request("GET", path("/v2/accounts/{}/debits", account_id), options=options)
