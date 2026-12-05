"""Telco data operations."""

from __future__ import annotations

from typing import Optional

from .._transport import R, RequestOptions
from .._utils import clean, path
from ._base import Resource


class Telco(Resource[R]):
    """Telco Data endpoints (https://docs.mono.co/api/telco-data).

    Flow: :meth:`telco_login` (returns ``session_id``) -> :meth:`telco_otp_verification`
    (returns ``code``) -> :meth:`telco_token_exchange` (returns the account ``id``) -> data
    methods. Several paths overlap with Connect but these are separate documented operations.

    Telco responses are not always wrapped in the standard ``status``/``message``/``data``
    envelope (balances is a bare array, token exchange a bare ``{"id": ...}``, transactions use
    ``paging``); read the full payload from the response's raw body in those cases.
    """

    def telco_balances(self, account_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Balances.

        ``GET /v2/accounts/{id}/balances``

        Docs: https://docs.mono.co/api/telco-data/balances
        """
        return self._request("GET", path("/v2/accounts/{}/balances", account_id), options=options)

    def telco_details(self, account_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Details.

        ``GET /v2/accounts/{id}``

        Docs: https://docs.mono.co/api/telco-data/details
        """
        return self._request("GET", path("/v2/accounts/{}", account_id), options=options)

    def telco_identity(self, account_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Identity.

        ``GET /v2/accounts/{id}/identity``

        Docs: https://docs.mono.co/api/telco-data/identity
        """
        return self._request("GET", path("/v2/accounts/{}/identity", account_id), options=options)

    def telco_login(
        self, *, phone: str, provider: str, options: Optional[RequestOptions] = None
    ) -> R:
        """Login.

        ``POST /v2/telecom/auth``

        Docs: https://docs.mono.co/api/telco-data/login

        Sends an OTP to the phone; ``data.session_id`` of the response is the ``session_id``
        for :meth:`telco_otp_verification`.

        Args:
            phone: e.g. ``"08012345678"``.
            provider: Telco provider, documented as "Airtel, MTN" (the sample request sends
                ``"airtel"``).
        """
        return self._request(
            "POST",
            "/v2/telecom/auth",
            body=clean({"provider": provider, "phone": phone}),
            options=options,
        )

    def telco_otp_verification(
        self, *, otp: str, session_id: str, options: Optional[RequestOptions] = None
    ) -> R:
        """OTP verification.

        ``POST /v2/telecom/verify``

        Docs: https://docs.mono.co/api/telco-data/otp-verification

        Args:
            otp: The OTP the customer received.
            session_id: ``data.session_id`` from :meth:`telco_login`; sent as the
                ``x-session-id`` header.
        """
        return self._request(
            "POST",
            "/v2/telecom/verify",
            body=clean({"otp": otp}),
            headers={"x-session-id": session_id},
            options=options,
        )

    def telco_token_exchange(self, *, code: str, options: Optional[RequestOptions] = None) -> R:
        """Token exchange.

        ``POST /v2/accounts/auth``

        Docs: https://docs.mono.co/api/telco-data/token-exchange

        Args:
            code: ``data.code`` from :meth:`telco_otp_verification`. The response is a bare
                ``{"id": "<account id>"}``.
        """
        return self._request(
            "POST", "/v2/accounts/auth", body=clean({"code": code}), options=options
        )

    def telco_transactions(
        self,
        account_id: str,
        *,
        start: Optional[str] = None,
        end: Optional[str] = None,
        narration: Optional[str] = None,
        type: Optional[str] = None,
        paginate: Optional[bool] = None,
        limit: Optional[int] = None,
        page: Optional[int] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Transactions.

        ``GET /v2/accounts/{id}/transactions``

        Docs: https://docs.mono.co/api/telco-data/transactions

        Args:
            start: Start date, e.g. ``"01-10-2020"``.
            end: End date, e.g. ``"07-10-2020"``.
            narration: Filter by narration, e.g. ``"VTU"``.
            type: ``"debit"`` or ``"credit"``.
            paginate: ``False`` to return everything at once, ``True`` to paginate.
            limit: Number of transactions per call.
            page: Page number (not in the reference; implied by the ``paging.next`` link).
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
                    "page": page,
                }
            ),
            options=options,
        )
