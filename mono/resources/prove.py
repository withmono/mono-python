"""Prove (customer onboarding and KYC) operations."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Optional

from .._transport import R, RequestOptions
from .._utils import clean, path
from ._base import Resource


class Prove(Resource[R]):
    """Prove endpoints (https://docs.mono.co/api/prove)."""

    def initiate_prove(
        self,
        *,
        customer: Mapping[str, Any],
        reference: str,
        kyc_level: str,
        identities: Optional[Sequence[str]] = None,
        redirect_url: Optional[str] = None,
        bank_accounts: Optional[bool] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Initiate Prove.

        ``POST /v1/prove/initiate``

        Docs: https://docs.mono.co/api/prove/initiate

        Args:
            customer: Sent as given. Keys: ``name`` and ``phone`` (required; the phone
                must be linked to the customer's BVN), optional ``email``, ``address``
                and ``identity`` (``{"type": "bvn", "number": "..."}``).
            reference: Unique identifier for the session.
            kyc_level: ``tier_1`` (BVN and NIN with facial recognition), ``tier_2`` (adds
                a government ID document), ``tier_3`` (adds address verification) or
                ``custom`` (uses ``identities``).
            identities: Required by the API when ``kyc_level`` is ``custom``; must
                include at least one of ``bvn`` or ``nin``. Values: ``bvn``, ``nin``,
                ``address``, ``passport``, ``drivers_license``.
            redirect_url: Present in the documented examples (a URL) but not described
                in the API reference.
            bank_accounts: Present in the documented examples (``true``/``false``) but
                not described in the API reference.
        """
        return self._request(
            "POST",
            "/v1/prove/initiate",
            body=clean(
                {
                    "customer": customer,
                    "reference": reference,
                    "redirect_url": redirect_url,
                    "kyc_level": kyc_level,
                    "identities": identities,
                    "bank_accounts": bank_accounts,
                }
            ),
            options=options,
        )

    def fetch_customer_details(
        self, reference: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Fetch Customer Details.

        ``GET /v1/prove/customers/:reference``

        Docs: https://docs.mono.co/api/prove/fetch-customer-details
        """
        return self._request("GET", path("/v1/prove/customers/{}", reference), options=options)

    def fetch_all_shared_customers_details(
        self,
        *,
        page: Optional[int] = None,
        include_identity_images: Optional[bool] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Fetch All Shared Customers Details.

        ``GET /v1/prove/customers``

        Docs: https://docs.mono.co/api/prove/fetch-all-customer-details

        Args:
            page: Page number, e.g. ``1``.
            include_identity_images: ``True`` includes the liveness check image. The
                feature must be enabled for the business by Mono support.
        """
        return self._request(
            "GET",
            "/v1/prove/customers",
            query=clean({"page": page, "include_identity_images": include_identity_images}),
            options=options,
        )

    def blacklist_customer(
        self,
        *,
        reference: str,
        reason: str,
        code: str,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Blacklist Customer.

        ``POST /v1/prove/customers/blacklist``

        Docs: https://docs.mono.co/api/prove/blacklist-customer

        Args:
            reference: The customer reference.
            reason: The blacklist reason.
            code: The blacklist code. Documented codes: ``101`` Legal Violations, ``102``
                Reports from External Agencies, ``103`` Association with Blacklisted
                Entities, ``104`` Use of Verified Account for Fraudulent Activity,
                ``105`` Fraudulent Claims Against Verified Identity.
        """
        return self._request(
            "POST",
            "/v1/prove/customers/blacklist",
            body=clean({"reference": reference, "reason": reason, "code": code}),
            options=options,
        )

    def whitelist_customer(self, *, reference: str, options: Optional[RequestOptions] = None) -> R:
        """Whitelist Customer.

        ``POST /v1/prove/customers/whitelist``

        Docs: https://docs.mono.co/api/prove/whitelist-customer
        """
        return self._request(
            "POST",
            "/v1/prove/customers/whitelist",
            body=clean({"reference": reference}),
            options=options,
        )

    def revoke_data_access(self, reference: str, *, options: Optional[RequestOptions] = None) -> R:
        """Revoke Data Access.

        ``DELETE /v1/prove/customers/:reference``

        Docs: https://docs.mono.co/api/prove/revoke-data-access
        """
        return self._request("DELETE", path("/v1/prove/customers/{}", reference), options=options)
