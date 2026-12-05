"""Connect authorisation operations."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from ..._transport import R, RequestOptions
from ..._utils import clean
from .._base import Resource


class Auth(Resource[R]):
    """Connect authorisation endpoints (https://docs.mono.co/api/bank-data/authorisation)."""

    def exchange_token(self, *, code: str, options: Optional[RequestOptions] = None) -> R:
        """Exchange Token.

        ``POST /v2/accounts/auth``

        Docs: https://docs.mono.co/api/bank-data/authorisation/exchange-token

        Args:
            code: Code returned from Mono Connect (or from the Partners commit/reauth calls).
                The response ``data.id`` is the account ID used by the other Connect operations.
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
        """Initiate Account Linking.

        ``POST /v2/accounts/initiate``

        Docs: https://docs.mono.co/api/bank-data/authorisation/initiate-account-linking

        Args:
            customer: ``{"name": ..., "email": ...}``, or ``{"id": ...}`` for an existing
                customer (name and email are then optional).
            scope: Documented value: ``"auth"``.
            redirect_url: A valid URL including the protocol (``https://``).
            institution: Optional ``{"id": ..., "auth_method": ...}``; ``auth_method`` is
                ``"mobile_banking"`` or ``"internet_banking"``.
            meta: Optional ``{"ref": ...}``, a unique reference (minimum of 10 characters).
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
        """Account Reauthorisation.

        ``POST /v2/accounts/initiate``

        Docs: https://docs.mono.co/api/bank-data/authorisation/initiate-account-reauth

        Args:
            account: Account ID returned from token exchange.
            redirect_url: A valid URL including the protocol (``https://``).
            scope: Documented value: ``"reauth"`` (the default).
            meta: Optional ``{"ref": ...}``, a unique reference (minimum of 10 characters).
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
