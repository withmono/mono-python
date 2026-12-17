"""Prove (customer onboarding and KYC) operations."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Optional

from .._transport import R, RequestOptions
from .._utils import clean, path, require_fields
from ._base import Resource

_CUSTOMERS = "/v1/prove/customers"


class Prove(Resource[R]):
    """Prove endpoints.

    The flow, per https://docs.mono.co/docs/lookup/prove/integration-guide:

    1. :meth:`initiate_prove` starts a session and returns ``data.mono_url``.
    2. The customer completes the verification at that URL. Mono then sends the
       ``mono.prove.data_verification_successful`` webhook. A session nobody
       completes expires after 24 hours.
    3. The other calls identify the customer by the ``reference`` you passed in
       step 1. Until step 2 is done they have nothing to act on, and the API
       answers with a 404 such as "Customer not found".
    """

    def initiate_prove(
        self,
        *,
        customer: Mapping[str, Any],
        reference: str,
        kyc_level: str,
        bank_accounts: bool,
        identities: Optional[Sequence[str]] = None,
        redirect_url: Optional[str] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Start a KYC verification session for a customer.

        ``POST /v1/prove/initiate``

        Docs: https://docs.mono.co/api/prove/initiate

        ``identities`` is required when ``kyc_level`` is ``custom``.

        Args:
            customer: Keys ``name`` and ``phone`` (both required; the phone must be the
                one linked to the customer's BVN). Optional keys: ``email``, ``address``
                and ``identity`` (``{"type": "bvn", "number": "..."}``).
            reference: Your unique reference for the session.
            kyc_level: ``tier_1`` (BVN and NIN with facial recognition), ``tier_2`` (adds
                a government ID document), ``tier_3`` (adds address verification) or
                ``custom`` (runs the checks listed in ``identities``).
            bank_accounts: Required. ``True`` to have the customer's bank account details
                verified and returned after the verification, ``False`` to leave them
                out. The API rejects the request when this is missing.
            identities: Required, and not empty, when ``kyc_level`` is ``custom``. Values:
                ``bvn``, ``nin``, ``address``, ``passport``, ``drivers_license``. Must
                include ``bvn`` or ``nin``.
            redirect_url: Where to send the customer when the verification is complete.

        Raises:
            ValueError: ``kyc_level`` is ``custom`` and ``identities`` is missing or empty.
                Raised before any request is sent. A value passed in ``options["body"]``
                counts as given.
        """
        if kyc_level == "custom":
            # An empty list is as good as none: there would be no checks to run.
            required = {'kyc_level is "custom"': {"identities": identities or None}}
            require_fields("initiate_prove", required, options)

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
        self,
        reference: str,
        *,
        include_identity_images: Optional[bool] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Get one customer's details.

        ``GET /v1/prove/customers/:reference``

        Docs: https://docs.mono.co/api/prove/fetch-customer-details

        Args:
            reference: The customer reference.
            include_identity_images: ``True`` returns the image taken during the
                customer's liveness check. Mono support (support@mono.co) must enable
                this for your account first. Not listed on the page above; see "Liveness
                Check Image" in
                https://docs.mono.co/docs/lookup/prove/integration-guide.
        """
        return self._request(
            "GET",
            path(_CUSTOMERS + "/{}", reference),
            query=clean({"include_identity_images": include_identity_images}),
            options=options,
        )

    def fetch_all_shared_customers_details(
        self,
        *,
        page: Optional[int] = None,
        include_identity_images: Optional[bool] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """List the customers who have shared their details with you.

        ``GET /v1/prove/customers``

        Docs: https://docs.mono.co/api/prove/fetch-all-customer-details

        Args:
            page: Page number, e.g. ``1``.
            include_identity_images: ``True`` returns the image taken during each
                customer's liveness check. Mono support (support@mono.co) must enable
                this for your account first.
        """
        return self._request(
            "GET",
            _CUSTOMERS,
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
        """Blacklist a customer. Undo it with :meth:`whitelist_customer`.

        ``POST /v1/prove/customers/blacklist``

        Docs: https://docs.mono.co/api/prove/blacklist-customer

        Args:
            reference: The customer reference.
            reason: Why the customer is being blacklisted.
            code: One of the documented codes, as a string:

                - ``101``: Legal Violations
                - ``102``: Reports from External Agencies
                - ``103``: Association with Blacklisted Entities
                - ``104``: Use of Verified Account for Fraudulent Activity
                - ``105``: Fraudulent Claims Against Verified Identity
        """
        return self._request(
            "POST",
            _CUSTOMERS + "/blacklist",
            body=clean({"reference": reference, "reason": reason, "code": code}),
            options=options,
        )

    def whitelist_customer(self, *, reference: str, options: Optional[RequestOptions] = None) -> R:
        """Remove a customer from the blacklist.

        ``POST /v1/prove/customers/whitelist``

        Docs: https://docs.mono.co/api/prove/whitelist-customer
        """
        return self._request(
            "POST",
            _CUSTOMERS + "/whitelist",
            body=clean({"reference": reference}),
            options=options,
        )

    def revoke_data_access(self, reference: str, *, options: Optional[RequestOptions] = None) -> R:
        """Revoke your access to a customer's data.

        ``DELETE /v1/prove/customers/:reference``

        Docs: https://docs.mono.co/api/prove/revoke-data-access
        """
        return self._request("DELETE", path(_CUSTOMERS + "/{}", reference), options=options)
