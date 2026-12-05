"""Money operations: sub-accounts, payouts and refunds."""

from __future__ import annotations

from typing import Optional

from .._transport import R, RequestOptions
from .._utils import clean, path
from ._base import Resource


class MoneyOperations(Resource[R]):
    """Money operations (https://docs.mono.co/api/money-operations)."""

    def create_a_subaccount(
        self,
        *,
        nip_code: str,
        account_number: Optional[str] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Create a Sub-Account.

        ``POST /v2/payments/payout/sub-account``

        Docs: https://docs.mono.co/api/money-operations/create-a-subaccount

        Args:
            nip_code: NIP code of the destination bank.
            account_number: Account to which payments are split.
        """
        return self._request(
            "POST",
            "/v2/payments/payout/sub-account",
            body=clean({"nip_code": nip_code, "account_number": account_number}),
            options=options,
        )

    def fetch_all_subaccounts(self, *, options: Optional[RequestOptions] = None) -> R:
        """Fetch all Sub-Accounts.

        ``GET /v2/payments/payout/sub-accounts``

        Docs: https://docs.mono.co/api/money-operations/fetch-subaccounts
        """
        return self._request("GET", "/v2/payments/payout/sub-accounts", options=options)

    def payouts(self, *, status: str, options: Optional[RequestOptions] = None) -> R:
        """Payouts.

        ``GET /v2/payments/payouts``

        Docs: https://docs.mono.co/api/money-operations/payout

        Args:
            status: Payout status; the only documented value is ``settled``.
        """
        return self._request(
            "GET", "/v2/payments/payouts", query=clean({"status": status}), options=options
        )

    def payout_transactions(
        self,
        payout_id: str,
        *,
        account: str,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Payout Transactions.

        ``GET /v2/payments/payout/{payout}/transactions``

        Docs: https://docs.mono.co/api/money-operations/payout-transactions

        Args:
            payout_id: Id of the payout (the ``{payout}`` path segment).
            account: Account id of the payout.
        """
        return self._request(
            "GET",
            path("/v2/payments/payout/{}/transactions", payout_id),
            query=clean({"account": account}),
            options=options,
        )

    def refund(
        self,
        *,
        reference: str,
        source: Optional[str] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Refund.

        ``POST /v2/payments/refund``

        Docs: https://docs.mono.co/api/money-operations/refund

        This request is never retried automatically.

        Args:
            reference: Reference of the payment to refund.
            source: ``wallet`` or ``payout`` (API default ``payout``).
        """
        return self._request(
            "POST",
            "/v2/payments/refund",
            body=clean({"reference": reference, "source": source}),
            options=options,
        )
