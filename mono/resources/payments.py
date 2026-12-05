"""One-time payment (DirectPay) operations."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from .._transport import R, RequestOptions
from .._utils import clean, path
from ._base import Resource


class Payments(Resource[R]):
    """One-time payments (https://docs.mono.co/api/directpay)."""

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
        """Initiate One-Time Payment.

        ``POST /v2/payments/initiate``

        Docs: https://docs.mono.co/api/directpay/initiate

        This route is shared with ``DirectDebit.initiate_mandate_authorisation``; the ``type``
        field tells the two operations apart. This request is never retried automatically.

        Args:
            amount: Amount in kobo (documented minimum 20000, i.e. NGN 200).
            reference: Unique reference, minimum 10 characters.
            type: Documented value ``onetime-debit``.
            method: ``account`` (API default), ``transfer`` or ``whatsapp``.
            account: Id of an already connected account; can substitute ``institution``.
            customer: Keys ``email``, ``phone``, ``address``, ``name`` and
                ``identity`` (``{"type": "bvn", "number": ...}``).
            institution: Keys ``id``, ``auth_method`` (``mobile_banking`` or
                ``internet_banking``) and ``account_number``.
            redirect_url: Valid URL including the protocol.
            meta: Free-form object.
            split: Keys ``type`` (``percentage`` or ``fixed``), ``fee_bearer``
                (``sub_accounts`` or ``business``) and ``distribution`` (list of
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
        """Verify Payment Status.

        ``GET /v2/payments/verify/{reference}``

        Docs: https://docs.mono.co/api/directpay/verify

        Args:
            reference: The reference passed when the payment was initiated.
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
        """Fetch all Payments.

        ``GET /v2/payments/transactions``

        Docs: https://docs.mono.co/api/directpay/fetch-payments

        Args:
            limit: Records per page.
            page: Page number (API default 1).
            start: Start of the date range, format ``dd-mm-yyyy`` (e.g. ``01-01-2022``);
                use together with ``end``.
            end: End of the date range, format ``dd-mm-yyyy``.
            status: e.g. ``pending``, ``processing``, ``failed``, ``successful``, ``active``,
                ``cancelled`` or ``abandoned``.
            account: Account id.
            customer: Customer id.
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
