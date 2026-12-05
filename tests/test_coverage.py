"""Every operation in the SDK coverage mapping exists on both clients."""

from __future__ import annotations

import inspect
from functools import reduce

import pytest

from mono import AsyncMono, Mono

# (resource attribute path, method name, HTTP method, endpoint)
OPERATIONS = [
    ("customers", "create_a_customer_business", "POST", "/v2/customers"),
    ("customers", "create_a_customer_individual", "POST", "/v2/customers"),
    ("customers", "delete_a_customer", "DELETE", "/v2/customers/{id}"),
    ("customers", "fetch_all_linked_accounts", "GET", "/v2/accounts"),
    ("customers", "get_all_customer_transactions", "GET", "/v2/customers/{id}/transactions"),
    ("customers", "list_all_customers", "GET", "/v2/customers"),
    ("customers", "retrieve_a_customer", "GET", "/v2/customers/{id}"),
    ("customers", "update_a_customer", "PATCH", "/v2/customers/{id}"),
    ("connect.auth", "exchange_token", "POST", "/v2/accounts/auth"),
    ("connect.auth", "initiate_account_linking", "POST", "/v2/accounts/initiate"),
    ("connect.auth", "account_reauthorisation", "POST", "/v2/accounts/initiate"),
    ("connect.accounts", "account_balance", "GET", "/v2/accounts/{id}/balance"),
    ("connect.accounts", "credit_worthiness", "POST", "/v2/accounts/{id}/creditworthiness"),
    ("connect.accounts", "account_details", "GET", "/v2/accounts/{id}"),
    ("connect.accounts", "get_customer_accounts", "GET", "/v2/accounts"),
    ("connect.accounts", "account_identity", "GET", "/v2/accounts/{id}/identity"),
    ("connect.accounts", "income", "GET", "/v2/accounts/{id}/income"),
    ("connect.accounts", "income_records", "GET", "/v2/accounts/{id}/income-records"),
    ("connect.accounts", "unlink", "POST", "/v2/accounts/{id}/unlink"),
    ("connect.transactions", "credits", "GET", "/v2/accounts/{id}/credits"),
    ("connect.transactions", "debits", "GET", "/v2/accounts/{id}/debits"),
    ("connect.transactions", "transactions", "GET", "/v2/accounts/{id}/transactions"),
    ("connect.statements", "statements", "GET", "/v2/accounts/{id}/statement"),
    ("connect.statements", "poll_pdf_status", "GET", "/v2/accounts/{id}/statement/jobs/{jobId}"),
    ("connect.enrichment", "enrichment_records", "GET", "/v2/enrichments/record/{jobId}"),
    ("connect.enrichment", "job_tracker", "GET", "/v2/accounts/jobs/{id}"),
    ("connect.enrichment", "statement_insights", "GET", "/v2/accounts/{id}/statement/insights"),
    (
        "connect.enrichment",
        "statement_insights_records",
        "GET",
        "/v2/enrichments/{id}/statement-insights/records",
    ),
    (
        "connect.enrichment",
        "transaction_categorisation",
        "POST",
        "/v2/accounts/{id}/transactions/categorise",
    ),
    (
        "connect.enrichment",
        "transaction_categorisation_records",
        "GET",
        "/v1/enrichments/transaction-categorisation/records",
    ),
    (
        "connect.enrichment",
        "transaction_categorisation_upload",
        "POST",
        "/v2/enrichments/transaction-categorisation",
    ),
    (
        "connect.enrichment",
        "transaction_metadata",
        "POST",
        "/v2/accounts/{id}/transactions/metadata",
    ),
    (
        "connect.enrichment",
        "transaction_metadata_records",
        "GET",
        "/v1/enrichments/transaction-metadata/records",
    ),
    (
        "connect.enrichment",
        "transaction_metadata_upload",
        "POST",
        "/v2/enrichments/transaction-metadata",
    ),
    ("connect.investments", "assets", "GET", "/v2/accounts/{id}/assets"),
    ("connect.investments", "earnings", "GET", "/v2/accounts/{id}/earnings"),
    ("connect.investments", "liabilities", "GET", "/v2/accounts/{id}/liabilities"),
    ("connect.partners", "commit_session", "POST", "/v2/connect/commit"),
    ("connect.partners", "create_account_linking_session", "POST", "/v2/connect/session"),
    ("connect.partners", "login", "POST", "/v2/connect/login"),
    ("connect.partners", "reauth_login", "POST", "/v2/connect/reauth/login"),
    ("connect.partners", "reauth_session", "POST", "/v2/connect/reauth/session"),
    ("connect.partners", "retrieve_sandbox_credentials", "POST", "/v2/connect/sandbox"),
    ("payments", "fetch_all_payments", "GET", "/v2/payments/transactions"),
    ("payments", "initiate_onetime_payment", "POST", "/v2/payments/initiate"),
    ("payments", "verify_payment_status", "GET", "/v2/payments/verify/{reference}"),
    ("direct_debit", "balance_inquiry", "GET", "/v3/payments/mandates/{id}/balance-inquiry"),
    ("direct_debit", "debit_account", "POST", "/v3/payments/mandates/{id}/debit"),
    ("direct_debit", "retrieve_all_debits", "GET", "/v3/payments/mandates/debits"),
    ("direct_debit", "retrieve_a_debit", "GET", "/v3/payments/mandates/{id}/debits/{reference}"),
    ("direct_debit", "fetch_all_debits_for_a_mandate", "GET", "/v3/payments/mandates/{id}/debits"),
    ("direct_debit", "cancel_a_mandate", "PATCH", "/v3/payments/mandates/{id}/cancel"),
    ("direct_debit", "create_a_mandate", "POST", "/v3/payments/mandates"),
    ("direct_debit", "get_all_mandates", "GET", "/v3/payments/mandates"),
    ("direct_debit", "get_banks", "GET", "/v3/banks/list"),
    ("direct_debit", "initiate_mandate_authorisation", "POST", "/v2/payments/initiate"),
    ("direct_debit", "pause_a_mandate", "PATCH", "/v3/payments/mandates/{id}/pause"),
    ("direct_debit", "reinstate_a_mandate", "PATCH", "/v3/payments/mandates/{id}/reinstate"),
    ("direct_debit", "retrieve_a_mandate", "GET", "/v3/payments/mandates/{id}"),
    ("direct_debit", "retrieve_a_mandate_via_reference", "GET", "/v3/payments/mandates/{id}"),
    ("direct_debit", "signed_mandate_api_reference_deprecated", "POST", "/v3/payments/mandates"),
    (
        "direct_debit",
        "toggle_partial_sweep",
        "PATCH",
        "/v3/payments/mandates/{id}/partial-sweep/toggle",
    ),
    (
        "disburse",
        "add_distributions_to_batch",
        "POST",
        "/v3/payments/disburse/disbursements/{batch_id}/distributions",
    ),
    ("disburse", "create_instant_disbursement", "POST", "/v3/payments/disburse/disbursements"),
    ("disburse", "create_scheduled_disbursement", "POST", "/v3/payments/disburse/disbursements"),
    ("disburse", "create_source_account", "POST", "/v3/payments/disburse/source-accounts"),
    (
        "disburse",
        "delete_distribution_in_batch",
        "DELETE",
        "/v3/payments/disburse/disbursements/{batch_id}/distributions/{distribution_id}",
    ),
    ("disburse", "fetch_a_disbursement", "GET", "/v3/payments/disburse/disbursements/{batch_id}"),
    (
        "disburse",
        "fetch_a_single_distribution",
        "GET",
        "/v3/payments/disburse/disbursements/{batch_id}/distributions/{distribution_id}",
    ),
    ("disburse", "fetch_all_disbursements", "GET", "/v3/payments/disburse/disbursements"),
    (
        "disburse",
        "fetch_all_distributions_in_batch",
        "GET",
        "/v3/payments/disburse/disbursements/{batch_id}/distributions",
    ),
    ("disburse", "fetch_all_source_accounts", "GET", "/v3/payments/disburse/source-accounts"),
    (
        "disburse",
        "fetch_source_account",
        "GET",
        "/v3/payments/disburse/source-accounts/{account_id}",
    ),
    (
        "disburse",
        "transition_disbursement",
        "POST",
        "/v3/payments/disburse/disbursements/{batch_id}/transition",
    ),
    (
        "disburse",
        "update_distribution_in_batch",
        "PATCH",
        "/v3/payments/disburse/disbursements/{batch_id}/distributions/{distribution_id}",
    ),
    (
        "disburse",
        "update_source_account",
        "PUT",
        "/v3/payments/disburse/source-accounts/{account_id}/status",
    ),
    ("money_operations", "create_a_subaccount", "POST", "/v2/payments/payout/sub-account"),
    ("money_operations", "fetch_all_subaccounts", "GET", "/v2/payments/payout/sub-accounts"),
    ("money_operations", "payouts", "GET", "/v2/payments/payouts"),
    ("money_operations", "payout_transactions", "GET", "/v2/payments/payout/{payout}/transactions"),
    ("money_operations", "refund", "POST", "/v2/payments/refund"),
    ("lookup", "account_number_lookup", "POST", "/v3/lookup/account-number"),
    ("lookup", "house_address_verification", "POST", "/v3/lookup/address"),
    ("lookup", "banks_listing_nip", "GET", "/v3/lookup/banks"),
    ("lookup", "credit_history", "POST", "/v3/lookup/credit-history/{provider}"),
    ("lookup", "drivers_license_lookup", "POST", "/v3/lookup/driver_license"),
    ("lookup", "international_passport_lookup", "POST", "/v3/lookup/passport"),
    ("lookup", "mashup_lookup", "POST", "/v3/lookup/mashup"),
    ("lookup", "poll_nin_job", "GET", "/v3/lookup/nin/{jobId}/job"),
    ("lookup", "nin_lookup", "POST", "/v3/lookup/nin"),
    ("lookup", "tin_lookup", "POST", "/v3/lookup/tin"),
    ("lookup.bvn", "fetch_bvn_details", "POST", "/v3/lookup/bvn/details"),
    ("lookup.bvn", "fetch_bvn_details", "POST", "/v3/lookup/bvn"),
    ("lookup.bvn", "initiate_bvn_lookup", "POST", "/v3/lookup/bvn/initiate"),
    ("lookup.bvn", "verify_bvn_otp", "POST", "/v3/lookup/bvn/verify"),
    ("lookup.cac", "lookup_a_business", "GET", "/v3/lookup/cac"),
    ("lookup.cac", "lookup_change_of_name", "GET", "/v3/lookup/cac/company/{id}/change-of-name"),
    ("lookup.cac", "lookup_the_directors", "GET", "/v3/lookup/cac/company/{id}/directors"),
    (
        "lookup.cac",
        "lookup_previous_address",
        "GET",
        "/v3/lookup/cac/company/{id}/previous-address",
    ),
    ("lookup.cac", "lookup_company_profile", "GET", "/v3/lookup/cac/profile/{rcnumber}"),
    (
        "lookup.cac",
        "lookup_persons_with_significant_control",
        "GET",
        "/v3/lookup/cac/company/{id}/psc",
    ),
    ("lookup.cac", "lookup_a_secretary", "GET", "/v3/lookup/cac/company/{id}/secretary"),
    ("lookup.cac", "lookup_shareholder_details", "GET", "/v3/lookup/cac/company/{id}"),
    ("lookup.cac", "cac_status_report", "GET", "/v3/lookup/cac/company/{id}/status-report"),
    ("lookup.phone", "initiate_phone_number_nin_lookup", "POST", "/v3/lookup/phone/initiate"),
    ("lookup.phone", "phone_number_nin_lookup", "POST", "/v3/lookup/phone"),
    ("lookup.phone", "verify_phone_number_nin_otp", "POST", "/v3/lookup/phone/verify"),
    ("lookup.watchlist", "batch_screening", "POST", "/v3/lookup/watchlist/batch"),
    ("lookup.watchlist", "get_audit_log", "GET", "/v3/lookup/watchlist/{id}/audit-log"),
    ("lookup.watchlist", "get_screening_report", "GET", "/v3/lookup/watchlist/{id}/report"),
    ("lookup.watchlist", "get_screening_result", "GET", "/v3/lookup/watchlist/{id}"),
    ("lookup.watchlist", "start_monitoring", "POST", "/v3/lookup/watchlist/monitor"),
    ("lookup.watchlist", "stop_monitoring", "DELETE", "/v3/lookup/watchlist/monitor/{id}"),
    ("lookup.watchlist", "submit_screening", "POST", "/v3/lookup/watchlist"),
    ("prove", "blacklist_customer", "POST", "/v1/prove/customers/blacklist"),
    ("prove", "fetch_all_shared_customers_details", "GET", "/v1/prove/customers"),
    ("prove", "fetch_customer_details", "GET", "/v1/prove/customers/:reference"),
    ("prove", "initiate_prove", "POST", "/v1/prove/initiate"),
    ("prove", "revoke_data_access", "DELETE", "/v1/prove/customers/:reference"),
    ("prove", "whitelist_customer", "POST", "/v1/prove/customers/whitelist"),
    ("telco", "telco_balances", "GET", "/v2/accounts/{id}/balances"),
    ("telco", "telco_details", "GET", "/v2/accounts/{id}"),
    ("telco", "telco_identity", "GET", "/v2/accounts/{id}/identity"),
    ("telco", "telco_login", "POST", "/v2/telecom/auth"),
    ("telco", "telco_otp_verification", "POST", "/v2/telecom/verify"),
    ("telco", "telco_token_exchange", "POST", "/v2/accounts/auth"),
    ("telco", "telco_transactions", "GET", "/v2/accounts/{id}/transactions"),
    ("whatsapp_payments", "get_all_beneficiaries", "GET", "/owo/v1/beneficiaries"),
    ("whatsapp_payments", "get_beneficiary", "GET", "/owo/v1/beneficiaries/:id"),
    ("whatsapp_payments", "link", "POST", "/owo/v1/beneficiaries/link"),
    ("whatsapp_payments", "unlink", "POST", "/owo/v1/beneficiaries/unlink"),
    ("whatsapp_payments", "all_fund_requests", "GET", "/owo/v1/fund-requests"),
    ("whatsapp_payments", "get_funding_request_by_id", "GET", "/owo/v1/fund-requests/:id"),
    ("whatsapp_payments", "initiate_one_time_fund_request", "POST", "/owo/v1/fund-requests"),
    ("whatsapp_payments", "initiate_recurring_fund_request", "POST", "/owo/v1/fund-requests"),
    (
        "whatsapp_payments",
        "all_fund_request_payments",
        "GET",
        "/owo/v1/fund-requests/{fund_request_id}/payments",
    ),
    (
        "whatsapp_payments",
        "get_a_specific_payment_detail",
        "GET",
        "/owo/v1/fund-requests/{fund_request_id}/payments/{payment_id}",
    ),
    ("whatsapp_payments", "check_user_status", "GET", "/owo/v1/users/status"),
    ("misc", "bank_coverage", "GET", "/v3/institutions"),
    ("misc", "name_enquiry", "POST", "/v1/misc/verify/account"),
]

# The mapping lists ``fetch_bvn_details`` for two routes; the undocumented ``POST /v3/lookup/bvn``
# is exposed under a distinct name because one class cannot hold two methods with one name.
EXTRA = [("lookup.bvn", "fetch_bvn_details_direct")]

NAMES = sorted({(r, m) for r, m, _, _ in OPERATIONS} | set(EXTRA))


def _resolve(client: object, dotted: str) -> object:
    return reduce(getattr, dotted.split("."), client)


def test_mapping_size() -> None:
    assert len(OPERATIONS) == 140


@pytest.mark.parametrize(("resource", "method"), NAMES)
def test_operation_exists(resource: str, method: str) -> None:
    for client in (Mono("test_sk_key"), AsyncMono("test_sk_key")):
        fn = getattr(_resolve(client, resource), method, None)
        assert callable(fn), f"{resource}.{method} missing on {type(client).__name__}"
        params = inspect.signature(fn).parameters
        assert "options" in params, f"{resource}.{method} lacks the options parameter"
        assert list(params)[-1] == "options"
