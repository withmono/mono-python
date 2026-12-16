"""BVN lookup operations."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from ..._transport import R, RequestOptions
from ..._utils import clean, require_fields
from .._base import Resource


class Bvn(Resource[R]):
    """BVN lookup endpoints.

    A BVN lookup takes three calls:

    1. :meth:`initiate_bvn_lookup` returns ``data.session_id`` and the ways the customer
       can receive an OTP.
    2. :meth:`verify_bvn_otp` sends the OTP by the way you pick.
    3. :meth:`fetch_bvn_details` hands in the OTP and returns the BVN details.
    """

    def initiate_bvn_lookup(
        self,
        *,
        bvn: str,
        scope: Optional[str] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Start a BVN lookup (step 1 of 3).

        ``POST /v3/lookup/bvn/initiate``

        Docs: https://docs.mono.co/api/bvn/initiate

        The response has ``data.session_id``, which the next two steps need, and the
        verification ``methods`` available for this BVN.

        Args:
            bvn: The 11-digit bank verification number.
            scope: What to fetch: ``identity`` (API default) or ``bank_accounts`` (all
                accounts linked to the BVN).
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
        """Send the customer an OTP by the chosen method (step 2 of 3).

        ``POST /v3/lookup/bvn/verify``

        Docs: https://docs.mono.co/api/bvn/verify-otp

        Args:
            session_id: ``data.session_id`` from :meth:`initiate_bvn_lookup`. Sent as the
                ``x-session-id`` header.
            method: Where the OTP goes. Use one of the methods :meth:`initiate_bvn_lookup`
                returned for this BVN: the ``method`` of an entry in ``data.methods``.
                Examples: ``phone`` (primary phone number), ``phone_1`` (secondary phone
                number), ``alternate_phone`` (a number not on file) and ``email``.
            phone_number: The phone number for the chosen method. Required when ``method``
                is ``phone``, ``phone_1`` or ``alternate_phone``. For ``phone`` and
                ``phone_1``, give the full number on file for the customer, which the
                methods list shows partly hidden. Mono refuses any other number.

        Raises:
            ValueError: ``method`` is ``phone``, ``phone_1`` or ``alternate_phone`` and
                ``phone_number`` is missing. Raised before any request is sent. A
                ``phone_number`` passed in ``options["body"]`` counts as given.
        """
        if method in ("phone", "phone_1", "alternate_phone"):
            required = {f'method is "{method}"': {"phone_number": phone_number}}
            require_fields("verify_bvn_otp", required, options)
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
        """Submit the OTP and get the BVN details (step 3 of 3).

        ``POST /v3/lookup/bvn/details``

        Docs: https://docs.mono.co/api/bvn/fetch-bvn

        ``data`` depends on the ``scope`` chosen in step 1: an identity object for
        ``identity``, a list of bank accounts for ``bank_accounts``.

        Args:
            session_id: ``data.session_id`` from :meth:`initiate_bvn_lookup`. Sent as the
                ``x-session-id`` header.
            otp: The OTP the customer received after :meth:`verify_bvn_otp`.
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
        """Fetch BVN details in one call, on a route the docs do not describe.

        ``POST /v3/lookup/bvn``

        The route is in the SDK coverage mapping but not in the API reference, so the
        request shape is unverified. Prefer the three-step flow on this class.

        Args:
            bvn: Sent as the ``bvn`` field. Overrides a ``bvn`` key in ``body``.
            body: Any other fields to send, as given.
        """
        payload: dict[str, Any] = dict(body or {})
        if bvn is not None:
            payload["bvn"] = bvn
        # An empty payload means "send no body at all", not an empty JSON object.
        return self._request("POST", "/v3/lookup/bvn", body=payload or None, options=options)
