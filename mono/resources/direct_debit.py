"""Direct debit operations: mandates and mandate debits."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional, Union

from .._transport import R, RequestOptions
from .._utils import clean, is_given, path, require_fields
from ._base import Resource

_MANDATES = "/v3/payments/mandates"
# The custom ``frequency`` values, which need an ``interval``.
_CUSTOM_FREQUENCIES = ("days", "weeks", "months")


class DirectDebit(Resource[R]):
    """Direct debit endpoints.

    A mandate is the customer's permission to debit their account. Set one up with
    :meth:`initiate_mandate_authorisation` (the customer approves on a Mono page) or
    :meth:`create_a_mandate` (you supply the account), then collect with
    :meth:`debit_account`.

    Amounts are integers in kobo (NGN 1 = 100 kobo). ``mandate_id`` is the id of a
    mandate, as returned when it was created.
    """

    # --- mandates ---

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
        """Get a link where the customer authorises a mandate themselves.

        ``POST /v2/payments/initiate``

        Docs: https://docs.mono.co/api/direct-debit/mandate/initiate-mandate-authorisation

        ``Payments.initiate_onetime_payment`` uses the same route. The ``type`` field
        tells the two operations apart. This request is never retried automatically.

        A fixed mandate (``debit_type="fixed"``) also needs ``frequency``,
        ``retrial_frequency``, ``initial_debit_date``, ``initial_debit_amount``,
        ``grace_period`` and ``minimum_due``, plus ``interval`` when ``frequency`` is
        ``days``, ``weeks`` or ``months``.

        Args:
            amount: Kobo, minimum 20000. For a variable mandate this is the total to
                collect over the life of the mandate. For a fixed mandate it is the
                exact amount of each debit.
            reference: Your unique reference, 10 to 24 characters.
            customer: The customer id in an object: ``{"id": "..."}``.
            mandate_type: ``emandate`` or ``sweep``.
            debit_type: ``variable`` or ``fixed``.
            start_date: ``YYYY-MM-DD`` (e.g. ``2023-12-15``). Must be today or later
                when ``mandate_type`` is ``emandate``.
            end_date: ``YYYY-MM-DD`` (e.g. ``2024-05-25``).
            type: Leave as ``recurring-debit``, the only documented value.
            method: Leave as ``mandate``, the only documented value.
            bank_code: A bank code from :meth:`get_banks`.
            fee_bearer: Who pays the fee: ``customer`` or ``business`` (API default
                ``business``).
            max_linked_accounts: Sweep mandates only. Minimum 3.
            allow_partial_sweep: Variable sweep mandates only.
            verification_method: How the customer authorises the mandate. Pass
                ``selfie_verification`` to authorise by selfie instead of the NGN 50
                transfer.
            frequency: Required for fixed mandates. ``daily``, ``weekly``, ``monthly`` or
                ``yearly``. For a custom schedule use ``days``, ``weeks`` or ``months``
                and set ``interval``.
            interval: Fixed mandates only. Whole number, required when ``frequency`` is
                ``days``, ``weeks`` or ``months``.
            retrial_frequency: Required for fixed mandates. Attempts per debit date, 1 to 6.
            initial_debit_date: Required for fixed mandates. ``YYYY-MM-DD``, after
                ``start_date``.
            initial_debit_amount: Required for fixed mandates. Kobo. The docs do not mark it
                required, but the API rejects a fixed mandate without it.
            grace_period: Required for fixed mandates. 1 to 10 days.
            minimum_due: Required for fixed mandates. Amount to attempt when a debit
                fails for insufficient funds.
            meta: Free-form object.

        Raises:
            ValueError: A field required by the rules above is missing. Raised before any
                request is sent. A field passed in ``options["body"]`` counts as given.
        """
        required: dict[str, dict[str, Any]] = {}
        if debit_type == "fixed":
            required['debit_type is "fixed"'] = {
                "frequency": frequency,
                "retrial_frequency": retrial_frequency,
                "initial_debit_date": initial_debit_date,
                "initial_debit_amount": initial_debit_amount,
                "grace_period": grace_period,
                "minimum_due": minimum_due,
            }
            if frequency in _CUSTOM_FREQUENCIES:
                required[f'frequency is "{frequency}"'] = {"interval": interval}
        require_fields("initiate_mandate_authorisation", required, options)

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
                    "verification_method": verification_method,
                    "start_date": start_date,
                    "end_date": end_date,
                    # The debit schedule, for fixed mandates only (down to minimum_due).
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
        """Create a mandate on an account you already have the details of.

        ``POST /v3/payments/mandates``

        Docs: https://docs.mono.co/api/direct-debit/mandate/create-a-mandate

        This request is never retried automatically.

        Some fields depend on ``debit_type``:

        - ``variable`` needs ``account_number`` and ``bank_code``.
        - ``fixed`` needs ``frequency``, ``retrial_frequency``, ``grace_period`` and
          ``minimum_due``, plus ``interval`` when ``frequency`` is ``days``, ``weeks`` or
          ``months``. It also needs the account: either ``account``, or both
          ``account_number`` and ``bank_code``.

        Args:
            customer: The customer id as a plain string. (Unlike
                :meth:`initiate_mandate_authorisation`, which takes an object.)
            mandate_type: ``emandate`` or ``sweep``.
            debit_type: ``variable`` or ``fixed``.
            amount: Kobo.
            reference: Your unique reference, at most 24 characters.
            start_date: Sent as given. The docs use ``DD-MM-YYYY`` (``20-12-2025``) in the
                variable example and ``YYYY-MM-DD`` (``2023-12-15``) in the fixed example.
            end_date: Same formats as ``start_date``.
            account_number: Account to debit. Pass it with ``bank_code``. A fixed mandate
                can use ``account`` instead of both.
            bank_code: Bank of ``account_number``.
            account: Fixed mandates only. Id of a Mono Connect account, used instead of
                ``account_number`` and ``bank_code``.
            fee_bearer: Who pays the fee: ``customer`` or ``business`` (API default
                ``business``).
            verification_method: Variable mandates only. ``transfer_verification`` (API
                default) or ``selfie_verification``.
            frequency: Required for fixed mandates. ``daily``, ``weekly``, ``monthly`` or
                ``yearly``. For a custom schedule use ``days``, ``weeks`` or ``months``
                and set ``interval``.
            interval: Fixed mandates only. Whole number, required when ``frequency`` is
                ``days``, ``weeks`` or ``months``.
            retrial_frequency: Required for fixed mandates. Attempts per debit date, 1 to 6.
            initial_debit_date: Fixed mandates only, optional. After ``start_date`` (e.g.
                ``2024-01-25``).
            initial_debit_amount: Fixed mandates only. Kobo.
            grace_period: Required for fixed mandates. 1 to 10 days.
            minimum_due: Required for fixed mandates. Amount to attempt when a debit
                fails for insufficient funds.
            meta: Free-form object.

        Raises:
            ValueError: A field required by the rules above is missing. Raised before any
                request is sent. A field passed in ``options["body"]`` counts as given.
        """
        required: dict[str, dict[str, Any]] = {}
        bank_details = {"account_number": account_number, "bank_code": bank_code}
        if debit_type == "fixed":
            required['debit_type is "fixed"'] = {
                "frequency": frequency,
                "retrial_frequency": retrial_frequency,
                "grace_period": grace_period,
                "minimum_due": minimum_due,
            }
            if frequency in _CUSTOM_FREQUENCIES:
                required[f'frequency is "{frequency}"'] = {"interval": interval}
            if not is_given("account", account, options):
                required["account is not given"] = bank_details
        elif debit_type == "variable":
            required['debit_type is "variable"'] = bank_details
        require_fields("create_a_mandate", required, options)

        return self._request(
            "POST",
            _MANDATES,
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
                    # The debit schedule, for fixed mandates only (down to minimum_due).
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

    def retrieve_a_mandate(self, mandate_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Get one mandate by its id.

        ``GET /v3/payments/mandates/{id}``

        Docs: https://docs.mono.co/api/direct-debit/mandate/retrieve-a-mandate

        Args:
            mandate_id: The mandate id. The docs say a mandate reference also works here.
        """
        return self._request("GET", path(_MANDATES + "/{}", mandate_id), options=options)

    def retrieve_a_mandate_via_reference(
        self, reference: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Get one mandate by the reference you gave it.

        ``GET /v3/payments/mandates/{id}``

        Docs: https://docs.mono.co/api/direct-debit/mandate/retrieve-a-mandate-via-reference

        The docs give no separate path for this, so the request is the same as
        :meth:`retrieve_a_mandate` with the reference in place of the id.
        """
        return self._request("GET", path(_MANDATES + "/{}", reference), options=options)

    def retrieve_biometric_verification_data(
        self, mandate_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Get the selfie check details and facial image stored for a mandate.

        ``GET /v3/mandates/{id}/verification_data``

        Docs: https://docs.mono.co/api/direct-debit/mandate/retrieve-biometric-verification-data

        Only works for mandates created with ``verification_method="selfie_verification"``.
        Mono support (support@mono.co) must enable this for your account first.

        ``data`` holds the check's result and ``image``, the customer's face as base64.
        Treat it as sensitive: keep it out of logs.
        """
        # Unlike the other mandate routes, this path has no "/payments".
        return self._request(
            "GET", path("/v3/mandates/{}/verification_data", mandate_id), options=options
        )

    def get_all_mandates(
        self,
        *,
        limit: int,
        page: int,
        from_: Optional[str] = None,
        to: Optional[str] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """List your mandates, one page at a time.

        ``GET /v3/payments/mandates``

        Docs: https://docs.mono.co/api/direct-debit/mandate/get-all-mandates

        Args:
            limit: Number of records per page.
            page: Page number.
            from_: Only mandates from this date (inclusive), ``YYYY-MM-DD``. Optional. Sent as
                ``from``, which is a reserved word in Python.
            to: Only mandates up to this date (inclusive), ``YYYY-MM-DD``. Optional.
        """
        return self._request(
            "GET",
            _MANDATES,
            query=clean({"limit": limit, "page": page, "from": from_, "to": to}),
            options=options,
        )

    def get_banks(self, *, options: Optional[RequestOptions] = None) -> R:
        """List the banks that support direct debit, with their bank codes.

        ``GET /v3/banks/list``

        Docs: https://docs.mono.co/api/direct-debit/mandate/get-banks
        """
        return self._request("GET", "/v3/banks/list", options=options)

    def cancel_a_mandate(self, mandate_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Cancel a mandate.

        ``PATCH /v3/payments/mandates/{id}/cancel``

        Docs: https://docs.mono.co/api/direct-debit/mandate/cancel-mandate
        """
        return self._request("PATCH", path(_MANDATES + "/{}/cancel", mandate_id), options=options)

    def pause_a_mandate(self, mandate_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Pause a mandate. Resume it with :meth:`reinstate_a_mandate`.

        ``PATCH /v3/payments/mandates/{id}/pause``

        Docs: https://docs.mono.co/api/direct-debit/mandate/pause-mandate
        """
        return self._request("PATCH", path(_MANDATES + "/{}/pause", mandate_id), options=options)

    def reinstate_a_mandate(
        self, mandate_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Reinstate a paused mandate.

        ``PATCH /v3/payments/mandates/{id}/reinstate``

        Docs: https://docs.mono.co/api/direct-debit/mandate/reinstate-mandate
        """
        return self._request(
            "PATCH", path(_MANDATES + "/{}/reinstate", mandate_id), options=options
        )

    def toggle_partial_sweep(
        self,
        mandate_id: str,
        *,
        allow_partial_sweep: bool,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Turn partial sweep on or off for a variable sweep mandate.

        ``PATCH /v3/payments/mandates/{id}/partial-sweep/toggle``

        Docs: https://docs.mono.co/api/direct-debit/mandate/toggle-partial-sweep

        Args:
            allow_partial_sweep: ``True`` turns partial sweep on, ``False`` turns it off.
        """
        return self._request(
            "PATCH",
            path(_MANDATES + "/{}/partial-sweep/toggle", mandate_id),
            body=clean({"allow_partial_sweep": allow_partial_sweep}),
            options=options,
        )

    # --- debits on a mandate ---

    def balance_inquiry(
        self,
        mandate_id: str,
        *,
        amount: Optional[int] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Check the balance of the account behind a mandate.

        ``GET /v3/payments/mandates/{id}/balance-inquiry``

        Docs: https://docs.mono.co/api/direct-debit/account/balance-inquiry

        Args:
            amount: In kobo. Pass an amount to ask whether the account can cover it. The response
                then has ``has_sufficient_balance``. Leave it out to get the current
                ``account_balance``. The two modes are billed differently (see the docs).
        """
        return self._request(
            "GET",
            path(_MANDATES + "/{}/balance-inquiry", mandate_id),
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
        """Debit the customer's account under a mandate. This moves money.

        ``POST /v3/payments/mandates/{id}/debit``

        Docs: https://docs.mono.co/api/direct-debit/account/debit-account

        This request is never retried automatically.

        A ``200`` response does not always mean the debit is complete. On partial-sweep
        mandates ``data.status`` can be ``"processing"``, and the final result then
        arrives by webhook.

        Args:
            amount: Kobo.
            reference: Your unique reference for this debit, at most 24 characters. Use it
                later with :meth:`retrieve_a_debit`.
            narration: At most 100 characters.
            beneficiary: Keys ``nuban`` (destination account number) and ``nip_code``.
            fee_bearer: Who pays the fee: ``customer`` or ``business`` (API default
                ``business``).
            split: Shares the debit between sub-accounts. Keys ``type`` (``percentage`` or
                ``fixed``), ``fee_bearer`` (``sub_accounts`` or ``business``) and
                ``distribution`` (list of
                ``{"account": sub-account id, "value": ..., "max": ...}``).
            meta: Free-form object.
        """
        return self._request(
            "POST",
            path(_MANDATES + "/{}/debit", mandate_id),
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
        """Get one debit on a mandate.

        ``GET /v3/payments/mandates/{id}/debits/{reference}``

        Docs: https://docs.mono.co/api/direct-debit/account/retrieve-a-debit

        Args:
            reference: The ``reference`` you passed to :meth:`debit_account`.
        """
        return self._request(
            "GET",
            path(_MANDATES + "/{}/debits/{}", mandate_id, reference),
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
        """List debits across all your mandates.

        ``GET /v3/payments/mandates/debits``

        Docs: https://docs.mono.co/api/direct-debit/account/fetch-all-debits

        Args:
            status: e.g. ``successful``, ``failed`` or ``processing``.
            start_date: ``YYYY-MM-DD`` (e.g. ``2026-06-01``).
            end_date: ``YYYY-MM-DD`` (e.g. ``2026-08-09``).
        """
        return self._request(
            "GET",
            _MANDATES + "/debits",
            query=clean({"status": status, "start_date": start_date, "end_date": end_date}),
            options=options,
        )

    def fetch_all_debits_for_a_mandate(
        self, mandate_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """List the debits made on one mandate.

        ``GET /v3/payments/mandates/{id}/debits``

        Docs: https://docs.mono.co/api/direct-debit/account/retrieve-all-debits
        """
        return self._request("GET", path(_MANDATES + "/{}/debits", mandate_id), options=options)
