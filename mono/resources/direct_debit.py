"""Direct debit operations: mandates and mandate debits."""

from __future__ import annotations

import warnings
from collections.abc import Mapping
from typing import Any, Optional, Union

from .._transport import R, RequestOptions
from .._utils import clean, path
from ._base import Resource


class DirectDebit(Resource[R]):
    """Direct debit endpoints (https://docs.mono.co/api/direct-debit)."""

    def initiate_mandate_authorisation(
        self,
        *,
        amount: int,
        description: str,
        reference: str,
        customer: Mapping[str, Any],
        mandate_type: str,
        debit_type: str,
        start_date: str,
        end_date: str,
        type: str = "recurring-debit",
        method: str = "mandate",
        account_number: Optional[str] = None,
        bank_code: Optional[str] = None,
        redirect_url: Optional[str] = None,
        fee_bearer: Optional[str] = None,
        max_linked_accounts: Optional[int] = None,
        allow_partial_sweep: Optional[bool] = None,
        frequency: Optional[str] = None,
        interval: Optional[Union[int, str]] = None,
        retrial_frequency: Optional[Union[int, str]] = None,
        initial_debit_date: Optional[str] = None,
        initial_debit_amount: Optional[int] = None,
        grace_period: Optional[int] = None,
        minimum_due: Optional[int] = None,
        meta: Optional[Mapping[str, Any]] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Initiate Mandate Authorisation.

        ``POST /v2/payments/initiate``

        Docs: https://docs.mono.co/api/direct-debit/mandate/initiate-mandate-authorisation

        This route is shared with ``Payments.initiate_onetime_payment``; the ``type`` field
        tells the two operations apart. This request is never retried automatically.

        Args:
            amount: Kobo (documented minimum 20000). Variable mandates: total to collect over
                the mandate. Fixed mandates: exact amount per debit.
            reference: Unique reference, 10 to 24 characters.
            customer: Object with the customer id: ``{"id": "..."}``.
            mandate_type: ``emandate`` or ``sweep``.
            debit_type: ``variable`` or ``fixed``.
            start_date: Format ``YYYY-MM-DD`` (e.g. ``2023-12-15``).
            end_date: Format ``YYYY-MM-DD`` (e.g. ``2024-05-25``).
            type: Documented value ``recurring-debit``.
            method: Documented value ``mandate``.
            bank_code: Bank code from ``get_banks``.
            fee_bearer: ``customer`` or ``business`` (API default ``business``).
            max_linked_accounts: Sweep mandates only; minimum 3.
            allow_partial_sweep: Only for variable sweep mandates.
            frequency: Fixed mandates. ``daily``, ``weekly``, ``monthly``, ``yearly``, or custom
                ``days``, ``weeks``, ``months`` (then ``interval`` is needed).
            interval: Fixed mandates. Whole number, for custom frequencies.
            retrial_frequency: Fixed mandates. 1 to 6 attempts per debit date.
            initial_debit_date: Fixed mandates. ``YYYY-MM-DD``, must be after ``start_date``.
            initial_debit_amount: Fixed mandates. Kobo.
            grace_period: Fixed mandates. 1 to 10 days.
            minimum_due: Fixed mandates. Amount attempted after an insufficient-funds failure.
            meta: Free-form object.
        """
        return self._request(
            "POST",
            "/v2/payments/initiate",
            body=clean(
                {
                    "amount": amount,
                    "type": type,
                    "method": method,
                    "mandate_type": mandate_type,
                    "debit_type": debit_type,
                    "description": description,
                    "reference": reference,
                    "customer": customer,
                    "account_number": account_number,
                    "bank_code": bank_code,
                    "redirect_url": redirect_url,
                    "fee_bearer": fee_bearer,
                    "max_linked_accounts": max_linked_accounts,
                    "allow_partial_sweep": allow_partial_sweep,
                    "start_date": start_date,
                    "end_date": end_date,
                    "frequency": frequency,
                    "interval": interval,
                    "retrial_frequency": retrial_frequency,
                    "initial_debit_date": initial_debit_date,
                    "initial_debit_amount": initial_debit_amount,
                    "grace_period": grace_period,
                    "minimum_due": minimum_due,
                    "meta": meta,
                }
            ),
            options=options,
        )

    def create_a_mandate(
        self,
        *,
        customer: str,
        mandate_type: str,
        debit_type: str,
        amount: int,
        reference: str,
        description: str,
        start_date: str,
        end_date: str,
        account_number: Optional[str] = None,
        bank_code: Optional[str] = None,
        account: Optional[str] = None,
        fee_bearer: Optional[str] = None,
        verification_method: Optional[str] = None,
        frequency: Optional[str] = None,
        interval: Optional[Union[int, str]] = None,
        retrial_frequency: Optional[Union[int, str]] = None,
        initial_debit_date: Optional[str] = None,
        initial_debit_amount: Optional[int] = None,
        grace_period: Optional[int] = None,
        minimum_due: Optional[int] = None,
        meta: Optional[Mapping[str, Any]] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Create a Mandate.

        ``POST /v3/payments/mandates``

        Docs: https://docs.mono.co/api/direct-debit/mandate/create-a-mandate

        This request is never retried automatically.

        Args:
            customer: Customer id (a plain string here, not an object).
            mandate_type: ``emandate`` or ``sweep``.
            debit_type: ``variable`` or ``fixed``.
            amount: Kobo.
            reference: Unique reference, maximum 24 characters.
            start_date: The docs show ``DD-MM-YYYY`` (``20-12-2025``) on the variable example
                and ``YYYY-MM-DD`` (``2023-12-15``) on the fixed example; sent unchanged.
            end_date: Same formats as ``start_date``.
            account_number: Documented as required, except when ``account`` is passed.
            bank_code: Documented as required, except when ``account`` is passed.
            account: Fixed mandates. Mono Connect account id, replacing ``account_number``
                and ``bank_code``.
            fee_bearer: ``customer`` or ``business`` (API default ``business``).
            verification_method: Variable mandates. ``transfer_verification`` (API default)
                or ``selfie_verification``.
            frequency: Fixed mandates. ``daily``, ``weekly``, ``monthly``, ``yearly``, or custom
                ``days``, ``weeks``, ``months`` (then ``interval`` is needed).
            interval: Fixed mandates. Whole number, for custom frequencies.
            retrial_frequency: Fixed mandates. 1 to 6.
            initial_debit_date: Fixed mandates. Must be after ``start_date`` (e.g. ``2024-01-25``).
            initial_debit_amount: Fixed mandates. Kobo.
            grace_period: Fixed mandates. 1 to 10 days.
            minimum_due: Fixed mandates. Amount attempted after an insufficient-funds failure.
            meta: Free-form object.
        """
        return self._request(
            "POST",
            "/v3/payments/mandates",
            body=clean(
                {
                    "customer": customer,
                    "mandate_type": mandate_type,
                    "debit_type": debit_type,
                    "amount": amount,
                    "reference": reference,
                    "account_number": account_number,
                    "bank_code": bank_code,
                    "account": account,
                    "fee_bearer": fee_bearer,
                    "description": description,
                    "start_date": start_date,
                    "end_date": end_date,
                    "verification_method": verification_method,
                    "frequency": frequency,
                    "interval": interval,
                    "retrial_frequency": retrial_frequency,
                    "initial_debit_date": initial_debit_date,
                    "initial_debit_amount": initial_debit_amount,
                    "grace_period": grace_period,
                    "minimum_due": minimum_due,
                    "meta": meta,
                }
            ),
            options=options,
        )

    def signed_mandate_api_reference_deprecated(
        self,
        *,
        body: Mapping[str, Any],
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Signed Mandate API Reference (Deprecated).

        ``POST /v3/payments/mandates``

        Docs: none. This operation is deprecated and has no API reference page, so its
        request fields are undocumented. Use ``create_a_mandate`` instead.

        Emits a ``DeprecationWarning``. This request is never retried automatically.

        Args:
            body: JSON body, sent exactly as given.
        """
        warnings.warn(
            "signed_mandate_api_reference_deprecated is deprecated and undocumented; "
            "use create_a_mandate instead",
            DeprecationWarning,
            stacklevel=2,
        )
        return self._request("POST", "/v3/payments/mandates", body=body, options=options)

    def retrieve_a_mandate(self, mandate_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Retrieve a Mandate.

        ``GET /v3/payments/mandates/{id}``

        Docs: https://docs.mono.co/api/direct-debit/mandate/retrieve-a-mandate

        Args:
            mandate_id: Mandate id (the docs say a reference is also accepted here).
        """
        return self._request("GET", path("/v3/payments/mandates/{}", mandate_id), options=options)

    def retrieve_a_mandate_via_reference(
        self, reference: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Retrieve a Mandate via Reference.

        ``GET /v3/payments/mandates/{id}``

        Docs: https://docs.mono.co/api/direct-debit/mandate/retrieve-a-mandate-via-reference

        Args:
            reference: The mandate reference, sent in the ``{id}`` path segment (the docs
                give no separate path for lookups by reference).
        """
        return self._request("GET", path("/v3/payments/mandates/{}", reference), options=options)

    def get_all_mandates(
        self,
        *,
        limit: int,
        page: int,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Get all Mandates.

        ``GET /v3/payments/mandates``

        Docs: https://docs.mono.co/api/direct-debit/mandate/get-all-mandates

        Args:
            limit: Number of records per page.
            page: Page number.
        """
        return self._request(
            "GET",
            "/v3/payments/mandates",
            query=clean({"limit": limit, "page": page}),
            options=options,
        )

    def get_banks(self, *, options: Optional[RequestOptions] = None) -> R:
        """Get Banks.

        ``GET /v3/banks/list``

        Docs: https://docs.mono.co/api/direct-debit/mandate/get-banks
        """
        return self._request("GET", "/v3/banks/list", options=options)

    def cancel_a_mandate(self, mandate_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Cancel a Mandate.

        ``PATCH /v3/payments/mandates/{id}/cancel``

        Docs: https://docs.mono.co/api/direct-debit/mandate/cancel-mandate
        """
        return self._request(
            "PATCH", path("/v3/payments/mandates/{}/cancel", mandate_id), options=options
        )

    def pause_a_mandate(self, mandate_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Pause a Mandate.

        ``PATCH /v3/payments/mandates/{id}/pause``

        Docs: https://docs.mono.co/api/direct-debit/mandate/pause-mandate
        """
        return self._request(
            "PATCH", path("/v3/payments/mandates/{}/pause", mandate_id), options=options
        )

    def reinstate_a_mandate(
        self, mandate_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Reinstate a Mandate.

        ``PATCH /v3/payments/mandates/{id}/reinstate``

        Docs: https://docs.mono.co/api/direct-debit/mandate/reinstate-mandate
        """
        return self._request(
            "PATCH", path("/v3/payments/mandates/{}/reinstate", mandate_id), options=options
        )

    def toggle_partial_sweep(
        self,
        mandate_id: str,
        *,
        allow_partial_sweep: bool,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Toggle Partial Sweep.

        ``PATCH /v3/payments/mandates/{id}/partial-sweep/toggle``

        Docs: https://docs.mono.co/api/direct-debit/mandate/toggle-partial-sweep

        Args:
            allow_partial_sweep: ``True`` enables partial sweep, ``False`` disables it. Only
                available for variable sweep mandates.
        """
        return self._request(
            "PATCH",
            path("/v3/payments/mandates/{}/partial-sweep/toggle", mandate_id),
            body=clean({"allow_partial_sweep": allow_partial_sweep}),
            options=options,
        )

    def balance_inquiry(
        self,
        mandate_id: str,
        *,
        amount: Optional[int] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Balance Inquiry.

        ``GET /v3/payments/mandates/{id}/balance-inquiry``

        Docs: https://docs.mono.co/api/direct-debit/account/balance-inquiry

        Args:
            amount: Amount to check for sufficient funds (the response then has
                ``has_sufficient_balance``). Omit to get the current ``account_balance``.
                The two modes are billed differently; see the docs.
        """
        return self._request(
            "GET",
            path("/v3/payments/mandates/{}/balance-inquiry", mandate_id),
            query=clean({"amount": amount}),
            options=options,
        )

    def debit_account(
        self,
        mandate_id: str,
        *,
        amount: int,
        reference: str,
        narration: str,
        beneficiary: Optional[Mapping[str, Any]] = None,
        fee_bearer: Optional[str] = None,
        split: Optional[Mapping[str, Any]] = None,
        meta: Optional[Mapping[str, Any]] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Debit Account.

        ``POST /v3/payments/mandates/{id}/debit``

        Docs: https://docs.mono.co/api/direct-debit/account/debit-account

        This request is never retried automatically. A ``200`` response can still be a
        pending debit (``data.status == "processing"`` on partial-sweep mandates); the final
        result then arrives by webhook.

        Args:
            amount: Kobo.
            reference: Unique per transaction, maximum 24 characters.
            narration: Maximum 100 characters.
            beneficiary: Keys ``nuban`` (destination account number) and ``nip_code``.
            fee_bearer: ``customer`` or ``business`` (API default ``business``).
            split: Keys ``type`` (``percentage`` or ``fixed``), ``fee_bearer``
                (``sub_accounts`` or ``business``) and ``distribution`` (list of
                ``{"account": sub-account id, "value": ..., "max": ...}``).
            meta: Free-form object.
        """
        return self._request(
            "POST",
            path("/v3/payments/mandates/{}/debit", mandate_id),
            body=clean(
                {
                    "amount": amount,
                    "reference": reference,
                    "narration": narration,
                    "beneficiary": beneficiary,
                    "fee_bearer": fee_bearer,
                    "split": split,
                    "meta": meta,
                }
            ),
            options=options,
        )

    def retrieve_a_debit(
        self,
        mandate_id: str,
        reference: str,
        *,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Retrieve a Debit.

        ``GET /v3/payments/mandates/{id}/debits/{reference}``

        Docs: https://docs.mono.co/api/direct-debit/account/retrieve-a-debit

        Args:
            reference: Reference of the debit.
        """
        return self._request(
            "GET",
            path("/v3/payments/mandates/{}/debits/{}", mandate_id, reference),
            options=options,
        )

    def retrieve_all_debits(
        self,
        *,
        status: Optional[str] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Retrieve All Debits.

        ``GET /v3/payments/mandates/debits``

        Docs: https://docs.mono.co/api/direct-debit/account/fetch-all-debits

        Args:
            status: e.g. ``successful``, ``failed`` or ``processing``.
            start_date: Format ``YYYY-MM-DD`` (e.g. ``2026-06-01``).
            end_date: Format ``YYYY-MM-DD`` (e.g. ``2026-08-09``).
        """
        return self._request(
            "GET",
            "/v3/payments/mandates/debits",
            query=clean({"status": status, "start_date": start_date, "end_date": end_date}),
            options=options,
        )

    def fetch_all_debits_for_a_mandate(
        self, mandate_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Fetch All Debits for a Mandate.

        ``GET /v3/payments/mandates/{id}/debits``

        Docs: https://docs.mono.co/api/direct-debit/account/retrieve-all-debits
        """
        return self._request(
            "GET", path("/v3/payments/mandates/{}/debits", mandate_id), options=options
        )
