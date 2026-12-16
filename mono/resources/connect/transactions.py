"""Connect transaction operations."""

from __future__ import annotations

from typing import Optional

from ..._transport import R, RequestOptions
from ..._utils import bool_header, clean, path, require_fields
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
        """List the transactions of a linked account.

        ``GET /v2/accounts/{id}/transactions``

        Docs: https://docs.mono.co/api/bank-data/transactions

        ``start`` needs ``end``. ``end`` can be sent alone.

        Args:
            start: Start date, e.g. ``"01-10-2020"``. When both dates are omitted, the most
                recent transactions are returned.
            end: End date, e.g. ``"07-10-2020"``. Must be after ``start``. Required when
                ``start`` is given.
            narration: Filter by narration.
            type: ``"debit"`` or ``"credit"``.
            paginate: ``False`` returns everything at once. Results are paginated by default.
            limit: Number of transactions per call.
            realtime: Sent as the ``x-realtime`` header. ``True`` starts a real time data request.

        Raises:
            ValueError: ``start`` is given without ``end``. Raised before any request is
                sent. An ``end`` passed in ``options["query"]`` counts as given.
        """
        if start is not None:
            require_fields(
                "transactions", {"start is given": {"end": end}}, options, section="query"
            )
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
        """List all inflows to a linked account, grouped by month.

        ``GET /v2/accounts/{id}/credits``

        Docs: https://docs.mono.co/api/bank-data/credits
        """
        return self._request("GET", path("/v2/accounts/{}/credits", account_id), options=options)

    def debits(self, account_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """List all outflows from a linked account, grouped by month.

        ``GET /v2/accounts/{id}/debits``

        Docs: https://docs.mono.co/api/bank-data/debits
        """
        return self._request("GET", path("/v2/accounts/{}/debits", account_id), options=options)
