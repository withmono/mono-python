# mono-python

The official Python SDK for the [Mono API](https://docs.mono.co). It provides a synchronous client (`Mono`) and an asynchronous client (`AsyncMono`) with identical resource trees, built on [httpx](https://www.python-httpx.org/).

- Distribution name: `mono-python`. Import name: `mono`.
- Python 3.9 or later. The runtime dependencies are `httpx` and `anyio` (which `httpx` already installs).
- One method per documented API operation, named after the operation, with the API's own parameter names.
- Typed (`py.typed`). Every method returns a `MonoResponse`; non-2xx responses raise typed exceptions.

## Install

```sh
pip install -U mono-python
```

## Quick start

Create a secret key in the Mono dashboard and export it:

```sh
export MONO_SEC_KEY="test_sk_xxxxxxxx"
```

Synchronous:

```python
from mono import Mono

with Mono() as client:  # reads MONO_SEC_KEY
    response = client.misc.bank_coverage(country="ng")
    print(response.status, response.data)
```

Asynchronous:

```python
import asyncio

from mono import AsyncMono


async def main() -> None:
    async with AsyncMono() as client:  # reads MONO_SEC_KEY
        response = await client.misc.bank_coverage(country="ng")
        print(response.status, response.data)


asyncio.run(main())
```

On `AsyncMono`, every resource method returns an awaitable. Method names and arguments are the same as on `Mono`.

## Authentication and configuration

The secret key is sent in the `mono-sec-key` header. Pass it to the constructor, or set `MONO_SEC_KEY` in the environment. If neither is set, `MissingSecretKeyError` is raised.

Sandbox and live use the same host (`https://api.withmono.com`). The key decides which environment a request runs in, so switching environments means switching keys.

```python
import httpx

from mono import Mono

client = Mono(
    "test_sk_xxxxxxxx",  # or omit and set MONO_SEC_KEY
    base_url="https://api.withmono.com",  # default; override for a proxy or mock server
    timeout=30.0,  # seconds, or an httpx.Timeout. Default 30
    max_retries=2,  # default 0 (no retries)
    default_headers={"x-trace-id": "abc123"},
)
```

| Argument | Default | Notes |
| --- | --- | --- |
| `secret_key` | `MONO_SEC_KEY` | First positional argument. |
| `base_url` | `https://api.withmono.com` | Trailing slashes are removed. |
| `timeout` | `30.0` | A float (seconds) or an `httpx.Timeout`. With your own `http_client`, see [Injecting an httpx client](#injecting-an-httpx-client). |
| `max_retries` | `0` | See [Retries](#retries). |
| `http_client` | created internally | An `httpx.Client` (`Mono`) or `httpx.AsyncClient` (`AsyncMono`). |
| `default_headers` | none | Sent on every request. |

### Injecting an httpx client

Pass your own `httpx.Client` to control proxies, TLS, connection limits or transports. The SDK does not close a client it did not create.

```python
import httpx

from mono import Mono

http_client = httpx.Client(proxy="http://proxy.internal:3128", verify=True)
client = Mono("test_sk_xxxxxxxx", http_client=http_client)
```

Use `httpx.AsyncClient` with `AsyncMono`.

When you inject a client and do not pass `timeout`, the SDK sets no timeout of its own, so the timeout configured on your client applies. An explicit `timeout=` on `Mono` always wins, and `options={"timeout": ...}` overrides both for one call.

Redirects are never followed, even if your client sets `follow_redirects=True`: a 3xx response raises `APIStatusError`, so the secret key is not sent to another host.

### Closing the client

`Mono` supports `with` and `.close()`. `AsyncMono` supports `async with` and `await .aclose()`.

### Retries

Retries are off by default. With `max_retries=N`, only `GET` requests are retried, up to `N` more times, on connection errors and on HTTP 429, 502, 503 and 504. The delay honours a `Retry-After` header (capped at 60 seconds) and otherwise backs off exponentially from 0.5 seconds up to 8 seconds. `POST`, `PATCH`, `PUT` and `DELETE` are never retried, because repeating them could duplicate a payment or other side effect. Two `GET` operations that start an asynchronous job, `connect.enrichment.statement_insights` and `connect.accounts.income`, are never retried either.

## The response object

Every successful call returns a frozen `MonoResponse`:

| Attribute | Description |
| --- | --- |
| `status_code` | HTTP status code. |
| `headers` | Response headers. |
| `raw` | The decoded JSON body, or `None` if the body is empty or not JSON. |
| `content` | The untouched body as `bytes`. Use this for PDFs. |
| `text` | `content` decoded as UTF-8. |
| `status`, `message`, `timestamp` | The Mono envelope fields (strings), or `None`. |
| `data`, `meta` | The envelope's `data` and `meta` values, or `None`. |

`response["key"]` reads from `raw` and `response.get("key", default)` does the same without raising. The convenience properties return `None` instead of raising when the body is not an object or a field is missing, so check `raw` for responses that are not in the standard envelope.

```python
response = client.customers.retrieve_a_customer("cus_xxxxxxxx")
print(response.status_code, response.status, response.data)
```

## Error handling

Any non-2xx response raises a subclass of `APIStatusError`. All SDK errors derive from `MonoError`.

```text
MonoError
├── MissingSecretKeyError
├── WebhookVerificationError
├── APIConnectionError
│   └── APITimeoutError
└── APIStatusError            .status_code .message .body .headers .response
    ├── ValidationError       400 or 422
    │   ├── BadRequestError           400
    │   └── UnprocessableEntityError  422
    ├── AuthenticationError   401
    ├── PermissionDeniedError 403
    ├── NotFoundError         404
    ├── ConflictError         409
    ├── RateLimitError        429
    └── InternalServerError   5xx
```

Other 4xx statuses raise `APIStatusError` itself. `error.message` comes from the response's `message` field (or `HTTP <status>`), `error.body` is the decoded JSON body (or the text), and `error.response` is the `MonoResponse`. The secret key is redacted from error messages.

```python
from mono import (
    APIConnectionError,
    APIStatusError,
    AuthenticationError,
    Mono,
    NotFoundError,
    RateLimitError,
)

client = Mono("test_sk_xxxxxxxx")

try:
    client.customers.retrieve_a_customer("cus_xxxxxxxx")
except NotFoundError:
    print("no such customer")
except AuthenticationError:
    print("check your secret key")
except RateLimitError as exc:
    print("slow down", exc.headers.get("retry-after"))
except APIStatusError as exc:
    print(exc.status_code, exc.message, exc.body)
except APIConnectionError as exc:  # includes APITimeoutError
    print("network problem", exc)
```

## Per-request options

Every method accepts a keyword-only `options` argument (a `RequestOptions` dict) as its last parameter:

| Key | Effect |
| --- | --- |
| `headers` | Merged over the default and per-method headers. |
| `query` | Merged over the method's query parameters. A value of `None` removes that parameter. |
| `body` | Merged (top level) over the method's JSON body. Values are sent as given, so `None` becomes JSON `null`. |
| `timeout` | Timeout in seconds for this call only. |

Method arguments left as `None` are omitted from the request. Objects you pass (`customer`, `meta`, `split` and so on) are sent verbatim: a `None` inside them is sent as `null`, not dropped.

This is also how you pass parameters the API accepts but the SDK does not expose, such as `page` on a few list operations:

```python
response = client.connect.accounts.get_customer_accounts(
    options={"query": {"page": 2}, "timeout": 10.0},
)
```

For an endpoint the SDK does not cover at all, use `client.request(method, path, query=..., body=..., headers=...)`.

## Realtime data

The Connect operations that support real time data take `realtime=True`, which sends the `x-realtime: true` header: `connect.accounts.account_details`, `connect.accounts.account_balance`, `connect.transactions.transactions` and `connect.statements.statements`.

```python
response = client.connect.accounts.account_balance("acc_xxxxxxxx", realtime=True)
```

## Resources

Method names follow the operation names in the Mono API reference, in snake case. Open a resource class in your editor or run `help(client.direct_debit)` for the full list, signatures and the endpoint each method calls.

| Attribute path | Covers | Operations |
| --- | --- | --- |
| `client.customers` | Create, retrieve, list, update and delete customers; customer transactions and linked accounts | 8 |
| `client.connect.auth` | Token exchange, initiate account linking, account reauthorisation | 3 |
| `client.connect.accounts` | Account details, identity, balance, income, credit worthiness, unlink | 8 |
| `client.connect.transactions` | Transactions, credits, debits | 3 |
| `client.connect.statements` | Bank statements (JSON or PDF job), poll PDF status | 2 |
| `client.connect.enrichment` | Transaction categorisation and metadata, statement insights, jobs and records | 10 |
| `client.connect.investments` | Assets, earnings, liabilities | 3 |
| `client.connect.partners` | Partner API sessions, login, commit, reauth, sandbox credentials | 6 |
| `client.payments` | One-time payments (DirectPay): initiate, verify, list | 3 |
| `client.direct_debit` | Mandates, balance inquiry, debits | 16 |
| `client.disburse` | Source accounts, disbursements, distributions | 14 |
| `client.money_operations` | Payouts, payout transactions, sub-accounts | 5 |
| `client.lookup` | Account number, house address, NIN, bank lists and related lookups | 10 |
| `client.lookup.bvn` | BVN lookup (initiate, verify OTP, fetch details) | 4, including 1 undocumented direct route |
| `client.lookup.cac` | CAC company search, profile, officers, status report | 9 |
| `client.lookup.phone` | Phone number NIN lookup | 3 |
| `client.lookup.watchlist` | Screening, monitoring, reports, audit log | 7 |
| `client.prove` | Prove: customer verification sessions and shared details | 6 |
| `client.telco` | Telco data: login, OTP, token exchange, balances, transactions | 7 |
| `client.whatsapp_payments` | WhatsApp payments (Owo): users, beneficiaries, fund requests | 11 |
| `client.misc` | Bank coverage, name enquiry | 2 |

Request and response shapes that the API reference leaves unclear are listed in [docs/api-assumptions.md](docs/api-assumptions.md), together with what the SDK does in each case.

## Examples

The snippets below use placeholder keys, IDs and codes. Amounts are in kobo.

### Link an account, exchange the token, read account details

```python
from mono import Mono

client = Mono("test_sk_xxxxxxxx")

session = client.connect.auth.initiate_account_linking(
    customer={"name": "Samuel Olamide", "email": "samuel@example.com"},
    scope="auth",
    redirect_url="https://example.com/mono/callback",
    meta={"ref": "link-0123456789"},
)
print(session.data)  # includes the link to send the customer to

# After the customer finishes Mono Connect you receive a code.
auth = client.connect.auth.exchange_token(code="code_xxxxxxxx")
account_id = auth.data["id"]

details = client.connect.accounts.account_details(account_id, realtime=True)
print(details.data)
```

### Transactions with filters

```python
transactions = client.connect.transactions.transactions(
    "acc_xxxxxxxx",
    start="01-10-2020",
    end="07-10-2020",
    type="debit",
    narration="uber",
    paginate=False,
)
print(transactions.data)
```

`start` and `end` must be supplied together. Booleans are sent as `true` and `false`.

### Initiate a one-time payment

```python
payment = client.payments.initiate_onetime_payment(
    amount=20000,
    description="Order 1042",
    reference="order-1042-abc",
    customer={"name": "Samuel Olamide", "email": "samuel@example.com"},
    redirect_url="https://example.com/payment/done",
    meta={"order_id": "1042"},
)
print(payment.data)

status = client.payments.verify_payment_status("order-1042-abc")
print(status.data)
```

### Create a mandate and debit it

```python
mandate = client.direct_debit.create_a_mandate(
    customer="cus_xxxxxxxx",
    mandate_type="emandate",
    debit_type="variable",
    amount=500000,
    reference="mandate-0001-abc",
    description="Monthly subscription",
    start_date="2026-12-15",
    end_date="2027-12-15",
    account_number="0123456789",
    bank_code="000",
)
mandate_id = mandate.data["id"]  # the mandate id from the response

# The customer must approve the mandate before it can be debited.
debit = client.direct_debit.debit_account(
    mandate_id,
    amount=100000,
    reference="debit-0001-abc",
    narration="December subscription",
)
print(debit.data)
```

Check the mandate's status with `retrieve_a_mandate(mandate_id)` first. A successful debit response can still be pending; the final result arrives by webhook. Request-creating calls are never retried automatically.

### BVN lookup with a session

```python
initiated = client.lookup.bvn.initiate_bvn_lookup(bvn="22222222222", scope="identity")
session_id = initiated.data["session_id"]

client.lookup.bvn.verify_bvn_otp(session_id=session_id, method="phone")

# The customer receives an OTP.
identity = client.lookup.bvn.fetch_bvn_details(session_id=session_id, otp="123456")
print(identity.data)
```

### Download a PDF report

Some operations return a PDF instead of JSON. The bytes are in `response.content`, and `response.raw` is `None`.

```python
report = client.lookup.cac.cac_status_report("company_xxxxxxxx")

with open("status-report.pdf", "wb") as handle:
    handle.write(report.content)
```

`client.lookup.watchlist.get_screening_report(screening_id)` works the same way. Bank statements with `output="PDF"` are different: they return a job object, so poll it with `connect.statements.poll_pdf_status(account_id, job_id)` and download the file from the returned `data.path`.

## Webhooks

Mono sends the secret you set in the dashboard, unchanged, in the `mono-webhook-secret` header. `Webhook(secret).parse(body, headers)` checks the header (constant-time comparison) and returns a `WebhookEvent` with `event`, `data` and `raw`. It raises `WebhookVerificationError` if the header is missing or wrong, or the body is not valid JSON. Pass the raw request body and a mapping of headers (header names are matched case-insensitively).

```python
from mono import Webhook, WebhookVerificationError

webhook = Webhook("my-webhook-secret")


def handle(body: bytes, headers: dict) -> int:
    try:
        event = webhook.parse(body, headers)
    except WebhookVerificationError:
        return 401
    if event.event == "mono.events.account_income":
        print(event.data)
    return 200
```

`webhook.verify(headers)` returns a boolean without parsing. See [examples/webhook_handler.py](examples/webhook_handler.py).

## Development

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

ruff check .
ruff format --check .
mypy mono
pytest -q
```

Tests use `httpx.MockTransport` and need no network or credentials. See [CONTRIBUTING.md](CONTRIBUTING.md) before adding endpoints, and [CHANGELOG.md](CHANGELOG.md) for release notes.

## Licence

Copyright (c) 2026 Mono. All rights reserved. See `LICENSE`.
