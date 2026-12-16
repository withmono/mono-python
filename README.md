# mono-python

The official Python SDK for the [Mono API](https://docs.mono.co), maintained by Mono. Use it to link bank accounts, take payments, set up direct debit and look up customer identity. It comes in two forms: `Mono` for normal code and `AsyncMono` for `asyncio`. Both are built on [httpx](https://www.python-httpx.org/).

- Install it as `mono-python`, import it as `mono`.
- Needs Python 3.9 or later. The only dependencies are `httpx` and `anyio`.
- There is one method for each documented API operation. Methods use the API's own parameter names.
- The package is typed (`py.typed`).

## Install

```sh
pip install -U mono-python
```

## Quick start

Create a secret key in the Mono dashboard and put it in your environment:

```sh
export MONO_SEC_KEY="test_sk_xxxxxxxx"
```

Then make a call:

```python
from mono import Mono

with Mono() as client:  # reads MONO_SEC_KEY
    response = client.misc.bank_coverage(country="ng")
    print(response.status, response.data)
```

The `with` block closes the client when you are done. Every call returns a [`MonoResponse`](#reading-responses), or raises an [error](#errors).

## Authentication

The SDK sends your secret key in the `mono-sec-key` header. Pass the key to the constructor, or set `MONO_SEC_KEY`. If neither is set, `MissingSecretKeyError` is raised.

Sandbox and live use the same host, `https://api.withmono.com`. The key decides which one a request goes to, so to switch environments, switch keys.

```python
from mono import Mono

client = Mono("test_sk_xxxxxxxx")
```

## Client options

All options except the key are keyword-only.

```python
from mono import Mono

client = Mono(
    "test_sk_xxxxxxxx",
    base_url="https://api.withmono.com",
    timeout=30.0,
    max_retries=2,
    default_headers={"x-trace-id": "abc123"},
)
```

| Argument          | Default                    | Notes                                                                                                                     |
| ----------------- | -------------------------- | ------------------------------------------------------------------------------------------------------------------------- |
| `secret_key`      | `MONO_SEC_KEY`             | First positional argument.                                                                                                |
| `base_url`        | `https://api.withmono.com` | Change it for a proxy or a mock server. Trailing slashes are removed.                                                     |
| `timeout`         | `30.0`                     | Seconds, or an `httpx.Timeout`. See [Timeouts](#timeouts).                                                                |
| `max_retries`     | `0`                        | See [Retries](#retries).                                                                                                  |
| `http_client`     | created for you            | An `httpx.Client` (for `Mono`) or `httpx.AsyncClient` (for `AsyncMono`). See [Using your own httpx client](#using-your-own-httpx-client). |
| `default_headers` | none                       | Sent on every request.                                                                                                    |

## Making calls

Methods are grouped by product. For example, `client.customers`, `client.payments` and `client.connect.accounts`. The method names follow the operation names in the Mono API reference, in snake case. The full list is in [Resources](#resources).

Required parameters come first. Everything else is a keyword argument. If you leave an optional argument out, it is not sent.

```python
payment = client.payments.initiate_onetime_payment(
    amount=20000,
    description="Order INV202600417",
    reference="INV202600417",
    customer={"name": "Adaeze Okafor", "email": "adaeze@example.com"},
    redirect_url="https://example.com/payment/done",
)

status = client.payments.verify_payment_status("INV202600417")
print(status.data)
```

Amounts are in kobo, so `20000` is 200 naira. The SDK never converts amounts for you.

Objects you pass in, such as `customer` or `meta`, are sent exactly as you give them. A `None` inside one is sent as `null`.

### Realtime data

Four Connect methods take `realtime=True`, which sends the `x-realtime: true` header. They are `connect.accounts.account_details`, `connect.accounts.account_balance`, `connect.transactions.transactions` and `connect.statements.statements`.

```python
response = client.connect.accounts.account_balance("acc_xxxxxxxx", realtime=True)
```

### Per-call options

Every method takes a keyword-only `options` argument as its last parameter. It is a dict with these keys:

| Key       | What it does                                                                             |
| --------- | ---------------------------------------------------------------------------------------- |
| `headers` | Merged over the default headers and the method's own headers.                            |
| `query`   | Merged over the method's query parameters. A value of `None` removes that parameter.     |
| `body`    | Merged over the top level of the method's JSON body. A `None` value is sent as `null`.   |
| `timeout` | Timeout in seconds for this call only.                                                   |

Use `options` to send a parameter the API accepts but the SDK does not list. For example, `page` on `get_customer_accounts`:

```python
response = client.connect.accounts.get_customer_accounts(
    options={"query": {"page": 2}, "timeout": 10.0},
)
```

If the SDK has no method for an endpoint, use `client.request`:

```python
response = client.request("GET", "/v2/accounts", query={"page": 2})
```

## Reading responses

A successful call returns a `MonoResponse`. It is frozen, so you cannot change it.

| Attribute                        | Description                                                        |
| -------------------------------- | ------------------------------------------------------------------ |
| `status_code`                    | The HTTP status code.                                              |
| `headers`                        | The response headers.                                              |
| `raw`                            | The decoded JSON body, or `None` if the body is empty or not JSON. |
| `content`                        | The body exactly as received, as `bytes`. Use this for PDFs.       |
| `text`                           | `content` decoded as UTF-8.                                        |
| `status`, `message`, `timestamp` | The Mono envelope fields as strings, or `None`.                    |
| `data`, `meta`                   | The envelope's `data` and `meta` values, or `None`.                |

`response["key"]` reads from `raw` and raises if the key is missing. `response.get("key", default)` does the same without raising.

The envelope properties return `None` when a field is missing or the body is not a JSON object. If a response does not follow the standard envelope, read `raw` instead.

```python
response = client.customers.retrieve_a_customer("cus_xxxxxxxx")
print(response.status_code, response.status, response.data)
```

### Downloading a PDF

Some operations return a PDF instead of JSON. The bytes are in `response.content`, and `response.raw` is `None`.

```python
report = client.lookup.cac.cac_status_report("company_xxxxxxxx")

with open("status-report.pdf", "wb") as handle:
    handle.write(report.content)
```

`client.lookup.watchlist.get_screening_report(screening_id)` works the same way.

Bank statements are different. With `output="PDF"`, `connect.statements.statements` returns a job object. Poll it with `connect.statements.poll_pdf_status(account_id, job_id)` and download the file from the `data.path` it returns.

## Errors

Any non-2xx response raises an error. Network failures and timeouts raise one too. These errors all derive from `MonoError`.

A call that leaves out a field its other arguments require, such as a fixed mandate without `frequency`, raises Python's built-in `ValueError` before any request is sent. `except MonoError` does not catch it.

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

Put the specific classes before the general ones. `APIStatusError` catches every HTTP error, so it must come after the specific ones.

| Error                      | Raised when                                                       |
| -------------------------- | ----------------------------------------------------------------- |
| `MissingSecretKeyError`    | No key was passed and `MONO_SEC_KEY` is not set.                  |
| `APIConnectionError`       | No HTTP response came back (network failure).                     |
| `APITimeoutError`          | The request timed out. A subclass of `APIConnectionError`.        |
| `APIStatusError`           | The API answered with a non-2xx status. Base class for the rows below. Also raised for 4xx codes not listed. |
| `ValidationError`          | The status was 400 or 422. Base class for the next two.           |
| `BadRequestError`          | 400.                                                              |
| `UnprocessableEntityError` | 422.                                                              |
| `AuthenticationError`      | 401.                                                              |
| `PermissionDeniedError`    | 403.                                                              |
| `NotFoundError`            | 404.                                                              |
| `ConflictError`            | 409.                                                              |
| `RateLimitError`           | 429.                                                              |
| `InternalServerError`      | Any 5xx.                                                          |
| `WebhookVerificationError` | A [webhook](#webhooks) failed verification or was not valid JSON. |

An `APIStatusError` has these attributes:

| Attribute     | Value                                                                    |
| ------------- | ------------------------------------------------------------------------ |
| `status_code` | The HTTP status code.                                                    |
| `message`     | The response's `message` field, or `HTTP <status>` if there is none.     |
| `body`        | The decoded JSON body, or the body text if it was not JSON.              |
| `headers`     | The response headers.                                                    |
| `response`    | The full `MonoResponse`.                                                 |

An `APIConnectionError` has `cause_type`, the class name of the underlying httpx error, such as `"ConnectError"`.

The secret key is removed from error messages. The original httpx exception is not chained, because its text can contain the key.

## Retries and timeouts

### Retries

Retries are off by default. Set `max_retries=N` to allow up to `N` extra attempts.

Only `GET` requests are retried. They are retried on connection errors and on HTTP 429, 502, 503 and 504. The wait honours a `Retry-After` header, capped at 60 seconds. Without one, it backs off exponentially from 0.5 seconds up to 8 seconds.

`POST`, `PATCH`, `PUT` and `DELETE` are never retried, because repeating them could create a duplicate payment or other side effect. Two `GET` operations that start a job, `connect.enrichment.statement_insights` and `connect.accounts.income`, are never retried either.

### Timeouts

The default timeout is 30 seconds. Set `timeout=` on the client to change it for every call, or use `options={"timeout": ...}` to change it for one call. An explicit `timeout=None` turns timeouts off.

```python
client = Mono("test_sk_xxxxxxxx", timeout=10.0)

response = client.connect.accounts.account_details(
    "acc_xxxxxxxx",
    options={"timeout": 60.0},
)
```

## Using your own httpx client

Pass your own `httpx.Client` to control proxies, TLS, connection limits or transports. The SDK does not close a client it did not create, so you close it yourself.

```python
import httpx

from mono import Mono

http_client = httpx.Client(proxy="http://proxy.internal:3128", verify=True)
client = Mono("test_sk_xxxxxxxx", http_client=http_client)
```

Use `httpx.AsyncClient` with `AsyncMono`.

If you pass your own client and leave out `timeout`, the SDK sets no timeout of its own and your client's timeout applies. An explicit `timeout=` on `Mono` wins over it, and `options={"timeout": ...}` wins over both.

The SDK never follows redirects, even if your client is set to. A 3xx response raises `APIStatusError`, so your secret key is not sent to another host.

## Async

`AsyncMono` has the same resources, method names and arguments as `Mono`. Every method returns an awaitable. Use `async with` to close it, or `await client.aclose()`.

```python
import asyncio

from mono import AsyncMono


async def main() -> None:
    async with AsyncMono() as client:  # reads MONO_SEC_KEY
        response = await client.misc.bank_coverage(country="ng")
        print(response.status, response.data)


asyncio.run(main())
```

Independent calls can run at the same time:

```python
import asyncio

from mono import AsyncMono


async def main() -> None:
    async with AsyncMono() as client:
        details, balance = await asyncio.gather(
            client.connect.accounts.account_details("acc_xxxxxxxx"),
            client.connect.accounts.account_balance("acc_xxxxxxxx"),
        )
        print(details.data, balance.data)


asyncio.run(main())
```

## Webhooks

Mono sends the secret you set in the dashboard, unchanged, in the `mono-webhook-secret` header. `Webhook(secret).parse(body, headers)` checks that header and returns a `WebhookEvent` with `event`, `data` and `raw`.

Pass the raw request body and the request headers. Header names are matched without regard to case. `parse` raises `WebhookVerificationError` if the header is missing or wrong, or if the body is not valid JSON.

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

To check the header without parsing the body, call `webhook.verify(headers)`. It returns `True` or `False`.

A complete handler is in [examples/webhook_handler.py](https://github.com/withmono/mono-python/blob/main/examples/webhook_handler.py).

## Examples

These use placeholder keys, IDs and codes. Amounts are in kobo. More runnable scripts are in the [examples](https://github.com/withmono/mono-python/tree/main/examples) folder.

### Link an account and read its details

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

# After the customer finishes Mono Connect, you receive a code.
auth = client.connect.auth.exchange_token(code="code_xxxxxxxx")
account_id = auth.data["id"]

details = client.connect.accounts.account_details(account_id, realtime=True)
print(details.data)
```

### List transactions with filters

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

`start` needs `end`: without it the call raises `ValueError` and sends nothing. Booleans are sent as `true` and `false`.

### Create a mandate and debit it

```python
mandate = client.direct_debit.create_a_mandate(
    customer="cus_xxxxxxxx",
    mandate_type="emandate",
    debit_type="variable",
    amount=500000,
    reference="MND202600031",
    description="Monthly subscription",
    start_date="2026-12-15",
    end_date="2027-12-15",
    account_number="0123456789",
    bank_code="000",
)
mandate_id = mandate.data["id"]

# The customer must approve the mandate before it can be debited.
debit = client.direct_debit.debit_account(
    mandate_id,
    amount=100000,
    reference="DBT202600118",
    narration="December subscription",
)
print(debit.data)
```

Check the mandate's status with `retrieve_a_mandate(mandate_id)` before you debit. A successful debit response can still be pending. The final result arrives by webhook.

### Look up a BVN

```python
initiated = client.lookup.bvn.initiate_bvn_lookup(bvn="22222222222", scope="identity")
session_id = initiated.data["session_id"]

# The ways this customer can receive the OTP, e.g. phone, alternate_phone or email.
for option in initiated.data["methods"]:
    print(option["method"], option["hint"])

# Send the OTP by one of them. "phone", "phone_1" and "alternate_phone" also need phone_number.
client.lookup.bvn.verify_bvn_otp(
    session_id=session_id,
    method="phone",
    phone_number="08012345678",
)

# The customer receives an OTP.
identity = client.lookup.bvn.fetch_bvn_details(session_id=session_id, otp="123456")
print(identity.data)
```

## Resources

Open a resource class in your editor, or run `help(client.direct_debit)`, to see every method, its parameters and the endpoint it calls.

| Attribute path                | What it covers                                                                | Operations                         |
| ----------------------------- | ----------------------------------------------------------------------------- | ---------------------------------- |
| `client.customers`            | Create, retrieve, list, update and delete customers; their transactions and linked accounts | 8                    |
| `client.connect.auth`         | Token exchange, initiate account linking, account reauthorisation             | 3                                  |
| `client.connect.accounts`     | Account details, identity, balance, income, credit worthiness, unlink         | 8                                  |
| `client.connect.transactions` | Transactions, credits, debits                                                 | 3                                  |
| `client.connect.statements`   | Bank statements (JSON or PDF job), poll PDF status                            | 2                                  |
| `client.connect.enrichment`   | Transaction categorisation and metadata, statement insights, jobs and records | 7                                  |
| `client.connect.investments`  | Assets, earnings                                                              | 2                                  |
| `client.connect.partners`     | Partner API sessions, login, commit, reauth, sandbox credentials              | 6                                  |
| `client.payments`             | One-time payments (DirectPay): initiate, verify, list                         | 3                                  |
| `client.direct_debit`         | Mandates, balance inquiry, debits                                             | 16                                 |
| `client.disburse`             | Source accounts, disbursements, distributions                                 | 14                                 |
| `client.money_operations`     | Payouts, payout transactions, sub-accounts, refunds                           | 5                                  |
| `client.lookup`               | Account number, house address, NIN, bank lists and related lookups            | 10                                 |
| `client.lookup.bvn`           | BVN lookup: initiate, verify OTP, fetch details                               | 4, including 1 undocumented direct route |
| `client.lookup.cac`           | CAC company search, profile, officers, status report                          | 9                                  |
| `client.lookup.phone`         | Phone number NIN lookup                                                       | 3                                  |
| `client.lookup.watchlist`     | Screening, monitoring, reports, audit log                                     | 7                                  |
| `client.prove`                | Prove: customer verification sessions and shared details                      | 6                                  |
| `client.telco`                | Telco data: login, OTP, token exchange, balances, transactions                | 7                                  |
| `client.whatsapp_payments`    | WhatsApp payments (Owo): users, beneficiaries, fund requests                  | 11                                 |
| `client.misc`                 | Bank coverage                                                                 | 1                                  |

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

The tests use `httpx.MockTransport`, so they need no network and no credentials. Read [CONTRIBUTING.md](https://github.com/withmono/mono-python/blob/main/CONTRIBUTING.md) before you add an endpoint.

## Licence

Released under the MIT License. See [LICENSE](https://github.com/withmono/mono-python/blob/main/LICENSE).
