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
    """Disburse endpoints.

    A disbursement is a batch of payouts from one source account. Each payout in the
    batch is a distribution. ``account_id`` is the id of a source account, ``batch_id``
    the id of a disbursement and ``distribution_id`` the id of one distribution in it.

    Amounts are sent as given. The API reference does not state their unit.
    """

    # --- source accounts ---

    def create_source_account(
        self,
        *,
        app: str,
        account_number: str,
        bank_code: str,
        email: str,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Register the bank account that disbursements are paid from.

        ``POST /v3/payments/disburse/source-accounts``

        Docs: https://docs.mono.co/api/disburse/create-source-account

        Args:
            app: Your app id, from the Mono dashboard.
            bank_code: NIBSS bank code of the account.
            email: Email of a member of your app on the dashboard.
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
        """Enable or disable a source account.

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
        """List your source accounts.

        ``GET /v3/payments/disburse/source-accounts``

        Docs: https://docs.mono.co/api/disburse/fetch-all-source-accounts
        """
        return self._request("GET", _SOURCE_ACCOUNTS, options=options)

    def fetch_source_account(
        self, account_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Get one source account.

        ``GET /v3/payments/disburse/source-accounts/{account_id}``

        Docs: https://docs.mono.co/api/disburse/fetch-source-account
        """
        return self._request("GET", path(_SOURCE_ACCOUNTS + "/{}", account_id), options=options)

    # --- disbursements (batches) ---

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
        """Create a disbursement that is paid out straight away. This moves money.

        ``POST /v3/payments/disburse/disbursements``

        Docs: https://docs.mono.co/api/disburse/create-instant-disbursement

        This request is never retried automatically.

        Args:
            reference: Your unique reference, at most 30 characters.
            source: ``"mandate"`` or ``"wallet"``.
            account: Id of the source account to pay from.
            total_amount: Sent as given. The docs do not state the unit.
            distribution: One item per recipient. Required keys: ``reference``,
                ``amount`` and ``account`` (an object with ``account_number`` and
                ``bank_code``). Optional keys: ``recipient_email`` and ``narration``.
            type: Leave as ``"instant"``.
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
        """Create a disbursement to pay out later.

        ``POST /v3/payments/disburse/disbursements``

        Docs: https://docs.mono.co/api/disburse/create-scheduled-disbursement

        The docs give no field for a run date. Start the payout yourself with
        ``transition_disbursement(batch_id, action="trigger")``.
        This request is never retried automatically.

        Args:
            reference: Your unique reference, at most 30 characters.
            source: ``"mandate"`` or ``"wallet"``.
            account: Id of the source account to pay from.
            total_amount: Sent as given. The docs do not state the unit.
            distribution: Same item shape as :meth:`create_instant_disbursement` (bank
                details nested under ``account``). Can be left out and filled in later
                with :meth:`add_distributions_to_batch`.
            type: Leave as ``"scheduled"``.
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
        """Trigger or cancel a scheduled disbursement.

        ``POST /v3/payments/disburse/disbursements/{batch_id}/transition``

        Docs: https://docs.mono.co/api/disburse/transition-disbursement

        This request is never retried automatically.

        Args:
            action: ``"trigger"`` starts the payout, which moves money. ``"cancel"``
                cancels the disbursement.
        """
        return self._request(
            "POST",
            path(_DISBURSEMENTS + "/{}/transition", batch_id),
            body=clean({"action": action}),
            options=options,
        )

    def fetch_all_disbursements(self, *, options: Optional[RequestOptions] = None) -> R:
        """List your disbursements.

        ``GET /v3/payments/disburse/disbursements``

        Docs: https://docs.mono.co/api/disburse/fetch-all-disbursements
        """
        return self._request("GET", _DISBURSEMENTS, options=options)

    def fetch_a_disbursement(self, batch_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Get one disbursement.

        ``GET /v3/payments/disburse/disbursements/{batch_id}``

        Docs: https://docs.mono.co/api/disburse/fetch-a-disbursement
        """
        return self._request("GET", path(_DISBURSEMENTS + "/{}", batch_id), options=options)

    # --- distributions inside a batch ---

    def add_distributions_to_batch(
        self,
        batch_id: str,
        *,
        distribution: Sequence[Mapping[str, Any]],
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Add recipients to an existing disbursement.

        ``POST /v3/payments/disburse/disbursements/{batch_id}/distributions``

        Docs: https://docs.mono.co/api/disburse/add-distributions-to-batch

        Args:
            distribution: One item per recipient. Unlike the create calls, the bank
                details are not nested under ``account``. Required keys:
                ``account_number``, ``bank_code`` and ``amount``. Optional keys:
                ``recipient_email``, ``narration`` and ``reference``.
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
        recipient_email: Optional[str] = None,
        bank_code: Optional[str] = None,
        account_number: Optional[str] = None,
        amount: Optional[int] = None,
        narration: Optional[str] = None,
        reference: Optional[str] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Change one distribution in a disbursement.

        ``PATCH /v3/payments/disburse/disbursements/{batch_id}/distributions/{distribution_id}``

        Docs: https://docs.mono.co/api/disburse/update-distribution-in-batch

        Pass only the fields you want to change; the rest are left out of the
        request. The fields go at the top level of the body. The docs wrap them
        in a ``distribution`` list, but the API rejects that key with a 400
        ("property distribution should not exist").

        Args:
            recipient_email: New email address for the recipient.
            bank_code: New bank code for the recipient's account.
            account_number: New account number for the recipient.
            amount: New amount. Sent as given; the docs do not state the unit.
            narration: New narration for the payout.
            reference: New reference for this distribution.
        """
        return self._request(
            "PATCH",
            path(_DISBURSEMENTS + "/{}/distributions/{}", batch_id, distribution_id),
            body=clean(
                {
                    "recipient_email": recipient_email,
                    "bank_code": bank_code,
                    "account_number": account_number,
                    "amount": amount,
                    "narration": narration,
                    "reference": reference,
                }
            ),
            options=options,
        )

    def delete_distribution_in_batch(
        self,
        batch_id: str,
        distribution_id: str,
        *,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Remove one distribution from a disbursement.

        ``DELETE /v3/payments/disburse/disbursements/{batch_id}/distributions/{distribution_id}``

        Docs: https://docs.mono.co/api/disburse/delete-distribution-in-batch
        """
        return self._request(
            "DELETE",
            path(_DISBURSEMENTS + "/{}/distributions/{}", batch_id, distribution_id),
            options=options,
        )

    def fetch_all_distributions_in_batch(
        self, batch_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """List the distributions in a disbursement.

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
        """Get one distribution in a disbursement.

        ``GET /v3/payments/disburse/disbursements/{batch_id}/distributions/{distribution_id}``

        Docs: https://docs.mono.co/api/disburse/fetch-a-single-distribution
        """
        return self._request(
            "GET",
            path(_DISBURSEMENTS + "/{}/distributions/{}", batch_id, distribution_id),
            options=options,
        )
