"""Telco data operations."""

from __future__ import annotations

from typing import Optional

from .._transport import R, RequestOptions
from .._utils import clean, path
from ._base import Resource


class Telco(Resource[R]):
    """Telco Data endpoints.

    Linking a telco account takes three calls:

    1. :meth:`telco_login` sends an OTP to the phone and returns ``data.session_id``.
    2. :meth:`telco_otp_verification` checks the OTP and returns ``data.code``.
    3. :meth:`telco_token_exchange` turns the code into the account id.

    The data methods (balances, details, identity, transactions) take that account id.
    Several paths are the same as Connect paths, but these are separate documented
    operations.

    Response shapes: the docs show some replies outside Mono's standard
    ``status``/``message``/``timestamp``/``data`` envelope (a bare array for balances, a bare
    ``{"id": ...}`` for token exchange, ``paging`` for transactions). A sandbox run returned
    the standard envelope for all of them. The SDK reshapes nothing, so check
    ``response.raw`` to see which shape you got.
    """

    def telco_balances(self, account_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Get the balances of a linked telco account.

        ``GET /v2/accounts/{id}/balances``

        Docs: https://docs.mono.co/api/telco-data/balances

        The docs show a bare array. Sandbox returned the standard envelope with the list under
        ``data``, so check ``response.raw``.
        """
        return self._request("GET", path("/v2/accounts/{}/balances", account_id), options=options)

    def telco_details(self, account_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Get the details of a linked telco account.

        ``GET /v2/accounts/{id}``

        Docs: https://docs.mono.co/api/telco-data/details
        """
        return self._request("GET", path("/v2/accounts/{}", account_id), options=options)

    def telco_identity(self, account_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Get the identity details of a linked telco account.

        ``GET /v2/accounts/{id}/identity``

        Docs: https://docs.mono.co/api/telco-data/identity
        """
        return self._request("GET", path("/v2/accounts/{}/identity", account_id), options=options)

    def telco_login(
        self, *, phone: str, provider: str, options: Optional[RequestOptions] = None
    ) -> R:
        """Start linking a telco account by sending an OTP to the customer's phone.

        ``POST /v2/telecom/auth``

        Docs: https://docs.mono.co/api/telco-data/login

        ``data.session_id`` in the response is the ``session_id`` for
        :meth:`telco_otp_verification`.

        Args:
            phone: e.g. ``"08012345678"``.
            provider: Telco provider. Documented as "Airtel, MTN", but the sample request
                sends ``"airtel"``. The value is sent as given.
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
        """Verify the OTP that :meth:`telco_login` sent to the customer.

        ``POST /v2/telecom/verify``

        Docs: https://docs.mono.co/api/telco-data/otp-verification

        ``data.code`` in the response is the ``code`` for :meth:`telco_token_exchange`.

        Args:
            otp: The OTP the customer received.
            session_id: ``data.session_id`` from :meth:`telco_login`. Sent as the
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
        """Exchange the code from OTP verification for the telco account id.

        ``POST /v2/accounts/auth``

        Docs: https://docs.mono.co/api/telco-data/token-exchange

        The docs show a bare ``{"id": "<account id>"}``. Sandbox returned the standard
        envelope with the id at ``data.id``, so check ``response.raw``.

        Args:
            code: ``data.code`` from :meth:`telco_otp_verification`.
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
        """List the transactions of a linked telco account.

        ``GET /v2/accounts/{id}/transactions``

        Docs: https://docs.mono.co/api/telco-data/transactions

        The docs show pagination under ``paging``. In sandbox, a reply with no transactions
        had ``meta`` and no ``data`` key, so check ``response.raw``.

        Args:
            start: Start date, e.g. ``"01-10-2020"``.
            end: End date, e.g. ``"07-10-2020"``.
            narration: Filter by narration, e.g. ``"VTU"``.
            type: ``"debit"`` or ``"credit"``.
            paginate: ``False`` to return everything at once, ``True`` to paginate.
            limit: Number of transactions per call.
            page: Page number. Not in the reference; implied by the ``paging.next`` link.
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
