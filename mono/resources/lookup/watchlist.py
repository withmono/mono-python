"""Watchlist (AML) screening operations."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Optional

from ..._transport import R, RequestOptions
from ..._utils import clean, path, require_fields
from .._base import Resource

_WATCHLIST = "/v3/lookup/watchlist"


def _require_screening_fields(
    operation: str,
    *,
    type: str,
    date_of_birth: Optional[str],
    gender: Optional[str],
    address: Optional[str],
    options: Optional[RequestOptions],
) -> None:
    """Raise ``ValueError`` when a field that ``type`` requires is missing."""
    required: dict[str, dict[str, Any]] = {}
    if type == "individual":
        required['type is "individual"'] = {"date_of_birth": date_of_birth, "gender": gender}
    elif type == "entity":
        required['type is "entity"'] = {"address": address}
    require_fields(operation, required, options)


class Watchlist(Resource[R]):
    """Watchlist screening endpoints.

    A screening checks one individual or entity once. Monitoring keeps checking until
    you stop it. ``screening_id`` is the id of a screening.
    """

    def submit_screening(
        self,
        *,
        type: str,
        name: str,
        country: str,
        date_of_birth: Optional[str] = None,
        gender: Optional[str] = None,
        bvn: Optional[str] = None,
        address: Optional[str] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Screen one individual or entity.

        ``POST /v3/lookup/watchlist``

        Docs: https://docs.mono.co/api/watchlist/submit-screening

        An ``individual`` needs ``date_of_birth`` and ``gender``. An ``entity`` needs
        ``address``.

        Args:
            type: ``individual`` or ``entity``.
            name: Full name of the individual or entity.
            country: Two-letter country code, e.g. ``ng``.
            date_of_birth: ``YYYY-MM-DD``. Required when ``type`` is ``individual``.
            gender: e.g. ``female``. Required when ``type`` is ``individual``.
            bvn: Optional extra identifier for an individual.
            address: Required when ``type`` is ``entity``.

        Raises:
            ValueError: A field that ``type`` requires is missing. Raised before any request
                is sent. A field passed in ``options["body"]`` counts as given.
        """
        _require_screening_fields(
            "submit_screening",
            type=type,
            date_of_birth=date_of_birth,
            gender=gender,
            address=address,
            options=options,
        )
        return self._request(
            "POST",
            _WATCHLIST,
            body=clean(
                {
                    "type": type,
                    "name": name,
                    "date_of_birth": date_of_birth,
                    "gender": gender,
                    "bvn": bvn,
                    "address": address,
                    "country": country,
                }
            ),
            options=options,
        )

    def batch_screening(
        self,
        *,
        entries: Sequence[Mapping[str, Any]],
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Screen many individuals or entities in one call.

        ``POST /v3/lookup/watchlist/batch``

        Docs: https://docs.mono.co/api/watchlist/batch-screening

        ``data`` in the response is a list of screening ids, for
        :meth:`get_screening_result`.

        Args:
            entries: 1 to 1000 objects, sent as given. Each takes the same fields as
                :meth:`submit_screening`: ``type``, ``name`` and ``country``, plus
                ``date_of_birth`` and ``gender`` (``bvn`` optional) for an individual, or
                ``address`` for an entity.
        """
        return self._request(
            "POST",
            _WATCHLIST + "/batch",
            body={"entries": entries},
            options=options,
        )

    def get_screening_result(
        self, screening_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Get the result of a screening.

        ``GET /v3/lookup/watchlist/{id}``

        Docs: https://docs.mono.co/api/watchlist/get-screening-result
        """
        return self._request("GET", path(_WATCHLIST + "/{}", screening_id), options=options)

    def get_screening_report(
        self, screening_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Download the report of a screening as a PDF.

        ``GET /v3/lookup/watchlist/{id}/report``

        Docs: https://docs.mono.co/api/watchlist/get-screening-report

        A successful response is a PDF, not JSON. Read the bytes from
        ``response.content``; ``response.raw`` is ``None``. Errors are still JSON, which
        is why the SDK sends ``Accept: application/pdf, application/json``.
        """
        return self._request(
            "GET",
            path(_WATCHLIST + "/{}/report", screening_id),
            headers={"Accept": "application/pdf, application/json"},
            options=options,
        )

    def get_audit_log(self, screening_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Get the audit log of a screening.

        ``GET /v3/lookup/watchlist/{id}/audit-log``

        Docs: https://docs.mono.co/api/watchlist/get-audit-log
        """
        return self._request(
            "GET", path(_WATCHLIST + "/{}/audit-log", screening_id), options=options
        )

    def start_monitoring(
        self,
        *,
        type: str,
        name: str,
        country: str,
        date_of_birth: Optional[str] = None,
        gender: Optional[str] = None,
        bvn: Optional[str] = None,
        address: Optional[str] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Start monitoring an individual or entity.

        ``POST /v3/lookup/watchlist/monitor``

        Docs: https://docs.mono.co/api/watchlist/start-monitoring

        Takes the same fields as :meth:`submit_screening`: an ``individual`` needs
        ``date_of_birth`` and ``gender``, and an ``entity`` needs ``address``. ``data.id`` in
        the response is the ``monitor_id`` for :meth:`stop_monitoring`.

        Raises:
            ValueError: A field that ``type`` requires is missing. Raised before any request
                is sent. A field passed in ``options["body"]`` counts as given.
        """
        _require_screening_fields(
            "start_monitoring",
            type=type,
            date_of_birth=date_of_birth,
            gender=gender,
            address=address,
            options=options,
        )
        return self._request(
            "POST",
            _WATCHLIST + "/monitor",
            body=clean(
                {
                    "type": type,
                    "name": name,
                    "date_of_birth": date_of_birth,
                    "gender": gender,
                    "bvn": bvn,
                    "address": address,
                    "country": country,
                }
            ),
            options=options,
        )

    def stop_monitoring(self, monitor_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Stop monitoring an individual or entity.

        ``DELETE /v3/lookup/watchlist/monitor/{id}``

        Docs: https://docs.mono.co/api/watchlist/stop-monitoring

        Args:
            monitor_id: ``data.id`` from :meth:`start_monitoring`.
        """
        return self._request(
            "DELETE", path(_WATCHLIST + "/monitor/{}", monitor_id), options=options
        )
