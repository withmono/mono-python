"""Money operations: sub-accounts, payouts and refunds."""

from __future__ import annotations

from typing import Optional

from .._transport import R, RequestOptions
from .._utils import clean, path
from ._base import Resource


class MoneyOperations(Resource[R]):
    """Money operations."""

    def create_a_subaccount(
        self,
        *,
        nip_code: str,
        account_number: str,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Register a bank account as a sub-account that split payments can pay into.

        ``POST /v2/payments/payout/sub-account``

        Docs: https://docs.mono.co/api/money-operations/create-a-subaccount

        The id of the new sub-account is what goes in the ``split`` object of a payment
        or debit.

        Args:
            nip_code: NIP code of the sub-account's bank.
            account_number: Account number that receives the split payments.
        """
        return self._request(
            "POST",
            "/v2/payments/payout/sub-account",
            body=clean({"nip_code": nip_code, "account_number": account_number}),
            options=options,
        )

    def fetch_all_subaccounts(self, *, options: Optional[RequestOptions] = None) -> R:
        """List your sub-accounts.

        ``GET /v2/payments/payout/sub-accounts``

        Docs: https://docs.mono.co/api/money-operations/fetch-subaccounts
        """
        return self._request("GET", "/v2/payments/payout/sub-accounts", options=options)

    def payouts(self, *, status: str, options: Optional[RequestOptions] = None) -> R:
        """List payouts with the given status.

        ``GET /v2/payments/payouts``

        Docs: https://docs.mono.co/api/money-operations/payout

        Args:
            status: Payout status. The only documented value is ``settled``.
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
        """List the transactions that make up one payout.

        ``GET /v2/payments/payout/{payout}/transactions``

        Docs: https://docs.mono.co/api/money-operations/payout-transactions

        Args:
            payout_id: Id of a payout from :meth:`payouts`.
            account: Account id of that payout.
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
        """Refund a payment to the customer. This moves money.

        ``POST /v2/payments/refund``

        Docs: https://docs.mono.co/api/money-operations/refund

        This request is never retried automatically.

        Args:
            reference: Reference of the payment to refund.
            source: Where the refund is taken from: ``wallet`` or ``payout`` (API default
                ``payout``).
        """
        return self._request(
            "POST",
            "/v2/payments/refund",
            body=clean({"reference": reference, "source": source}),
            options=options,
        )
