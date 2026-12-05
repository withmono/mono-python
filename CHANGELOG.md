# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] - 2026-12-05

Initial release.

### Added

- `Mono` (sync) and `AsyncMono` (async) clients with identical resource trees, built on `httpx`.
- One method per documented Mono API operation across `customers`, `connect` (`auth`, `accounts`, `transactions`, `statements`, `enrichment`, `investments`, `partners`), `payments`, `direct_debit`, `disburse`, `money_operations`, `lookup` (`bvn`, `cac`, `phone`, `watchlist`), `prove`, `telco`, `whatsapp_payments` and `misc`.
- `MonoResponse` return type exposing `status_code`, `headers`, `raw`, `content`, `text`, `status`, `message`, `timestamp`, `data` and `meta`. Binary (PDF) responses are available through `content`.
- Typed exception hierarchy rooted at `MonoError`, with one class per common HTTP status. Non-2xx responses raise.
- Per-request `options` (`headers`, `query`, `body`, `timeout`) on every method, and a `client.request()` escape hatch.
- `realtime=True` on the Connect operations that support the `x-realtime` header.
- Opt-in `max_retries`, applied to `GET` requests only (and never to the job-starting `statement_insights` and `income`). Mutating requests are never retried. Redirects are not followed.
- `Webhook` and `WebhookEvent` for verifying and parsing webhooks through the `mono-webhook-secret` header.
- Secret key from the constructor or the `MONO_SEC_KEY` environment variable; custom `base_url`, `timeout`, `http_client` and `default_headers`. An injected `http_client` keeps its own timeout unless `timeout` is passed.
- Type information (`py.typed`), a mocked test suite, `docs/api-assumptions.md`, examples and a CI workflow.
- Requires Python 3.9 or later; the runtime dependencies are `httpx` and `anyio`.

[0.1.0]: https://github.com/withmono/mono-python/releases/tag/v0.1.0
