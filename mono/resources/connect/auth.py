"""Connect authorisation operations."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from ..._transport import R, RequestOptions
from ..._utils import clean
from .._base import Resource


class Auth(Resource[R]):
    """Connect authorisation endpoints."""

    def exchange_token(self, *, code: str, options: Optional[RequestOptions] = None) -> R:
        """Exchange the code from Mono Connect for an account id.

        ``POST /v2/accounts/auth``

        Docs: https://docs.mono.co/api/bank-data/authorisation/exchange-token

        ``data.id`` in the response is the account id that the other Connect operations take.

        Args:
            code: The code returned by Mono Connect, or by the Partners commit and reauth calls.
        """
        return self._request(
            "POST", "/v2/accounts/auth", body=clean({"code": code}), options=options
        )

    def initiate_account_linking(
        self,
        *,
        customer: Mapping[str, Any],
        scope: str,
        redirect_url: str,
        institution: Optional[Mapping[str, Any]] = None,
        meta: Optional[Mapping[str, Any]] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Start linking a customer's bank account.

        ``POST /v2/accounts/initiate``

        Docs: https://docs.mono.co/api/bank-data/authorisation/initiate-account-linking

        Args:
            customer: ``{"name": ..., "email": ...}``, or ``{"id": ...}`` for an existing
                customer (name and email are then optional).
            scope: Documented value: ``"auth"``.
            redirect_url: A valid URL including the protocol (``https://``).
            institution: ``{"id": ..., "auth_method": ...}``. ``auth_method`` is
                ``"mobile_banking"`` or ``"internet_banking"``.
            meta: ``{"ref": ...}``, a unique reference of at least 10 characters.
        """
        return self._request(
            "POST",
            "/v2/accounts/initiate",
            body=clean(
                {
                    "customer": customer,
                    "scope": scope,
                    "institution": institution,
                    "meta": meta,
                    "redirect_url": redirect_url,
                }
            ),
            options=options,
        )

    def account_reauthorisation(
        self,
        *,
        account: str,
        redirect_url: str,
        scope: str = "reauth",
        meta: Optional[Mapping[str, Any]] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Start reauthorising an account that is already linked.

        ``POST /v2/accounts/initiate``

        Docs: https://docs.mono.co/api/bank-data/authorisation/initiate-account-reauth

        Args:
            account: Account id from :meth:`exchange_token`.
            redirect_url: A valid URL including the protocol (``https://``).
            scope: Documented value: ``"reauth"`` (the default).
            meta: ``{"ref": ...}``, your own reference for this request.
        """
        return self._request(
            "POST",
            "/v2/accounts/initiate",
            body=clean(
                {
                    "account": account,
                    "scope": scope,
                    "meta": meta,
                    "redirect_url": redirect_url,
                }
            ),
            options=options,
        )
