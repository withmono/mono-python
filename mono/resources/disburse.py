"""Disburse operations."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Optional

from .._transport import R, RequestOptions
from .._utils import clean, path
from ._base import Resource

_SOURCE_ACCOUNTS = "/v3/payments/disburse/source-accounts"
_DISBURSEMENTS = "/v3/payments/disburse/disbursements"


class Disburse(Resource[R]):
    """Disburse endpoints (https://docs.mono.co/api/disburse).

    Amounts are sent untouched; the API reference does not state their unit.
    """

    def create_source_account(
        self,
        *,
        app: str,
        account_number: str,
        bank_code: str,
        email: str,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Create Source Account.

        ``POST /v3/payments/disburse/source-accounts``

        Docs: https://docs.mono.co/api/disburse/create-source-account

        Args:
            app: Your app ID from the dashboard.
            bank_code: NIBSS bank code of the account to link.
            email: Email of a member of your app dashboard.
        """
        return self._request(
            "POST",
            _SOURCE_ACCOUNTS,
            body=clean(
                {
                    "app": app,
                    "account_number": account_number,
                    "bank_code": bank_code,
                    "email": email,
                }
            ),
            options=options,
        )

    def update_source_account(
        self, account_id: str, *, action: str, options: Optional[RequestOptions] = None
    ) -> R:
        """Update Source Account.

        ``PUT /v3/payments/disburse/source-accounts/{account_id}/status``

        Docs: https://docs.mono.co/api/disburse/update-source-account

        Args:
            action: ``"enable"`` or ``"disable"``.
        """
        return self._request(
            "PUT",
            path(_SOURCE_ACCOUNTS + "/{}/status", account_id),
            body=clean({"action": action}),
            options=options,
        )

    def fetch_all_source_accounts(self, *, options: Optional[RequestOptions] = None) -> R:
        """Fetch All Source Accounts.

        ``GET /v3/payments/disburse/source-accounts``

        Docs: https://docs.mono.co/api/disburse/fetch-all-source-accounts
        """
        return self._request("GET", _SOURCE_ACCOUNTS, options=options)

    def fetch_source_account(
        self, account_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Fetch Source Account.

        ``GET /v3/payments/disburse/source-accounts/{account_id}``

        Docs: https://docs.mono.co/api/disburse/fetch-source-account
        """
        return self._request("GET", path(_SOURCE_ACCOUNTS + "/{}", account_id), options=options)

    def create_instant_disbursement(
        self,
        *,
        reference: str,
        source: str,
        account: str,
        total_amount: int,
        distribution: Sequence[Mapping[str, Any]],
        description: Optional[str] = None,
        type: str = "instant",
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Create Instant Disbursement.

        ``POST /v3/payments/disburse/disbursements``

        Docs: https://docs.mono.co/api/disburse/create-instant-disbursement

        Args:
            reference: Unique reference, at most 30 characters.
            source: e.g. ``"mandate"``.
            account: ID of the source account.
            total_amount: Sent untouched; the docs do not state the unit.
            distribution: Items with ``reference``, ``amount`` and a nested ``account``
                object (``account_number``, ``bank_code``), all required; optional
                ``recipient_email`` and ``narration``.
            type: ``"instant"`` for this operation.
        """
        return self._request(
            "POST",
            _DISBURSEMENTS,
            body=clean(
                {
                    "reference": reference,
                    "source": source,
                    "account": account,
                    "type": type,
                    "total_amount": total_amount,
                    "description": description,
                    "distribution": distribution,
                }
            ),
            options=options,
        )

    def create_scheduled_disbursement(
        self,
        *,
        reference: str,
        source: str,
        account: str,
        total_amount: int,
        distribution: Optional[Sequence[Mapping[str, Any]]] = None,
        description: Optional[str] = None,
        type: str = "scheduled",
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Create Scheduled Disbursement.

        ``POST /v3/payments/disburse/disbursements``

        Docs: https://docs.mono.co/api/disburse/create-scheduled-disbursement

        Args:
            reference: Unique reference, at most 30 characters.
            source: e.g. ``"mandate"``.
            account: ID of the source account.
            total_amount: Sent untouched; the docs do not state the unit.
            distribution: Optional here (distributions can be added later with
                :meth:`add_distributions_to_batch`). Same item shape as
                :meth:`create_instant_disbursement`, bank details nested under ``account``.
            type: ``"scheduled"`` for this operation.
        """
        return self._request(
            "POST",
            _DISBURSEMENTS,
            body=clean(
                {
                    "reference": reference,
                    "source": source,
                    "account": account,
                    "type": type,
                    "total_amount": total_amount,
                    "description": description,
                    "distribution": distribution,
                }
            ),
            options=options,
        )

    def transition_disbursement(
        self, batch_id: str, *, action: str, options: Optional[RequestOptions] = None
    ) -> R:
        """Transition Disbursement.

        ``POST /v3/payments/disburse/disbursements/{batch_id}/transition``

        Docs: https://docs.mono.co/api/disburse/transition-disbursement

        Args:
            action: ``"trigger"`` or ``"cancel"`` (changes the state of a scheduled
                disbursement).
        """
        return self._request(
            "POST",
            path(_DISBURSEMENTS + "/{}/transition", batch_id),
            body=clean({"action": action}),
            options=options,
        )

    def add_distributions_to_batch(
        self,
        batch_id: str,
        *,
        distribution: Sequence[Mapping[str, Any]],
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Add Distributions to Batch.

        ``POST /v3/payments/disburse/disbursements/{batch_id}/distributions``

        Docs: https://docs.mono.co/api/disburse/add-distributions-to-batch

        Args:
            distribution: Flat items (no nested ``account``): ``account_number``,
                ``bank_code`` and ``amount`` are required; ``recipient_email``,
                ``narration`` and ``reference`` are optional.
        """
        return self._request(
            "POST",
            path(_DISBURSEMENTS + "/{}/distributions", batch_id),
            body=clean({"distribution": distribution}),
            options=options,
        )

    def update_distribution_in_batch(
        self,
        batch_id: str,
        distribution_id: str,
        *,
        distribution: Sequence[Mapping[str, Any]],
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Update Distribution In Batch.

        ``PATCH /v3/payments/disburse/disbursements/{batch_id}/distributions/{distribution_id}``

        Docs: https://docs.mono.co/api/disburse/update-distribution-in-batch

        Args:
            distribution: Array holding the object with the updated details (the documented
                example has one element). Flat item keys, all optional: ``recipient_email``,
                ``bank_code``, ``account_number``, ``amount``, ``narration``, ``reference``.
        """
        return self._request(
            "PATCH",
            path(_DISBURSEMENTS + "/{}/distributions/{}", batch_id, distribution_id),
            body=clean({"distribution": distribution}),
            options=options,
        )

    def delete_distribution_in_batch(
        self,
        batch_id: str,
        distribution_id: str,
        *,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Delete Distribution in Batch.

        ``DELETE /v3/payments/disburse/disbursements/{batch_id}/distributions/{distribution_id}``

        Docs: https://docs.mono.co/api/disburse/delete-distribution-in-batch
        """
        return self._request(
            "DELETE",
            path(_DISBURSEMENTS + "/{}/distributions/{}", batch_id, distribution_id),
            options=options,
        )

    def fetch_all_disbursements(self, *, options: Optional[RequestOptions] = None) -> R:
        """Fetch All Disbursements.

        ``GET /v3/payments/disburse/disbursements``

        Docs: https://docs.mono.co/api/disburse/fetch-all-disbursements
        """
        return self._request("GET", _DISBURSEMENTS, options=options)

    def fetch_a_disbursement(self, batch_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Fetch a Disbursement.

        ``GET /v3/payments/disburse/disbursements/{batch_id}``

        Docs: https://docs.mono.co/api/disburse/fetch-a-disbursement
        """
        return self._request("GET", path(_DISBURSEMENTS + "/{}", batch_id), options=options)

    def fetch_all_distributions_in_batch(
        self, batch_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Fetch All Distributions in Batch.

        ``GET /v3/payments/disburse/disbursements/{batch_id}/distributions``

        Docs: https://docs.mono.co/api/disburse/fetch-all-distributions-in-batch
        """
        return self._request(
            "GET", path(_DISBURSEMENTS + "/{}/distributions", batch_id), options=options
        )

    def fetch_a_single_distribution(
        self,
        batch_id: str,
        distribution_id: str,
        *,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Fetch a Single Distribution.

        ``GET /v3/payments/disburse/disbursements/{batch_id}/distributions/{distribution_id}``

        Docs: https://docs.mono.co/api/disburse/fetch-a-single-distribution
        """
        return self._request(
            "GET",
            path(_DISBURSEMENTS + "/{}/distributions/{}", batch_id, distribution_id),
            options=options,
        )
