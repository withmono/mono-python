"""Lookup (identity and business verification) operations."""

from __future__ import annotations

from typing import Optional

from ..._transport import R, RequestOptions, Transport
from ..._utils import clean, path
from .._base import Resource
from .bvn import Bvn
from .cac import Cac
from .phone import Phone
from .watchlist import Watchlist

__all__ = ["Bvn", "Cac", "Lookup", "Phone", "Watchlist"]


class Lookup(Resource[R]):
    """Lookup endpoints.

    The methods here are single-call lookups. The grouped ones are on the
    sub-resources :attr:`bvn`, :attr:`cac`, :attr:`phone` and :attr:`watchlist`.

    Dates of birth are ``YYYY-MM-DD`` strings.
    """

    bvn: Bvn[R]
    cac: Cac[R]
    phone: Phone[R]
    watchlist: Watchlist[R]

    def __init__(self, transport: Transport[R]) -> None:
        super().__init__(transport)
        self.bvn = Bvn(transport)
        self.cac = Cac(transport)
        self.phone = Phone(transport)
        self.watchlist = Watchlist(transport)

    def account_number_lookup(
        self,
        *,
        nip_code: str,
        account_number: str,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Look up the details of a bank account from its account number.

        ``POST /v3/lookup/account-number``

        Docs: https://docs.mono.co/api/lookup/account-number

        Args:
            nip_code: NIP code of the account's bank, from :meth:`banks_listing_nip`.
        """
        return self._request(
            "POST",
            "/v3/lookup/account-number",
            body=clean({"nip_code": nip_code, "account_number": account_number}),
            options=options,
        )

    def house_address_verification(
        self,
        *,
        meter_number: str,
        address: str,
        disco_code: str,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Verify a house address against its electricity meter.

        ``POST /v3/lookup/address``

        Docs: https://docs.mono.co/api/lookup/address

        Args:
            disco_code: Code of the electricity distribution company or state, e.g.
                ``IKEJA``, ``EKO``, ``ABUJA``, ``PH``, ``LAGOS``, ``FCT``. The docs page has
                the full list.
        """
        return self._request(
            "POST",
            "/v3/lookup/address",
            body=clean(
                {"meter_number": meter_number, "address": address, "disco_code": disco_code}
            ),
            options=options,
        )

    def banks_listing_nip(self, *, options: Optional[RequestOptions] = None) -> R:
        """List banks with their NIP codes.

        ``GET /v3/lookup/banks``

        Docs: https://docs.mono.co/api/lookup/bank-listing-nip
        """
        return self._request("GET", "/v3/lookup/banks", options=options)

    def credit_history(
        self,
        provider: str,
        *,
        bvn: str,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Get a person's credit history from a credit bureau, by BVN.

        ``POST /v3/lookup/credit-history/{provider}``

        Docs: https://docs.mono.co/api/lookup/credit-history

        Args:
            provider: Which bureau to ask: ``xds`` (First Central Credit Bureau), ``crc``
                (Credit Bureau Limited) or ``all`` (both).
        """
        return self._request(
            "POST",
            path("/v3/lookup/credit-history/{}", provider),
            body=clean({"bvn": bvn}),
            options=options,
        )

    def drivers_license_lookup(
        self,
        *,
        license_number: str,
        date_of_birth: str,
        first_name: str,
        last_name: str,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Look up a driver's license.

        ``POST /v3/lookup/driver_license``

        Docs: https://docs.mono.co/api/lookup/drivers-license

        Args:
            date_of_birth: ``YYYY-MM-DD``.
        """
        return self._request(
            "POST",
            "/v3/lookup/driver_license",
            body=clean(
                {
                    "license_number": license_number,
                    "date_of_birth": date_of_birth,
                    "first_name": first_name,
                    "last_name": last_name,
                }
            ),
            options=options,
        )

    def international_passport_lookup(
        self,
        *,
        passport_number: str,
        last_name: str,
        date_of_birth: str,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Look up an international passport.

        ``POST /v3/lookup/passport``

        Docs: https://docs.mono.co/api/lookup/intl-passport

        Args:
            last_name: Last name as written on the passport.
            date_of_birth: ``YYYY-MM-DD``.
        """
        return self._request(
            "POST",
            "/v3/lookup/passport",
            body=clean(
                {
                    "passport_number": passport_number,
                    "last_name": last_name,
                    "date_of_birth": date_of_birth,
                }
            ),
            options=options,
        )

    def mashup_lookup(
        self,
        *,
        nin: str,
        bvn: str,
        date_of_birth: str,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Look up a person by NIN and BVN in one call.

        ``POST /v3/lookup/mashup``

        Docs: https://docs.mono.co/api/lookup/mashup

        Args:
            nin: 11-digit NIN.
            bvn: 11-digit BVN.
            date_of_birth: ``YYYY-MM-DD``.
        """
        return self._request(
            "POST",
            "/v3/lookup/mashup",
            body=clean({"nin": nin, "bvn": bvn, "date_of_birth": date_of_birth}),
            options=options,
        )

    def nin_lookup(
        self,
        *,
        nin: str,
        date_of_birth: Optional[str] = None,
        output: Optional[str] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Look up a NIN, as JSON or as a PDF.

        ``POST /v3/lookup/nin``

        Docs: https://docs.mono.co/api/lookup/nin

        Args:
            date_of_birth: ``YYYY-MM-DD``.
            output: Pass ``pdf`` to have a PDF generated. The response then has
                ``data.pdf`` with ``jobId`` and ``status``, plus ``url`` once the status
                is ``completed``. While it is ``processing``, check on it with
                :meth:`poll_nin_job`. Sent as a query parameter.
        """
        return self._request(
            "POST",
            "/v3/lookup/nin",
            query=clean({"output": output}),
            body=clean({"nin": nin, "date_of_birth": date_of_birth}),
            options=options,
        )

    def poll_nin_job(self, job_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Check on a NIN PDF that is still being generated.

        ``GET /v3/lookup/nin/{jobId}/job``

        Docs: https://docs.mono.co/api/lookup/nin/job

        Args:
            job_id: ``data.pdf.jobId`` from :meth:`nin_lookup` called with ``output="pdf"``.
        """
        return self._request("GET", path("/v3/lookup/nin/{}/job", job_id), options=options)

    def tin_lookup(
        self,
        *,
        number: str,
        channel: str,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Run a TIN lookup, by TIN or by CAC registration number.

        ``POST /v3/lookup/tin``

        Docs: https://docs.mono.co/api/lookup/tin

        Args:
            number: The TIN or the CAC registration number.
            channel: Which of the two ``number`` is: ``TIN`` or ``CAC``.
        """
        return self._request(
            "POST",
            "/v3/lookup/tin",
            body=clean({"number": number, "channel": channel}),
            options=options,
        )
