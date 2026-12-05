"""Watchlist (AML) screening operations."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Optional

from ..._transport import R, RequestOptions
from ..._utils import clean, path
from .._base import Resource


class Watchlist(Resource[R]):
    """Watchlist screening endpoints (https://docs.mono.co/api/watchlist)."""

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
        """Submit Screening.

        ``POST /v3/lookup/watchlist``

        Docs: https://docs.mono.co/api/watchlist/submit-screening

        Args:
            type: ``individual`` or ``entity``.
            name: Full name of the individual or entity.
            country: Two-letter country code, e.g. ``ng``.
            date_of_birth: ``yyyy-mm-dd``; required by the API for ``individual``.
            gender: e.g. ``female``; required by the API for ``individual``.
            bvn: Optional identifier for individual screenings.
            address: Required by the API for ``entity``.
        """
        return self._request(
            "POST",
            "/v3/lookup/watchlist",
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
        """Batch Screening.

        ``POST /v3/lookup/watchlist/batch``

        Docs: https://docs.mono.co/api/watchlist/batch-screening

        ``data`` in the response is a list of screening ids.

        Args:
            entries: 1 to 1000 screening objects, sent as given. Each takes the Submit
                Screening fields: ``type`` (``individual`` or ``entity``), ``name``,
                ``country``, plus ``date_of_birth`` and ``gender`` for individuals
                (``bvn`` optional) or ``address`` for entities.
        """
        return self._request(
            "POST",
            "/v3/lookup/watchlist/batch",
            body={"entries": entries},
            options=options,
        )

    def get_screening_result(
        self, screening_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Get Screening Result.

        ``GET /v3/lookup/watchlist/{id}``

        Docs: https://docs.mono.co/api/watchlist/get-screening-result
        """
        return self._request("GET", path("/v3/lookup/watchlist/{}", screening_id), options=options)

    def get_screening_report(
        self, screening_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Get Screening Report.

        ``GET /v3/lookup/watchlist/{id}/report``

        Docs: https://docs.mono.co/api/watchlist/get-screening-report

        The success response is a binary PDF, not JSON: the bytes are in
        ``response.content`` and ``response.raw`` is ``None``. The SDK therefore sends
        ``Accept: application/pdf, application/json`` (errors are still JSON).
        """
        return self._request(
            "GET",
            path("/v3/lookup/watchlist/{}/report", screening_id),
            headers={"Accept": "application/pdf, application/json"},
            options=options,
        )

    def get_audit_log(self, screening_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Get Audit Log.

        ``GET /v3/lookup/watchlist/{id}/audit-log``

        Docs: https://docs.mono.co/api/watchlist/get-audit-log
        """
        return self._request(
            "GET", path("/v3/lookup/watchlist/{}/audit-log", screening_id), options=options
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
        """Start Monitoring.

        ``POST /v3/lookup/watchlist/monitor``

        Docs: https://docs.mono.co/api/watchlist/start-monitoring

        Takes the same fields as :meth:`submit_screening`. ``data.id`` in the response is
        the monitoring identifier for :meth:`stop_monitoring`.
        """
        return self._request(
            "POST",
            "/v3/lookup/watchlist/monitor",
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
        """Stop Monitoring.

        ``DELETE /v3/lookup/watchlist/monitor/{id}``

        Docs: https://docs.mono.co/api/watchlist/stop-monitoring

        Args:
            monitor_id: The identifier returned by :meth:`start_monitoring`.
        """
        return self._request(
            "DELETE", path("/v3/lookup/watchlist/monitor/{}", monitor_id), options=options
        )
