"""CAC (Corporate Affairs Commission) lookup operations."""

from __future__ import annotations

from typing import Optional

from ..._transport import R, RequestOptions
from ..._utils import clean, path
from .._base import Resource


class Cac(Resource[R]):
    """CAC lookup endpoints (https://docs.mono.co/api/cac).

    ``company_id`` is the ``id`` of a company returned by :meth:`lookup_a_business`.
    """

    def lookup_a_business(
        self,
        *,
        search: str,
        exact: Optional[bool] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Lookup a Business.

        ``GET /v3/lookup/cac``

        Docs: https://docs.mono.co/api/cac/business

        Args:
            search: Name or RC number of the company.
            exact: ``True`` returns only names starting with the exact search term;
                ``False`` (API default) returns any business containing it.
        """
        return self._request(
            "GET",
            "/v3/lookup/cac",
            query=clean({"search": search, "exact": exact}),
            options=options,
        )

    def lookup_shareholder_details(
        self, company_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Lookup Shareholder Details.

        ``GET /v3/lookup/cac/company/{id}``

        Docs: https://docs.mono.co/api/cac/shareholder
        """
        return self._request("GET", path("/v3/lookup/cac/company/{}", company_id), options=options)

    def lookup_the_directors(
        self, company_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Lookup the Directors.

        ``GET /v3/lookup/cac/company/{id}/directors``

        Docs: https://docs.mono.co/api/cac/directors
        """
        return self._request(
            "GET", path("/v3/lookup/cac/company/{}/directors", company_id), options=options
        )

    def lookup_a_secretary(self, company_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Lookup a Secretary.

        ``GET /v3/lookup/cac/company/{id}/secretary``

        Docs: https://docs.mono.co/api/cac/secretary
        """
        return self._request(
            "GET", path("/v3/lookup/cac/company/{}/secretary", company_id), options=options
        )

    def lookup_persons_with_significant_control(
        self, company_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Lookup Persons with Significant Control.

        ``GET /v3/lookup/cac/company/{id}/psc``

        Docs: https://docs.mono.co/api/cac/psc
        """
        return self._request(
            "GET", path("/v3/lookup/cac/company/{}/psc", company_id), options=options
        )

    def lookup_company_profile(
        self, rc_number: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Lookup Company Profile.

        ``GET /v3/lookup/cac/profile/{rcnumber}``

        Docs: https://docs.mono.co/api/cac/profile

        Args:
            rc_number: The RC number of the company (not the CAC company id).
        """
        return self._request("GET", path("/v3/lookup/cac/profile/{}", rc_number), options=options)

    def cac_status_report(self, company_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """CAC Status Report.

        ``GET /v3/lookup/cac/company/{id}/status-report``

        Docs: https://docs.mono.co/api/cac/status-report

        The success response is a PDF (``application/pdf``), not JSON: the bytes are in
        ``response.content`` and ``response.raw`` is ``None``. The SDK therefore sends
        ``Accept: application/pdf, application/json`` (errors are still JSON).
        """
        return self._request(
            "GET",
            path("/v3/lookup/cac/company/{}/status-report", company_id),
            headers={"Accept": "application/pdf, application/json"},
            options=options,
        )

    def lookup_change_of_name(
        self, company_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Lookup Change of Name.

        ``GET /v3/lookup/cac/company/{id}/change-of-name``

        Docs: https://docs.mono.co/api/cac/change-of-name
        """
        return self._request(
            "GET", path("/v3/lookup/cac/company/{}/change-of-name", company_id), options=options
        )

    def lookup_previous_address(
        self, company_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Lookup Previous Address.

        ``GET /v3/lookup/cac/company/{id}/previous-address``

        Docs: https://docs.mono.co/api/cac/previous-address
        """
        return self._request(
            "GET",
            path("/v3/lookup/cac/company/{}/previous-address", company_id),
            options=options,
        )
