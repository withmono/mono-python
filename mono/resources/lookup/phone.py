"""Phone number NIN lookup operations."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from ..._transport import R, RequestOptions
from ..._utils import clean
from .._base import Resource


class Phone(Resource[R]):
    """Phone number NIN lookup endpoints (https://docs.mono.co/api/phone)."""

    def initiate_phone_number_nin_lookup(
        self,
        *,
        phone_number: str,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Initiate Phone Number NIN Lookup.

        ``POST /v3/lookup/phone/initiate``

        Docs: https://docs.mono.co/api/phone/initiate

        Sends an OTP to the customer; the response carries ``data.reference`` and
        ``data.expires_in_seconds``.

        Args:
            phone_number: Nigerian phone number linked to the NIN, e.g. ``07012300000``,
                ``+2347012300000`` or ``2347012300000``.
        """
        return self._request(
            "POST",
            "/v3/lookup/phone/initiate",
            body=clean({"phone_number": phone_number}),
            options=options,
        )

    def verify_phone_number_nin_otp(
        self,
        *,
        reference: str,
        otp: str,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Verify Phone Number NIN OTP.

        ``POST /v3/lookup/phone/verify``

        Docs: https://docs.mono.co/api/phone/verify

        Args:
            reference: ``data.reference`` from Initiate Phone Number NIN Lookup.
            otp: The OTP the customer received.
        """
        return self._request(
            "POST",
            "/v3/lookup/phone/verify",
            body=clean({"reference": reference, "otp": otp}),
            options=options,
        )

    def phone_number_nin_lookup(
        self,
        *,
        phone_number: Optional[str] = None,
        body: Optional[Mapping[str, Any]] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Phone Number NIN Lookup.

        ``POST /v3/lookup/phone``

        This route is listed in the SDK coverage mapping but is absent from the API
        reference, so the request shape is unverified. The SDK sends ``body`` as given,
        with ``{"phone_number": phone_number}`` merged over it when ``phone_number`` is
        provided. The documented flow is :meth:`initiate_phone_number_nin_lookup`
        followed by :meth:`verify_phone_number_nin_otp`.
        """
        payload: dict[str, Any] = dict(body or {})
        if phone_number is not None:
            payload["phone_number"] = phone_number
        return self._request("POST", "/v3/lookup/phone", body=payload or None, options=options)
