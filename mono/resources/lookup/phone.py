"""Phone number NIN lookup operations."""

from __future__ import annotations

from typing import Optional

from ..._transport import R, RequestOptions
from ..._utils import clean
from .._base import Resource


class Phone(Resource[R]):
    """Phone number NIN lookup endpoints.

    :meth:`phone_number_nin_lookup` does the lookup in one call. To have the customer
    confirm with an OTP, use two calls: :meth:`initiate_phone_number_nin_lookup` sends the
    OTP, then :meth:`verify_phone_number_nin_otp` hands it in.
    """

    def initiate_phone_number_nin_lookup(
        self,
        *,
        phone_number: str,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Start a lookup by sending an OTP to the phone number (step 1 of 2).

        ``POST /v3/lookup/phone/initiate``

        Docs: https://docs.mono.co/api/phone/initiate

        The response has ``data.reference``, which step 2 needs, and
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
        """Submit the OTP to complete the lookup (step 2 of 2).

        ``POST /v3/lookup/phone/verify``

        Docs: https://docs.mono.co/api/phone/verify

        Args:
            reference: ``data.reference`` from :meth:`initiate_phone_number_nin_lookup`.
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
        phone_number: str,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Look up the NIN linked to a phone number in one call, without an OTP step.

        ``POST /v3/lookup/phone``

        Docs: https://docs.mono.co/api/phone

        Args:
            phone_number: Nigerian phone number linked to the NIN: 11 to 14 digits,
                optionally starting with ``+``.
        """
        return self._request(
            "POST",
            "/v3/lookup/phone",
            body=clean({"phone_number": phone_number}),
            options=options,
        )
