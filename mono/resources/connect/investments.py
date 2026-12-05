"""Connect investment operations."""

from __future__ import annotations

from typing import Optional

from ..._transport import R, RequestOptions
from ..._utils import path
from .._base import Resource


class Investments(Resource[R]):
    """Connect investment endpoints (https://docs.mono.co/api/bank-data/investment)."""

    def assets(self, account_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Assets.

        ``GET /v2/accounts/{id}/assets``

        Docs: https://docs.mono.co/api/bank-data/investment/assets
        """
        return self._request("GET", path("/v2/accounts/{}/assets", account_id), options=options)

    def earnings(self, account_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Earnings.

        ``GET /v2/accounts/{id}/earnings``

        Docs: https://docs.mono.co/api/bank-data/investment/earnings
        """
        return self._request("GET", path("/v2/accounts/{}/earnings", account_id), options=options)

    def liabilities(self, account_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Liabilities.

        ``GET /v2/accounts/{id}/liabilities``

        Docs: https://docs.mono.co/api/bank-data/investment/liabilities

        The response shape is not documented; read it from ``response.data``.
        """
        return self._request(
            "GET", path("/v2/accounts/{}/liabilities", account_id), options=options
        )
