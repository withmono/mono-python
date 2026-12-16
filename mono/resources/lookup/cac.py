"""CAC (Corporate Affairs Commission) lookup operations."""

from __future__ import annotations

from typing import Optional

from ..._transport import R, RequestOptions
from ..._utils import clean, path
from .._base import Resource

_COMPANY = "/v3/lookup/cac/company"


class Cac(Resource[R]):
    """CAC lookup endpoints.

    Find the company with :meth:`lookup_a_business` first. The ``id`` of a result is the
    ``company_id`` most other methods take.
    """

    def lookup_a_business(
        self,
        *,
        search: str,
        exact: Optional[bool] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Search for a company by name or RC number.

        ``GET /v3/lookup/cac``

        Docs: https://docs.mono.co/api/cac/business

        Args:
            search: Name or RC number of the company.
            exact: ``True`` returns only names that start with the search term. ``False``
                (API default) returns any business whose name contains it.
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
        """Get the shareholders of a company.

        ``GET /v3/lookup/cac/company/{id}``

        Docs: https://docs.mono.co/api/cac/shareholder
        """
        return self._request("GET", path(_COMPANY + "/{}", company_id), options=options)

    def lookup_the_directors(
        self, company_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Get the directors of a company.

        ``GET /v3/lookup/cac/company/{id}/directors``

        Docs: https://docs.mono.co/api/cac/directors
        """
        return self._request("GET", path(_COMPANY + "/{}/directors", company_id), options=options)

    def lookup_a_secretary(self, company_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Get the secretary of a company.

        ``GET /v3/lookup/cac/company/{id}/secretary``

        Docs: https://docs.mono.co/api/cac/secretary
        """
        return self._request("GET", path(_COMPANY + "/{}/secretary", company_id), options=options)

    def lookup_persons_with_significant_control(
        self, company_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Get the persons with significant control (PSC) of a company.

        ``GET /v3/lookup/cac/company/{id}/psc``

        Docs: https://docs.mono.co/api/cac/psc
        """
        return self._request("GET", path(_COMPANY + "/{}/psc", company_id), options=options)

    def lookup_company_profile(
        self, rc_number: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Get a company's profile by RC number.

        ``GET /v3/lookup/cac/profile/{rcnumber}``

        Docs: https://docs.mono.co/api/cac/profile

        Args:
            rc_number: The company's RC number. This is not the ``company_id``.
        """
        return self._request("GET", path("/v3/lookup/cac/profile/{}", rc_number), options=options)

    def cac_status_report(self, company_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Download a company's status report as a PDF.

        ``GET /v3/lookup/cac/company/{id}/status-report``

        Docs: https://docs.mono.co/api/cac/status-report

        A successful response is a PDF, not JSON. Read the bytes from
        ``response.content``; ``response.raw`` is ``None``. Errors are still JSON, which
        is why the SDK sends ``Accept: application/pdf, application/json``.
        """
        return self._request(
            "GET",
            path(_COMPANY + "/{}/status-report", company_id),
            headers={"Accept": "application/pdf, application/json"},
            options=options,
        )

    def lookup_change_of_name(
        self, company_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Get a company's changes of name.

        ``GET /v3/lookup/cac/company/{id}/change-of-name``

        Docs: https://docs.mono.co/api/cac/change-of-name
        """
        return self._request(
            "GET", path(_COMPANY + "/{}/change-of-name", company_id), options=options
        )

    def lookup_previous_address(
        self, company_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Get a company's previous addresses.

        ``GET /v3/lookup/cac/company/{id}/previous-address``

        Docs: https://docs.mono.co/api/cac/previous-address
        """
        return self._request(
            "GET",
            path(_COMPANY + "/{}/previous-address", company_id),
            options=options,
        )
