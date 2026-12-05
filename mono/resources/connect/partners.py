"""Connect Partners API operations."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from ..._transport import R, RequestOptions
from ..._utils import clean
from .._base import Resource


class Partners(Resource[R]):
    """Connect Partners endpoints (https://docs.mono.co/api/bank-data/partners-api).

    Flow: :meth:`create_account_linking_session` returns ``data.session.id``; pass it as
    ``session_id`` (the ``x-session-id`` header) to :meth:`login` and :meth:`commit_session`,
    then exchange the returned ``data.code`` with ``connect.auth.exchange_token``.
    """

    def create_account_linking_session(
        self,
        *,
        customer: Mapping[str, Any],
        scope: str,
        institution: Optional[str] = None,
        auth_method: Optional[str] = None,
        redirect_url: Optional[str] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Create Account Linking Session.

        ``POST /v2/connect/session``

        Docs: https://docs.mono.co/api/bank-data/partners-api/create-session

        Args:
            customer: ``{"name": ..., "email": ...}``, or ``{"id": ...}`` for an existing
                customer (name and email are then optional).
            scope: Documented example: ``"financial_data"``.
            institution: Institution ID (a plain string here, not an object).
            auth_method: ``"mobile_banking"`` or ``"internet_banking"``.
            redirect_url: Listed by the API index but not by the operation's page; omitted
                unless given.
        """
        return self._request(
            "POST",
            "/v2/connect/session",
            body=clean(
                {
                    "customer": customer,
                    "scope": scope,
                    "institution": institution,
                    "auth_method": auth_method,
                    "redirect_url": redirect_url,
                }
            ),
            options=options,
        )

    def login(
        self,
        *,
        session_id: str,
        username: str,
        password: str,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Login.

        ``POST /v2/connect/login``

        Docs: https://docs.mono.co/api/bank-data/partners-api/login

        Args:
            session_id: Connect session ID, sent as the ``x-session-id`` header.
            username: Account number of the customer's bank account.
        """
        return self._request(
            "POST",
            "/v2/connect/login",
            body=clean({"username": username, "password": password}),
            headers={"x-session-id": session_id},
            options=options,
        )

    def commit_session(
        self,
        *,
        session_id: str,
        account_number: str,
        otp: Optional[str] = None,
        answer: Optional[str] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Commit Session.

        ``POST /v2/connect/commit``

        Docs: https://docs.mono.co/api/bank-data/partners-api/commit-session

        Args:
            session_id: Connect session ID, sent as the ``x-session-id`` header.
            account_number: Sent as ``accountNumber``.
            otp: Required only when the session expects an OTP.
            answer: Required only when the session expects an answer.
        """
        return self._request(
            "POST",
            "/v2/connect/commit",
            body=clean({"accountNumber": account_number, "otp": otp, "answer": answer}),
            headers={"x-session-id": session_id},
            options=options,
        )

    def reauth_session(
        self,
        *,
        account: str,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Reauth Session.

        ``POST /v2/connect/reauth/session``

        Docs: https://docs.mono.co/api/bank-data/partners-api/reauth-session

        Args:
            account: Account ID of the connected account.

        This operation takes no ``x-session-id`` header: it creates the reauth session.

        When no further input is needed ``data.code`` is returned (``data.responseCode`` 99);
        otherwise ``data.responseCode`` is 102 with ``data.userInput`` and ``data.session``.
        """
        return self._request(
            "POST",
            "/v2/connect/reauth/session",
            body=clean({"account": account}),
            options=options,
        )

    def reauth_login(
        self,
        *,
        session_id: str,
        username: str,
        password: str,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Reauth Login.

        ``POST /v2/connect/reauth/login``

        Docs: https://docs.mono.co/api/bank-data/partners-api/reauth-login

        Args:
            session_id: Reauth session ID, sent as the ``x-session-id`` header.
        """
        return self._request(
            "POST",
            "/v2/connect/reauth/login",
            body=clean({"username": username, "password": password}),
            headers={"x-session-id": session_id},
            options=options,
        )

    def retrieve_sandbox_credentials(
        self,
        *,
        session_id: str,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Retrieve Sandbox Credentials.

        ``POST /v2/connect/sandbox``

        Docs: https://docs.mono.co/api/bank-data/partners-api/sandbox-credentials

        Args:
            session_id: Connect session ID, sent as the ``x-session-id`` header.
        """
        return self._request(
            "POST",
            "/v2/connect/sandbox",
            headers={"x-session-id": session_id},
            options=options,
        )
