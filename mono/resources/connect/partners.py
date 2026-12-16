"""Connect Partners API operations."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from ..._transport import R, RequestOptions
from ..._utils import clean
from .._base import Resource


class Partners(Resource[R]):
    """Connect Partners endpoints.

    Linking an account takes up to four calls:

    1. :meth:`create_account_linking_session` returns ``data.session.id``.
    2. :meth:`login` takes that id as ``session_id`` (sent as the ``x-session-id`` header).
       If ``responseCode`` is ``99``, ``data.code`` is returned and linking is complete.
    3. Only for ``101`` (pick an account) or ``102`` (more input, such as an OTP):
       :meth:`commit_session` takes the same ``session_id`` and returns ``data.code``.
    4. ``connect.auth.exchange_token`` turns the code into the account id.
    """

    def create_account_linking_session(
        self,
        *,
        customer: Mapping[str, Any],
        scope: str,
        institution: Optional[str] = None,
        auth_method: Optional[str] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Create a session for linking a customer's bank account.

        ``POST /v2/connect/session``

        Docs: https://docs.mono.co/api/bank-data/partners-api/create-session

        ``data.session.id`` in the response is the ``session_id`` for :meth:`login` and
        :meth:`commit_session`.

        Args:
            customer: ``{"name": ..., "email": ...}``, or ``{"id": ...}`` for an existing
                customer (name and email are then optional).
            scope: Documented example: ``"financial_data"``.
            institution: Institution id (a plain string here, not an object).
            auth_method: ``"mobile_banking"`` or ``"internet_banking"``.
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
        """Log the customer in to their bank in a linking session.

        ``POST /v2/connect/login``

        Docs: https://docs.mono.co/api/bank-data/partners-api/login

        If ``responseCode`` is ``99``, ``data.code`` is returned directly and
        :meth:`commit_session` is not needed. It is needed only for ``101`` (pick an
        account) or ``102`` (more input, such as an OTP).

        Banks usually ask for a username and password. :meth:`create_account_linking_session`
        lists what this bank asks for in ``data.ui.form``. Send any other field with
        ``options``, under its ``name`` there, e.g. ``options={"body": {"pin": "1234"}}``.

        Args:
            session_id: ``data.session.id`` from :meth:`create_account_linking_session`. Sent
                as the ``x-session-id`` header.
            username: The customer's bank login id, usually an email or account number.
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
        """Complete a linking session for one of the customer's accounts.

        ``POST /v2/connect/commit``

        Docs: https://docs.mono.co/api/bank-data/partners-api/commit-session

        ``data.code`` in the response is the ``code`` for ``connect.auth.exchange_token``.

        If the :meth:`login` response asks for anything other than ``otp`` or ``answer``,
        send it with ``options``, under the name given there, e.g.
        ``options={"body": {"pin": "1234"}}``.

        Args:
            session_id: Connect session id, sent as the ``x-session-id`` header.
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
        """Create a session for reauthorising a linked account.

        ``POST /v2/connect/reauth/session``

        Docs: https://docs.mono.co/api/bank-data/partners-api/reauth-session

        This call creates the reauth session, so it takes no ``x-session-id`` header.

        When no further input is needed, the response has ``data.code`` (with
        ``data.responseCode`` 99). Otherwise ``data.responseCode`` is 102 and the response
        has ``data.userInput`` and ``data.session``.

        Args:
            account: Account id of the linked account.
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
        """Log the customer in to their bank in a reauth session.

        ``POST /v2/connect/reauth/login``

        Docs: https://docs.mono.co/api/bank-data/partners-api/reauth-login

        Args:
            session_id: Reauth session id, sent as the ``x-session-id`` header.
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
        """Get test bank login credentials for a sandbox session.

        ``GET /v2/connect/sandbox``

        Docs: https://docs.mono.co/api/bank-data/partners-api/sandbox-credentials

        The method is GET, as in the sandbox guide
        (https://docs.mono.co/docs/financial-data/partners-api-guide/sandbox-guide).
        The reference page header says POST, but the API answers a POST with
        404 "Resource does not exist"; the GET was accepted by the sandbox.

        The credentials are under ``data.credentials``; pass their ``values`` to
        :meth:`login`.

        Args:
            session_id: Connect session id, sent as the ``x-session-id`` header.
        """
        return self._request(
            "GET",
            "/v2/connect/sandbox",
            headers={"x-session-id": session_id},
            options=options,
        )
