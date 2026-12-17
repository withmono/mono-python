"""One-time payment (DirectPay) operations."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from .._transport import R, RequestOptions
from .._utils import clean, path
from ._base import Resource


class Payments(Resource[R]):
    """One-time payments.

    Amounts are integers in kobo (NGN 1 = 100 kobo).
    """

    def initiate_onetime_payment(
        self,
        *,
        amount: int,
        description: str,
        reference: str,
        type: str = "onetime-debit",
        method: Optional[str] = None,
        account: Optional[str] = None,
        customer: Optional[Mapping[str, Any]] = None,
        institution: Optional[Mapping[str, Any]] = None,
        redirect_url: Optional[str] = None,
        meta: Optional[Mapping[str, Any]] = None,
        split: Optional[Mapping[str, Any]] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Start a one-time payment and get the payment link for the customer.

        ``POST /v2/payments/initiate``

        Docs: https://docs.mono.co/api/directpay/initiate

        No money moves until the customer opens the link and pays. Check the outcome with
        :meth:`verify_payment_status`, using the same ``reference``.

        ``DirectDebit.initiate_mandate_authorisation`` uses the same route. The ``type``
        field tells the two operations apart. This request is never retried automatically.

        Args:
            amount: Amount in kobo. The documented minimum is 20000 (NGN 200).
            reference: Your unique reference for this payment, at least 10 characters.
            type: Leave as ``onetime-debit``, the only documented value.
            method: ``account`` (API default), ``transfer`` or ``whatsapp``.
            account: Id of an account the customer has already connected. Can be passed
                instead of ``institution``.
            customer: Keys ``email``, ``phone``, ``address``, ``name`` and
                ``identity`` (``{"type": "bvn", "number": ...}``).
            institution: Keys ``id``, ``auth_method`` (``mobile_banking`` or
                ``internet_banking``) and ``account_number``.
            redirect_url: Where the customer is sent after paying. Must include the
                protocol (``https://``).
            meta: Free-form object.
            split: Shares the payment between sub-accounts. Keys ``type`` (``percentage``
                or ``fixed``), ``fee_bearer`` (``sub_accounts`` or ``business``) and
                ``distribution`` (list of
                ``{"account": sub-account id, "value": ..., "max": ...}``).
        """
        return self._request(
            "POST",
            "/v2/payments/initiate",
            body=clean(
                {
                    "amount": amount,
                    "type": type,
                    "method": method,
                    "account": account,
                    "description": description,
                    "reference": reference,
                    "customer": customer,
                    "institution": institution,
                    "redirect_url": redirect_url,
                    "meta": meta,
                    "split": split,
                }
            ),
            options=options,
        )

    def verify_payment_status(
        self, reference: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Check whether a payment went through.

        ``GET /v2/payments/verify/{reference}``

        Docs: https://docs.mono.co/api/directpay/verify

        Args:
            reference: The ``reference`` you passed to :meth:`initiate_onetime_payment`.
        """
        return self._request("GET", path("/v2/payments/verify/{}", reference), options=options)

    def fetch_all_payments(
        self,
        *,
        limit: Optional[int] = None,
        page: Optional[int] = None,
        start: Optional[str] = None,
        end: Optional[str] = None,
        status: Optional[str] = None,
        account: Optional[str] = None,
        customer: Optional[str] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """List payments. Every filter is optional.

        ``GET /v2/payments/transactions``

        Docs: https://docs.mono.co/api/directpay/fetch-payments

        Args:
            limit: Records per page.
            page: Page number (API default 1).
            start: Start of the date range, format ``dd-mm-yyyy`` (e.g. ``01-01-2022``).
                Use together with ``end``.
            end: End of the date range, format ``dd-mm-yyyy``.
            status: e.g. ``pending``, ``processing``, ``failed``, ``successful``, ``active``,
                ``cancelled`` or ``abandoned``.
            account: Only payments from this account id.
            customer: Only payments by this customer id.
        """
        return self._request(
            "GET",
            "/v2/payments/transactions",
            query=clean(
                {
                    "limit": limit,
                    "page": page,
                    "start": start,
                    "end": end,
                    "status": status,
                    "account": account,
                    "customer": customer,
                }
            ),
            options=options,
        )
