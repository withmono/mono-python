"""Customer operations."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

from .._transport import R, RequestOptions
from .._utils import clean, path
from ._base import Resource


class Customers(Resource[R]):
    """Customers endpoints."""

    def create_a_customer_individual(
        self,
        *,
        email: str,
        first_name: str,
        last_name: str,
        address: str,
        phone: str,
        identity: Mapping[str, Any],
        date_of_birth: Optional[str] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Create a customer who is an individual.

        ``POST /v2/customers``

        Docs: https://docs.mono.co/api/customer/create-a-customer

        The body is always sent with ``type="individual"``.

        Args:
            address: Maximum 100 characters.
            identity: ``{"type": ..., "number": ...}``. ``type`` is e.g. ``"bvn"`` (no white
                spaces) and ``number`` is the customer's BVN.
            date_of_birth: ``YYYY-MM-DD``.
        """
        return self._request(
            "POST",
            "/v2/customers",
            body=clean(
                {
                    "identity": identity,
                    "email": email,
                    "type": "individual",
                    "first_name": first_name,
                    "last_name": last_name,
                    "address": address,
                    "phone": phone,
                    "date_of_birth": date_of_birth,
                }
            ),
            options=options,
        )

    def create_a_customer_business(
        self,
        *,
        email: str,
        business_name: str,
        address: str,
        phone: str,
        identity: Mapping[str, Any],
        date_of_birth: Optional[str] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Create a customer that is a business.

        ``POST /v2/customers``

        Docs: https://docs.mono.co/api/customer/create-a-business-customer

        The body is always sent with ``type="business"``.

        Args:
            address: Maximum 100 characters.
            identity: ``{"type": ..., "number": ...}``. ``type`` is e.g. ``"bvn"`` (no white
                spaces) and ``number`` is the BVN of one of the company shareholders.
            date_of_birth: ``YYYY-MM-DD``.
        """
        return self._request(
            "POST",
            "/v2/customers",
            body=clean(
                {
                    "identity": identity,
                    "email": email,
                    "type": "business",
                    "business_name": business_name,
                    "address": address,
                    "phone": phone,
                    "date_of_birth": date_of_birth,
                }
            ),
            options=options,
        )

    def retrieve_a_customer(
        self, customer_id: str, *, options: Optional[RequestOptions] = None
    ) -> R:
        """Get one customer by id.

        ``GET /v2/customers/{id}``

        Docs: https://docs.mono.co/api/customer/retrieve-a-customer
        """
        return self._request("GET", path("/v2/customers/{}", customer_id), options=options)

    def list_all_customers(
        self,
        *,
        page: Optional[int] = None,
        phone: Optional[str] = None,
        email: Optional[str] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """List your customers, one page at a time.

        ``GET /v2/customers``

        Docs: https://docs.mono.co/api/customer/list-all-customers

        Args:
            page: Page number. The response ``meta`` carries ``total``, ``pages``,
                ``previous`` and ``next``.
            phone: Filter by phone number.
            email: Filter by email.
        """
        return self._request(
            "GET",
            "/v2/customers",
            query=clean({"page": page, "phone": phone, "email": email}),
            options=options,
        )

    def get_all_customer_transactions(
        self,
        customer_id: str,
        *,
        period: str,
        page: int,
        account: Optional[str] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """List the transactions of a customer's linked accounts.

        ``GET /v2/customers/{id}/transactions``

        Docs: https://docs.mono.co/api/customer/get-all-customer-transactions

        Args:
            period: Look-back window, e.g. ``"last12months"``.
            page: Page number. Pagination ``meta`` is nested per account, inside
                ``data[].account_transaction_data``.
            account: Restrict the result to one account id.
        """
        return self._request(
            "GET",
            path("/v2/customers/{}/transactions", customer_id),
            query=clean({"period": period, "page": page, "account": account}),
            options=options,
        )

    def fetch_all_linked_accounts(
        self,
        *,
        account_number: Optional[str] = None,
        page: Optional[int] = None,
        name: Optional[str] = None,
        institution: Optional[str] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """List the accounts linked to your app, one page at a time.

        ``GET /v2/accounts``

        Docs: https://docs.mono.co/api/customer/fetch-all-linked-accounts

        Args:
            account_number: Filter by account number.
            page: Page number. The response ``meta`` carries ``total``, ``pages``,
                ``previous`` and ``next``.
            name: Filter by account name.
            institution: Filter by institution id.
        """
        return self._request(
            "GET",
            "/v2/accounts",
            query=clean(
                {
                    "account_number": account_number,
                    "page": page,
                    "name": name,
                    "institution": institution,
                }
            ),
            options=options,
        )

    def update_a_customer(
        self,
        customer_id: str,
        *,
        address: Optional[str] = None,
        phone: Optional[str] = None,
        type: Optional[str] = None,
        first_name: Optional[str] = None,
        last_name: Optional[str] = None,
        business_name: Optional[str] = None,
        identity: Optional[Mapping[str, Any]] = None,
        options: Optional[RequestOptions] = None,
    ) -> R:
        """Update a customer. Only the arguments you pass are sent.

        ``PATCH /v2/customers/{id}``

        Docs: https://docs.mono.co/api/customer/update-a-customer

        Args:
            type: ``"individual"`` or ``"business"``.
            first_name: Required by the API when changing ``type`` to individual.
            last_name: Required by the API when changing ``type`` to individual.
            business_name: Required by the API when changing ``type`` to business.
            identity: ``{"type": ..., "number": ...}`` (e.g. type ``"bvn"``). The API requires
                both keys when either is updated.
        """
        return self._request(
            "PATCH",
            path("/v2/customers/{}", customer_id),
            body=clean(
                {
                    "identity": identity,
                    "address": address,
                    "phone": phone,
                    "type": type,
                    "first_name": first_name,
                    "last_name": last_name,
                    "business_name": business_name,
                }
            ),
            options=options,
        )

    def delete_a_customer(self, customer_id: str, *, options: Optional[RequestOptions] = None) -> R:
        """Delete a customer.

        ``DELETE /v2/customers/{id}``

        Docs: https://docs.mono.co/api/customer/delete-a-customer
        """
        return self._request("DELETE", path("/v2/customers/{}", customer_id), options=options)
