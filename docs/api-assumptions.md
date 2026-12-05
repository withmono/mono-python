# API assumptions

The Mono API reference (https://docs.mono.co/api) is the source of truth for this SDK. Where it is ambiguous, inconsistent or silent, the SDK makes a choice. This document lists each choice so it can be reviewed against the live API.

Each entry gives the operation, what the documentation leaves unclear, and what the SDK does. Operation names are `client.<resource>.<method>`.

## General behaviour

- Method arguments that are `None` are omitted from the request. Only this top level is filtered: mappings and lists passed by the caller (`customer`, `meta`, `split`, ...) are sent verbatim, so a `None` inside them is sent as JSON `null`.
- Parameters are passed through without validation. Allowed values (enums), formats and length limits listed in docstrings are not enforced; the API rejects bad values.
- Anything the SDK does not expose as a parameter can be sent with `options={"query": {...}}` or `options={"body": {...}}`.
- `mono-sec-key` is sent on every request, even where the docs' sample requests omit it.
- Amounts are typed `int` and are not converted. The documentation shows integer examples and, for most operations, kobo.
- Only `GET` requests are retried, and only when `max_retries` is set.

## Highest-impact items

These need a live check first.

1. **Operations with no reference page.** They come from the SDK coverage mapping only, so request and response shapes are unverified. The SDK sends the fields it was given and nothing else.
   - `misc.name_enquiry` (`POST /v1/misc/verify/account`)
   - `lookup.bvn.fetch_bvn_details_direct` (`POST /v3/lookup/bvn`)
   - `lookup.phone.phone_number_nin_lookup` (`POST /v3/lookup/phone`)
   - `direct_debit.signed_mandate_api_reference_deprecated` (`POST /v3/payments/mandates`)
2. **Retrieve Sandbox Credentials method ambiguity** (`connect.partners.retrieve_sandbox_credentials`). The page header and API index say `POST /v2/connect/sandbox`, but the sample request shows `GET /v2/connect/session`. The SDK sends `POST /v2/connect/sandbox`.
3. **CSV upload encoding** (`connect.enrichment.transaction_categorisation_upload`, `transaction_metadata_upload`). The docs do not state the encoding or the file field name. The SDK sends `multipart/form-data` with one part named `file`.
4. **`direct_debit.retrieve_a_mandate_via_reference` shares a wire path with `retrieve_a_mandate`.** Both are `GET /v3/payments/mandates/{id}`; the reference goes in the `{id}` segment.

## Customers

- **`create_a_customer_individual`**: `type` is not marked required and has no documented enum (only the example `individual`). The SDK always sends `type="individual"`. It is not a parameter; override with `options={"body": {"type": ...}}`.
- **`create_a_customer_business`**: `type` must be `business`. The SDK always sends it; it is not a parameter.
- **`create_a_customer_*`, `update_a_customer` `identity`**: sent as given. The keys `type` and `number` are documented but not validated.
- **`list_all_customers`, `fetch_all_linked_accounts`**: `page` is typed string in the docs. The SDK types it `Optional[int]`; the query string is identical.
- **`get_all_customer_transactions`**: the `account` query is typed number but the example is an account id. The SDK types it `Optional[str]`. Allowed `period` values are not listed; it is passed through. `period` and `page` are required, as documented.
- **`update_a_customer`**: no field is marked required, so all are optional. The conditional rules (names required when changing `type`, both identity keys together) are left to the API.

## Connect

### auth

- **`initiate_account_linking`, `account_reauthorisation`**: allowed `scope` values are not listed (only `auth` and `reauth` appear). `scope` is a required free-form string on linking and defaults to `"reauth"` on reauthorisation. `customer.name` and `customer.email` are required unless `customer.id` is given, so `customer` is a required mapping whose keys are not checked. The "minimum 10 characters" rule for `meta.ref` is not enforced (the docs' own reauth example uses 6).
- **`exchange_token`**: `Content-Type` is listed as a required header. It is set by the JSON encoding, not by a parameter.

### accounts

- **`account_details`, `account_balance`, and other `realtime` operations**: the header table says `x-realtime`, while prose on the Details and Transactions pages says `x-real-time`. The SDK sends `x-realtime`.
- **`income`, `income_records`**: `period` and `page` are documented as strings holding numbers. The SDK accepts `int` or `str` and sends the value as given.
- **`get_customer_accounts`**: no query parameters are documented, but `meta.next` carries a `page` value. None is exposed; use `options={"query": {"page": ...}}`.
- **`credit_worthiness`**: `principal`, `interest_rate` and `term` are typed number (SDK: `float`; ints pass through). The `existing_loans` item schema is inferred from the example; items are sent as given and `None` values inside them are not stripped.
- **`unlink`**: no request body is documented. The SDK sends `POST` with no body.

### transactions

- **`transactions`**: the `start`/`end` format is implied only by the example (`01-10-2020`). Values are passed through, and the "end is required with start" rule is left to the API. No `page` parameter is documented although `meta.next` carries `?page=2`; use `options`.
- **`credits`, `debits`**: error response shapes are not documented. Raw data is returned.

### statements

- **`statements`**: `x-realtime` is mentioned only in a callout, not in the header table; the SDK exposes it as `realtime`. The `period` grammar (`last12months` example versus "in months (1-12)") and `output` casing (`PDF`) are not specified; both are passed through. With `output="PDF"` the docs show a 201 job object, so the SDK returns the normal JSON response and does no byte handling.
- **`poll_pdf_status`**: only the job statuses `BUILDING` and `BUILT` are documented. The SDK does not interpret the status.

### enrichment

- **`transaction_categorisation_upload`, `transaction_metadata_upload`**: see the highest-impact items. The sample request shows a JSON content type, no body, and the error "No file uploaded". The CSV content (columns `type` and `narration`) is not inspected.
- **`enrichment_records`**: the `jobId` path parameter appears only in the URL. The SDK treats it as a required string `job_id`.
- **`enrichment_records`, `statement_insights_records`, `transaction_categorisation_records`, `transaction_metadata_records`**: no query parameters are documented, but responses carry `meta` with `pages`, `previous` and `next`. The SDK exposes an optional `page: int`, sent only when given.
- **`transaction_categorisation_records`, `transaction_metadata_records`**: these use the `/v1` prefix shown on their reference pages; the other enrichment routes use `/v2`.
- **`statement_insights`**: a `GET` that starts an asynchronous job. The SDK treats it as a normal `GET`, so the retry policy for `GET` applies if `max_retries` is set.
- No `x-realtime` header is documented for any enrichment operation; none is sent.

### investments

- **`liabilities`**: the response shape is not documented. Raw data is returned.

### partners

- **`retrieve_sandbox_credentials`**: see the highest-impact items. The SDK sends `POST /v2/connect/sandbox` with no body and the required `x-session-id` header.
- **`create_account_linking_session`**: the API index lists `redirect_url` as required; the operation page does not mention it. The SDK makes it optional and omits it unless given. `institution` and `auth_method` are top-level strings here (per the page), unlike the nested `institution` object in `auth.initiate_account_linking`.
- **`reauth_session`**: the page documents no `x-session-id` header, so the method takes no `session_id` and sends no such header. Pass one with `options={"headers": {...}}` if the live API turns out to need it.
- **`reauth_login`**: the header table lists `x-session-id` as required, but the sample request omits it. `session_id` is required.

## Payments

- **`initiate_onetime_payment`, and `direct_debit.initiate_mandate_authorisation`**: both use `POST /v2/payments/initiate`, and the docs state no server-side discriminator. The SDK defaults `type` to `onetime-debit` and `recurring-debit` respectively, and `method="mandate"` for the mandate method (documented required, single value). All defaults can be overridden.
- **`fetch_all_payments`**: no query parameter is marked required, so all are optional. `start` and `end` are documented as `dd-mm-yyyy`.

## Direct debit

- **`signed_mandate_api_reference_deprecated`**: no reference page exists; the route comes from the coverage mapping and the body is undocumented. The SDK takes `body` as a mapping, sends it unchanged to `POST /v3/payments/mandates`, and emits a `DeprecationWarning` pointing at `create_a_mandate`. The body is not cleaned.
- **`retrieve_a_mandate_via_reference`**: the page prints the same route as Retrieve a Mandate and only renames the parameter. On the wire the two methods are identical.
- **`initiate_mandate_authorisation`**: the API index marks `frequency`, `retrial_frequency`, `initial_debit_date`, `grace_period` and `minimum_due` as required unconditionally; the page marks them only on the Fixed tab. The SDK makes them optional. `allow_partial_sweep` (Variable tab only) is optional. `customer` is a required mapping (`{"id": ...}`).
- **`create_a_mandate`**: `account_number` and `bank_code` are marked required, but the Fixed tab says they are not needed when `account` is passed. All three are optional in the SDK. Fixed-only fields and `verification_method` (Variable tab only) are optional. `customer` is a flat id string here, not a mapping.
- **`create_a_mandate` dates**: the docs show `DD-MM-YYYY` on the Variable example and `YYYY-MM-DD` on the Fixed example. Strings are passed through unchanged.
- **`retrial_frequency`, `interval`**: typed string on one page and number on the other. Both are `Union[int, str]` on both mandate methods.
- **Amounts and counts**: several amounts are printed as `string` but all examples are integers. Amounts are `int`; `grace_period`, `minimum_due`, `initial_debit_amount` and `max_linked_accounts` are `int`.
- **`balance_inquiry`**: `amount` is a string query parameter with no stated unit. The SDK types it `Optional[int]` and does not claim a unit.
- **`get_all_mandates`**: `limit` and `page` are both marked required with no defaults, so both are required keyword arguments. The paging shape of the response is not documented.
- **`retrieve_all_debits`**: only `status`, `start_date` and `end_date` are documented (no pagination), so only those are exposed.
- **`cancel_a_mandate`, `pause_a_mandate`, `reinstate_a_mandate`**: these are `PATCH` requests with no documented body, so none is sent.

## Money operations

- **`payouts`**: `status` is marked required (the only documented value is `settled`), so it is a required keyword. Pagination parameters are undocumented (the sample `next` link uses `page`) and are not exposed; use `options`.
- **`payout_transactions`**: the page labels the path parameter `status` but describes it as the payout id, and the route uses `{payout}`. The SDK names it `payout_id`. The `account` query is marked required, so it is a required keyword.
- **`fetch_all_subaccounts`**: the API index lists `nip_code` and `account_number` as body parameters on this `GET`; the page documents none. The SDK sends no parameters.
- **`create_a_subaccount`**: `account_number` is marked optional with no explanation of when it is needed. It stays optional.

## Disburse

- **Amounts** (`total_amount`, distribution `amount`): typed "number" with integer examples and no stated unit. `total_amount` is `int`; values are sent untouched.
- **`create_instant_disbursement`, `create_scheduled_disbursement`**: `type` defaults to `"instant"` and `"scheduled"`. Allowed values are given only as "e.g." and are not validated. `source` is documented only as "e.g. mandate"; it is a required free string.
- **`create_scheduled_disbursement`**: no execution date or time field is documented, so none is exposed (execution is `transition_disbursement(action="trigger")`). `distribution` is optional and omitted when `None`.
- **Distribution items**: create nests bank details under `account{account_number, bank_code}`; add and update items are flat. The caller's list is sent as given, and each shape is described in the docstring.
- **`update_distribution_in_batch`**: the route targets a single `distribution_id`, yet the documented body wraps a `distribution` array (one element in the example). The SDK follows the docs: `distribution` is a required sequence.
- **`add_distributions_to_batch`, `update_distribution_in_batch`**: the body key is the singular `distribution`, so the keyword is `distribution`.
- **`fetch_all_disbursements`, `fetch_all_source_accounts`, `fetch_all_distributions_in_batch`**: responses carry `pagination{total, page, limit, pages}` but no request parameters are documented. None are exposed; use `options`.
- **`update_source_account`, `transition_disbursement`**: the `action` values (`enable`/`disable`, `trigger`/`cancel`) are in the docstring but not validated.
- **`delete_distribution_in_batch`**: no body is sent.

## Lookup

- **`phone.phone_number_nin_lookup`** (`POST /v3/lookup/phone`): see the highest-impact items. The docs describe only initiate and verify. The SDK sends `body` with `{"phone_number": phone_number}` merged over it.
- **`bvn.fetch_bvn_details_direct`** (`POST /v3/lookup/bvn`): see the highest-impact items. It is listed in the coverage mapping as a second `fetch_bvn_details`, so the SDK gives it a distinct name. It sends `body` as given with `{"bvn": bvn}` merged over it, no body when both are omitted, and no `x-session-id`.
- **`bvn.verify_bvn_otp`**: `phone_number` is tagged required but described as "an alternative phone number that isn't on file", which only fits `method="alternate_phone"`. The SDK makes it optional.
- **`bvn.verify_bvn_otp`, `bvn.fetch_bvn_details`**: the header table marks `x-session-id` required while the sample requests omit it. The SDK requires `session_id` and sends it as `x-session-id`.
- **`cac.cac_status_report`, `watchlist.get_screening_report`**: the responses are PDF. The docs show no `Accept` header. The SDK sends `Accept: application/pdf, application/json` on these two operations instead of the default `Accept: application/json`, so a server that honours content negotiation cannot answer 406; JSON stays listed because errors are JSON. The bytes are in `response.content`; `response.raw` is `None`.
- **`cac.lookup_a_business`**: `exact` is a boolean, sent as `true` or `false` in the query string.
- **`watchlist.submit_screening`, `start_monitoring`**: `date_of_birth` and `gender` are "required for individual" and `address` "required for entity". All three are optional in the SDK and not checked against `type`. Allowed `gender` values and `country` casing are not documented.
- **`watchlist.batch_screening`**: `entries` are sent as given (`None` values inside entries are not stripped). The 1 to 1000 limit is not enforced.
- **`nin_lookup`**: the docs do not say when `date_of_birth` is needed, so it is optional. `output` is a query parameter (only `pdf` is documented).
- **`poll_nin_job`**: the path parameter `jobId` is exposed as `job_id`.

## Prove

- **`initiate_prove`**: `redirect_url` and `bank_accounts` appear in the examples but not in the page's parameter list (the API index marks `bank_accounts` required). Both are optional. `identities` is optional (the API requires it only for `kyc_level=custom`). `customer` is a mapping; keys with `None` values are dropped.
- **`fetch_all_shared_customers_details`**: the type of `include_identity_images` is not stated ("set to true"). It is `Optional[bool]`, sent as `true` or `false`.
- **`blacklist_customer`**: the page types `code` as string but does not say whether the wire value is `"101"` or `101`. It is `str` and sent unchanged. The format of `reason` (free text or the documented title) is undocumented.
- **`:reference` paths**: treated as ordinary URL-quoted path parameters.

## Telco

- **`telco_transactions`**: `page` is not in the parameter list, but the `paging.next` link uses `?page=2`; it is exposed as optional `page: int`. The `start`/`end` format is shown only by example (`01-10-2020`) and not validated. `paginate` is sent as `true` or `false`.
- **`telco_login`**: `provider` is documented as "Airtel, MTN" while the sample sends lowercase `airtel`. Case sensitivity is not documented; the value is passed through.
- **`telco_otp_verification`**: `x-session-id` is required per the header table, so `session_id` is required.
- **`telco_token_exchange`**: it shares `POST /v2/accounts/auth` with the Connect token exchange. The telco page documents only `code`, so only `code` is sent.
- **Response shapes**: telco responses are mostly outside the standard envelope (a bare array for balances, a bare `{"id": ...}` for token exchange, `paging` for transactions). Nothing is reshaped; read `response.raw`.

## WhatsApp payments (Owo)

- **`check_user_status`**: `phone` is not tagged required, though the page text implies it is needed. It is optional and omitted when `None`.
- **Phone parameters**: the docs say "234 format without +", but one sample omits the 234 prefix. Strings are sent untouched.
- **`get_beneficiary`, `get_funding_request_by_id`**: the docs write the placeholder as `:id`, and the Get Funding Request page lists `id` under "Query params" while the URL puts it in the path. Both are URL-quoted path parameters (`beneficiary_id`, `fund_request_id`).
- **`unlink`**: the body field `id` is exposed as keyword `id` (the exact wire name, which shadows the builtin).
- **`get_all_beneficiaries`, `all_fund_requests`**: `limit` is typed string on one page and int on the other. It is `int` on both.
- **`get_all_beneficiaries`, `all_fund_requests`, `all_fund_request_payments`**: responses carry `pagination{offset, limit, has_more}` but no offset or cursor request parameter is documented (payments documents no query parameters). Only documented parameters are exposed; use `options`.
- **`initiate_one_time_fund_request`, `initiate_recurring_fund_request`**: `description` appears only in examples, so it is optional. `type` defaults to `"onetime"` and `"recurring"` and is not validated.
- **`initiate_recurring_fund_request`**: the page types `schedule` as string while describing an object. The SDK takes a required mapping. The `start_date`/`end_date` format is not stated (examples show both date-only and ISO datetime); strings are passed through.
- **`link`**: the `fund_request` sub-fields appear only in the example. The SDK accepts a free-form mapping. `fund_beneficiary` is a required mapping (`name`, `nip_code`, `account_number`) and is not validated.
