"""WhatsApp Payments (Owo) operations."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from .._transport import R, RequestOptions
from .._utils import clean, path
from ._base import Resource


class WhatsAppPayments(Resource[R]):
    """WhatsApp Payments endpoints (https://docs.mono.co/api/whatsapp-payment).

    Every route lives under the ``/owo/v1`` prefix on the default API host.
    Amounts are integers in kobo and are sent untouched.
    """

    def check_user_status(
        self,
        *,
        phone: Optional[str] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Check User Status.

        ``GET /owo/v1/users/status``

        Docs: https://docs.mono.co/api/whatsapp-payment/user

        Args:
            phone: The user's phone number in the 234 format, without the leading ``+``.
        """
        return self._request(
            "GET", "/owo/v1/users/status", query=clean({"phone": phone}), options=options
        )

    def link(
        self,
        *,
        phone: str,
        fund_beneficiary: Mapping[str, Any],
        bvn: Optional[str] = None,
        fund_request: Optional[Mapping[str, Any]] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Link.

        ``POST /owo/v1/beneficiaries/link``

        Docs: https://docs.mono.co/api/whatsapp-payment/beneficiary/link

        Args:
            phone: Phone number in the 234 format, without the leading ``+``.
            fund_beneficiary: Destination account with keys ``name``, ``nip_code`` and
                ``account_number`` (all required).
            bvn: Expected when the user's status is ``not_found`` or ``pending_activation``.
            fund_request: Fund request to create on linking. The documented example uses
                ``reference``, ``description``, ``amount`` (kobo), ``currency``, ``type``
                and ``schedule`` (``period``, ``interval``, ``start_date``, ``end_date``).
        """
        return self._request(
            "POST",
            "/owo/v1/beneficiaries/link",
            body=clean(
                {
                    "phone": phone,
                    "bvn": bvn,
                    "fund_beneficiary": fund_beneficiary,
                    "fund_request": fund_request,
                }
            ),
            options=options,
        )

    def unlink(self, *, id: str, options: Optional[RequestOptions] = None) -> R:
        """Unlink.

        ``POST /owo/v1/beneficiaries/unlink``

        Docs: https://docs.mono.co/api/whatsapp-payment/beneficiary/unlink

        Args:
            id: ID of the beneficiary to unlink (e.g. ``ben_...``). Unlinking also cancels
                the active recurring schedules of that link.
        """
        return self._request(
            "POST", "/owo/v1/beneficiaries/unlink", body=clean({"id": id}), options=options
        )

    def get_beneficiary(
        self, beneficiary_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Get Beneficiary.

        ``GET /owo/v1/beneficiaries/:id``

        Docs: https://docs.mono.co/api/whatsapp-payment/beneficiary/get-beneficiary
        """
        return self._request(
            "GET", path("/owo/v1/beneficiaries/{}", beneficiary_id), options=options
        )

    def get_all_beneficiaries(
        self,
        *,
        phone: Optional[str] = None,
        limit: Optional[int] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Get All Beneficiaries.

        ``GET /owo/v1/beneficiaries``

        Docs: https://docs.mono.co/api/whatsapp-payment/beneficiary/get-all-beneficiaries

        Args:
            phone: Filter by phone number (234 format, without the leading ``+``).
            limit: Maximum number of items per page.
        """
        return self._request(
            "GET",
            "/owo/v1/beneficiaries",
            query=clean({"phone": phone, "limit": limit}),
            options=options,
        )

    def all_fund_requests(
        self,
        *,
        limit: Optional[int] = None,
        phone: Optional[str] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """All Fund Requests.

        ``GET /owo/v1/fund-requests``

        Docs: https://docs.mono.co/api/whatsapp-payment/fund-request/get-all

        Args:
            limit: Maximum number of fund requests returned per call.
            phone: Filter by phone number (234 format, without the leading ``+``).
        """
        return self._request(
            "GET",
            "/owo/v1/fund-requests",
            query=clean({"limit": limit, "phone": phone}),
            options=options,
        )

    def get_funding_request_by_id(
        self, fund_request_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Get Funding Request By ID.

        ``GET /owo/v1/fund-requests/:id``

        Docs: https://docs.mono.co/api/whatsapp-payment/fund-request/get-request
        """
        return self._request(
            "GET", path("/owo/v1/fund-requests/{}", fund_request_id), options=options
        )

    def initiate_one_time_fund_request(
        self,
        *,
        phone: str,
        reference: str,
        amount: int,
        currency: str,
        description: Optional[str] = None,
        type: str = "onetime",
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Initiate One Time Fund Request.

        ``POST /owo/v1/fund-requests``

        Docs: https://docs.mono.co/api/whatsapp-payment/fund-request/one-time

        Args:
            phone: Phone number in the 234 format, without the leading ``+``.
            reference: Unique alphanumeric reference, 8 to 32 characters.
            amount: Amount in kobo.
            currency: e.g. ``"NGN"``.
            type: ``"onetime"`` for this operation.
        """
        return self._request(
            "POST",
            "/owo/v1/fund-requests",
            body=clean(
                {
                    "phone": phone,
                    "reference": reference,
                    "type": type,
                    "description": description,
                    "amount": amount,
                    "currency": currency,
                }
            ),
            options=options,
        )

    def initiate_recurring_fund_request(
        self,
        *,
        phone: str,
        reference: str,
        amount: int,
        currency: str,
        schedule: Mapping[str, Any],
        description: Optional[str] = None,
        type: str = "recurring",
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Initiate Recurring Fund Request.

        ``POST /owo/v1/fund-requests``

        Docs: https://docs.mono.co/api/whatsapp-payment/fund-request/recurring

        Args:
            phone: Phone number in the 234 format, without the leading ``+``.
            reference: Unique alphanumeric reference, 8 to 32 characters.
            amount: Amount in kobo.
            currency: e.g. ``"NGN"``.
            schedule: ``period`` (``day``, ``week``, ``month`` or ``year``), ``interval``
                (integer >= 1) and ``start_date`` (first payment, must be in the future)
                are required; ``end_date`` is optional (must be after the start date,
                defaults to 10 years from it).
            type: ``"recurring"`` for this operation.
        """
        return self._request(
            "POST",
            "/owo/v1/fund-requests",
            body=clean(
                {
                    "phone": phone,
                    "reference": reference,
                    "type": type,
                    "description": description,
                    "amount": amount,
                    "currency": currency,
                    "schedule": schedule,
                }
            ),
            options=options,
        )

    def all_fund_request_payments(
        self, fund_request_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """All Fund Request Payments.

        ``GET /owo/v1/fund-requests/{fund_request_id}/payments``

        Docs: https://docs.mono.co/api/whatsapp-payment/fund-request-payments/get-all-payments
        """
        return self._request(
            "GET", path("/owo/v1/fund-requests/{}/payments", fund_request_id), options=options
        )

    def get_a_specific_payment_detail(
        self,
        fund_request_id: str,
        payment_id: str,
        *,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Get a specific payment detail.

        ``GET /owo/v1/fund-requests/{fund_request_id}/payments/{payment_id}``

        Docs: https://docs.mono.co/api/whatsapp-payment/fund-request-payments/get-payment
        """
        return self._request(
            "GET",
            path("/owo/v1/fund-requests/{}/payments/{}", fund_request_id, payment_id),
            options=options,
        )
