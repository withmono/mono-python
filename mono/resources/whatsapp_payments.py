"""WhatsApp Payments (Owo) operations."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from .._transport import R, RequestOptions
from .._utils import clean, path
from ._base import Resource

_BENEFICIARIES = "/owo/v1/beneficiaries"
_FUND_REQUESTS = "/owo/v1/fund-requests"


class WhatsAppPayments(Resource[R]):
    """WhatsApp Payments endpoints.

    A fund request asks a WhatsApp user for money, once or on a schedule. A beneficiary
    is the bank account that receives it, linked to the user's phone number.

    The flow, per the integration guide
    (https://docs.mono.co/docs/whatsapp-payment/integration-guide):

    1. :meth:`check_user_status` for the phone number.
    2. :meth:`link` the user to a beneficiary account, then send the user to the
       ``redirect_url`` in the reply to approve it on WhatsApp.
    3. :meth:`initiate_one_time_fund_request` or
       :meth:`initiate_recurring_fund_request`, again followed by ``redirect_url``.
    4. The beneficiary or fund request only exists once the user approves. Its id
       arrives in a webhook (``owo.beneficiary.linked``, ``owo.fundrequest.created``)
       or from the list calls.

    The app needs Direct Charge enabled on the Mono dashboard; without it every call
    returns a 401. Every route is under ``/owo/v1`` on the default API host. Amounts are integers in
    kobo (NGN 1 = 100 kobo). Phone numbers are in the 234 format without the leading
    ``+``, e.g. ``2348012345678``.
    """

    def check_user_status(
        self,
        *,
        phone: str,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Check whether a phone number is set up for WhatsApp Payments.

        ``GET /owo/v1/users/status``

        Docs: https://docs.mono.co/api/whatsapp-payment/user

        A status of ``not_found`` or ``pending_activation`` means :meth:`link` expects a
        ``bvn`` for this user.

        Args:
            phone: The user's phone number, 234 format. The integration guide marks
                it required.
        """
        return self._request("GET", "/owo/v1/users/status", query={"phone": phone}, options=options)

    def link(
        self,
        *,
        phone: str,
        fund_beneficiary: Mapping[str, Any],
        bvn: Optional[str] = None,
        fund_request: Optional[Mapping[str, Any]] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Link a user's phone number to a beneficiary bank account.

        ``POST /owo/v1/beneficiaries/link``

        Docs: https://docs.mono.co/api/whatsapp-payment/beneficiary/link

        Args:
            phone: The user's phone number, 234 format.
            fund_beneficiary: The receiving account. Keys ``name``, ``nip_code`` and
                ``account_number``, all required.
            bvn: The user's BVN. Expected when :meth:`check_user_status` reports
                ``not_found`` or ``pending_activation``.
            fund_request: A fund request to create at the same time. The documented
                example uses ``reference``, ``description``, ``amount`` (kobo),
                ``currency``, ``type`` and ``schedule`` (``period``, ``interval``,
                ``start_date``, ``end_date``).
        """
        return self._request(
            "POST",
            _BENEFICIARIES + "/link",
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
        """Unlink a beneficiary. Its active recurring schedules are cancelled too.

        ``POST /owo/v1/beneficiaries/unlink``

        Docs: https://docs.mono.co/api/whatsapp-payment/beneficiary/unlink

        Args:
            id: Id of the beneficiary to unlink (e.g. ``ben_...``).
        """
        return self._request(
            "POST", _BENEFICIARIES + "/unlink", body=clean({"id": id}), options=options
        )

    def get_beneficiary(
        self, beneficiary_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Get one beneficiary.

        ``GET /owo/v1/beneficiaries/:id``

        Docs: https://docs.mono.co/api/whatsapp-payment/beneficiary/get-beneficiary
        """
        return self._request("GET", path(_BENEFICIARIES + "/{}", beneficiary_id), options=options)

    def get_all_beneficiaries(
        self,
        *,
        phone: Optional[str] = None,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """List beneficiaries.

        ``GET /owo/v1/beneficiaries``

        Docs: https://docs.mono.co/api/whatsapp-payment/beneficiary/get-all-beneficiaries

        Args:
            phone: Only beneficiaries linked to this phone number (234 format).
            limit: Maximum number of items per page (default 15, at most 100).
            offset: Number of items to skip (default 0). From the integration guide.
        """
        return self._request(
            "GET",
            _BENEFICIARIES,
            query=clean({"phone": phone, "limit": limit, "offset": offset}),
            options=options,
        )

    def all_fund_requests(
        self,
        *,
        limit: Optional[int] = None,
        phone: Optional[str] = None,
        offset: Optional[int] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """List fund requests.

        ``GET /owo/v1/fund-requests``

        Docs: https://docs.mono.co/api/whatsapp-payment/fund-request/get-all

        Args:
            limit: Maximum number of fund requests per page (default 15, at most 100).
            phone: Only fund requests for this phone number (234 format).
            offset: Number of items to skip (default 0). From the integration guide.
        """
        return self._request(
            "GET",
            _FUND_REQUESTS,
            query=clean({"limit": limit, "phone": phone, "offset": offset}),
            options=options,
        )

    def get_funding_request_by_id(
        self, fund_request_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Get one fund request.

        ``GET /owo/v1/fund-requests/:id``

        Docs: https://docs.mono.co/api/whatsapp-payment/fund-request/get-request
        """
        return self._request("GET", path(_FUND_REQUESTS + "/{}", fund_request_id), options=options)

    def initiate_one_time_fund_request(
        self,
        *,
        phone: str,
        reference: str,
        amount: int,
        currency: str,
        description: str,
        type: str = "onetime",
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Ask a user for a single payment.

        ``POST /owo/v1/fund-requests``

        Docs: https://docs.mono.co/api/whatsapp-payment/fund-request/one-time

        Args:
            phone: The user's phone number, 234 format.
            reference: Your unique reference. Letters and digits only, 8 to 32 characters.
            amount: Amount in kobo.
            currency: e.g. ``"NGN"``.
            description: Short description of the payment.
            type: Leave as ``"onetime"``.
        """
        return self._request(
            "POST",
            _FUND_REQUESTS,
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
        description: str,
        type: str = "recurring",
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Ask a user for a payment that repeats on a schedule.

        ``POST /owo/v1/fund-requests``

        Docs: https://docs.mono.co/api/whatsapp-payment/fund-request/recurring

        Args:
            phone: The user's phone number, 234 format.
            reference: Your unique reference. Letters and digits only, 8 to 32 characters.
            amount: Amount in kobo.
            currency: e.g. ``"NGN"``.
            description: Short description of the payment.
            schedule: When the payments happen. Keys:

                - ``period`` (required): ``day``, ``week``, ``month`` or ``year``.
                - ``interval`` (required): whole number, 1 or more.
                - ``start_date`` (required): date of the first payment. Must be in the
                  future.
                - ``end_date`` (optional): must be after ``start_date``. Defaults to 10
                  years after it.
            type: Leave as ``"recurring"``.
        """
        return self._request(
            "POST",
            _FUND_REQUESTS,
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
        self,
        fund_request_id: str,
        *,
        limit: Optional[int] = None,
        offset: Optional[int] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """List the payments made against a fund request.

        ``GET /owo/v1/fund-requests/{fund_request_id}/payments``

        Docs: https://docs.mono.co/api/whatsapp-payment/fund-request-payments/get-all-payments

        Args:
            limit: Maximum number of items per page (default 15, at most 100).
            offset: Number of items to skip (default 0). ``limit`` and ``offset`` come
                from the integration guide's rule for list endpoints; this page lists
                no query parameters.
        """
        return self._request(
            "GET",
            path(_FUND_REQUESTS + "/{}/payments", fund_request_id),
            query=clean({"limit": limit, "offset": offset}),
            options=options,
        )

    def get_a_specific_payment_detail(
        self,
        fund_request_id: str,
        payment_id: str,
        *,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Get one payment made against a fund request.

        ``GET /owo/v1/fund-requests/{fund_request_id}/payments/{payment_id}``

        Docs: https://docs.mono.co/api/whatsapp-payment/fund-request-payments/get-payment
        """
        return self._request(
            "GET",
            path(_FUND_REQUESTS + "/{}/payments/{}", fund_request_id, payment_id),
            options=options,
        )
