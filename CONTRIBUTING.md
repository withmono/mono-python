# Contributing

## Setup

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Python 3.9 is the minimum supported version. Do not use syntax or typing features that need a newer one.

## Checks

Run all of these before opening a pull request; CI runs the same commands on Python 3.9 to 3.13.

```sh
ruff check .
ruff format --check .
mypy mono
pytest -q
```

Use `ruff format .` to fix formatting. The test suite uses `httpx.MockTransport`; it needs no network and no credentials.

## Adding an endpoint

1. Put the method on the resource class that matches the API reference section (`mono/resources/...`).
2. Write exactly one method per documented operation. Name it after the operation in snake case (for example "Create a Mandate" becomes `create_a_mandate`).
3. Keep wire names. Body and query parameters keep the API's own names, even when they shadow builtins (`type`, `id`, `format`).
4. Make all parameters keyword-only, except path identifiers, which come first and positional. Put `options: Optional[RequestOptions] = None` last.
5. Build the request through `self._request(...)`. Use `clean(...)` to drop `None` values and `path(...)` to quote path segments.
6. Write a docstring with the operation name, the `METHOD /path` line, the docs URL, and a note for each non-obvious parameter.
7. Add a mocked test under `tests/resources/` that asserts the HTTP method, the path, the query and the JSON body (and relevant headers).
8. If the documentation is ambiguous, contradictory or missing a page, choose the least surprising behaviour and record it in [docs/api-assumptions.md](docs/api-assumptions.md): the operation, what the docs leave unclear, and what the SDK does.
9. Update the operation counts in the README resource table and add a line to [CHANGELOG.md](CHANGELOG.md).

Methods must work for both `Mono` and `AsyncMono`; do not add `async def` or blocking calls in resource modules. Resource methods are plain `def` returning the transport's result.

## Secrets

Never commit secret keys, webhook secrets, account IDs or customer data, including in tests, examples and fixtures. Use placeholders such as `test_sk_xxxxxxxx`. Read real keys from the environment (`MONO_SEC_KEY`). If a key is exposed, rotate it in the Mono dashboard.
