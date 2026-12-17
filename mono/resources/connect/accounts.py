"""Connect account operations."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Optional, Union

from ..._transport import R, RequestOptions
from ..._utils import bool_header, clean, path
from .._base import Resource


class Accounts(Resource[R]):
    """Connect account endpoints."""

    def account_details(
        self,
        account_id: str,
        *,
        realtime: Optional[bool] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Get the details of a linked account.

        ``GET /v2/accounts/{id}``

        Docs: https://docs.mono.co/api/bank-data/accounts/details

        Check ``data.meta.data_status`` (``AVAILABLE``, ``PARTIAL``, ``UNAVAILABLE`` or
        ``FAILED``) before calling the other data operations.

        Args:
            realtime: Sent as the ``x-realtime`` header. ``True`` starts a real time data request.
        """
        return self._request(
            "GET",
            path("/v2/accounts/{}", account_id),
            headers={"x-realtime": bool_header(realtime)},
            options=options,
        )

    def account_identity(self, account_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Get the identity details of the account holder.

        ``GET /v2/accounts/{id}/identity``

        Docs: https://docs.mono.co/api/bank-data/accounts/identity
        """
        return self._request("GET", path("/v2/accounts/{}/identity", account_id), options=options)

    def account_balance(
        self,
        account_id: str,
        *,
        realtime: Optional[bool] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Get the balance of a linked account.

        ``GET /v2/accounts/{id}/balance``

        Docs: https://docs.mono.co/api/bank-data/accounts/account-balance

        Args:
            realtime: Sent as the ``x-realtime`` header. ``True`` starts a real time data request.
        """
        return self._request(
            "GET",
            path("/v2/accounts/{}/balance", account_id),
            headers={"x-realtime": bool_header(realtime)},
            options=options,
        )

    def income(
        self,
        account_id: str,
        *,
        period: Optional[Union[int, str]] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Request an income analysis of a linked account.

        ``GET /v2/accounts/{id}/income``

        Docs: https://docs.mono.co/api/bank-data/accounts/income

        The response only acknowledges the request. The income data is delivered to your
        webhook as a ``mono.events.account_income`` event. Because the request starts that
        asynchronous job, it is never retried, whatever the client's ``max_retries``.

        Args:
            period: Number of months to consider (``6`` means the last 6 months). When
                omitted, the account's lifetime transactions are considered.
        """
        return self._request(
            "GET",
            path("/v2/accounts/{}/income", account_id),
            query=clean({"period": period}),
            options=options,
            retry=False,
        )

    def income_records(
        self,
        account_id: str,
        *,
        page: Optional[Union[int, str]] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """List the income records of a linked account.

        ``GET /v2/accounts/{id}/income-records``

        Docs: https://docs.mono.co/api/bank-data/accounts/income-records

        Args:
            page: Page number. The API defaults to 1.
        """
        return self._request(
            "GET",
            path("/v2/accounts/{}/income-records", account_id),
            query=clean({"page": page}),
            options=options,
        )

    def get_customer_accounts(self, *, options: Optional[RequestOptions] = None) -> R:
        """List the accounts linked to your app.

        ``GET /v2/accounts``

        Docs: https://docs.mono.co/api/bank-data/accounts/get-accounts

        The docs list no query parameters. The response ``meta.next`` carries a ``page``
        value, which you can pass with ``options={"query": {"page": ...}}``.
        """
        return self._request("GET", "/v2/accounts", options=options)

    def credit_worthiness(
        self,
        account_id: str,
        *,
        bvn: str,
        principal: float,
        interest_rate: float,
        term: float,
        run_credit_check: bool,
        existing_loans: Optional[Sequence[Mapping[str, Any]]] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Request a credit worthiness assessment of a linked account for a proposed loan.

        ``POST /v2/accounts/{id}/creditworthiness``

        Docs: https://docs.mono.co/api/bank-data/accounts/credit-worthiness

        The response only acknowledges the request. The result is delivered to your webhook
        as a ``mono.events.account_credit_worthiness`` event.

        Args:
            principal: Amount being given, in kobo.
            interest_rate: Interest rate, e.g. ``5``.
            term: Loan term in months, e.g. ``12``.
            run_credit_check: Whether to include credit-bureau history.
            existing_loans: Loan objects, sent as given. Keys in the documented example:
                ``tenor``, ``date_opened``, ``closed_date``, ``institution``, ``currency``,
                ``repayment_amount``, ``opening_balance`` and ``repayment_schedule``
                (a list of objects, e.g. ``[{"10-2023": "paid", "11-2023": "failed"}]``).
        """
        return self._request(
            "POST",
            path("/v2/accounts/{}/creditworthiness", account_id),
            body=clean(
                {
                    "bvn": bvn,
                    "principal": principal,
                    "interest_rate": interest_rate,
                    "term": term,
                    "run_credit_check": run_credit_check,
                    "existing_loans": existing_loans,
                }
            ),
            options=options,
        )

    def unlink(self, account_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Unlink an account from your app.

        ``POST /v2/accounts/{id}/unlink``

        Docs: https://docs.mono.co/api/bank-data/accounts/unlink
        """
        return self._request("POST", path("/v2/accounts/{}/unlink", account_id), options=options)
