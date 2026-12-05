"""Miscellaneous operations."""

from __future__ import annotations

from typing import Optional

from .._transport import R, RequestOptions
from .._utils import clean
from ._base import Resource


class Misc(Resource[R]):
    """Miscellaneous endpoints (https://docs.mono.co/api/miscellaneous)."""

    def bank_coverage(
        self,
        *,
        type: Optional[str] = None,
        country: Optional[str] = None,
        scope: Optional[str] = None,
        auth_method: Optional[str] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Bank Coverage.

        ``GET /v3/institutions``

        Docs: https://docs.mono.co/api/miscellaneous/bank-coverage

        Args:
            type: ``personal_banking``, ``payment_gateway``, ``mobile_banking`` or
                ``business_banking``.
            country: ``ng``, ``ke``, ``gh`` or ``sa``.
            scope: ``financial_data``, ``onetime-debit`` or ``recurring-debit``.
            auth_method: ``internet_banking``, ``mobile_banking``, ``account_number``, ``pwa``,
                ``equity_online``, ``providus_ibs`` or ``primus_plus``.
        """
        return self._request(
            "GET",
            "/v3/institutions",
            query=clean(
                {"type": type, "country": country, "scope": scope, "auth_method": auth_method}
            ),
            options=options,
        )

    def name_enquiry(
        self,
        *,
        account_number: str,
        bank_code: str,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Name Enquiry.

        ``POST /v1/misc/verify/account``

        This operation is not in the current API reference, so its request and response
        shapes are unverified. The documented alternative is
        ``client.lookup.account_number_lookup`` (``POST /v3/lookup/account-number``).
        """
        return self._request(
            "POST",
            "/v1/misc/verify/account",
            body=clean({"account_number": account_number, "bank_code": bank_code}),
            options=options,
        )
