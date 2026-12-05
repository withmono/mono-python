"""BVN lookup operations."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from ..._transport import R, RequestOptions
from ..._utils import clean
from .._base import Resource


class Bvn(Resource[R]):
    """BVN lookup endpoints (https://docs.mono.co/api/bvn)."""

    def initiate_bvn_lookup(
        self,
        *,
        bvn: str,
        scope: Optional[str] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Initiate BVN Lookup.

        ``POST /v3/lookup/bvn/initiate``

        Docs: https://docs.mono.co/api/bvn/initiate

        The response carries ``data.session_id`` (needed by the next two steps) and the
        available verification ``methods``.

        Args:
            bvn: The 11-digit bank verification number.
            scope: ``identity`` (API default) or ``bank_accounts`` (all accounts linked
                to the BVN).
        """
        return self._request(
            "POST",
            "/v3/lookup/bvn/initiate",
            body=clean({"bvn": bvn, "scope": scope}),
            options=options,
        )

    def verify_bvn_otp(
        self,
        *,
        session_id: str,
        method: str,
        phone_number: Optional[str] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Verify BVN OTP.

        ``POST /v3/lookup/bvn/verify``

        Docs: https://docs.mono.co/api/bvn/verify-otp

        Args:
            session_id: ``data.session_id`` from Initiate BVN Lookup, sent as the
                ``x-session-id`` header.
            method: ``phone`` (primary phone number), ``phone_1`` (secondary phone
                number), ``alternate_phone`` (alternative phone number) or ``email``.
            phone_number: An alternative phone number that is not on file.
        """
        return self._request(
            "POST",
            "/v3/lookup/bvn/verify",
            body=clean({"method": method, "phone_number": phone_number}),
            headers={"x-session-id": session_id},
            options=options,
        )

    def fetch_bvn_details(
        self,
        *,
        session_id: str,
        otp: str,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Fetch BVN Details.

        ``POST /v3/lookup/bvn/details``

        Docs: https://docs.mono.co/api/bvn/fetch-bvn

        ``data`` is an identity object for the ``identity`` scope and a list of bank
        accounts for the ``bank_accounts`` scope.

        Args:
            session_id: ``data.session_id`` from Initiate BVN Lookup, sent as the
                ``x-session-id`` header.
            otp: The OTP the customer received after Verify BVN OTP.
        """
        return self._request(
            "POST",
            "/v3/lookup/bvn/details",
            body=clean({"otp": otp}),
            headers={"x-session-id": session_id},
            options=options,
        )

    def fetch_bvn_details_direct(
        self,
        *,
        bvn: Optional[str] = None,
        body: Optional[Mapping[str, Any]] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Fetch BVN Details (direct route).

        ``POST /v3/lookup/bvn``

        This route is listed in the SDK coverage mapping but is absent from the API
        reference, so the request shape is unverified. The SDK sends ``body`` as given,
        with ``{"bvn": bvn}`` merged over it when ``bvn`` is provided.
        """
        payload: dict[str, Any] = dict(body or {})
        if bvn is not None:
            payload["bvn"] = bvn
        return self._request("POST", "/v3/lookup/bvn", body=payload or None, options=options)
