"""Framework-free webhook handler.

Mono sends the webhook secret you configured in the dashboard, unchanged, in the
``mono-webhook-secret`` header. ``handle_webhook`` takes the raw request body and the
request headers and returns ``(status_code, message)``; wire it into any web framework.

Run with:  MONO_WEBHOOK_SECRET=my-secret python examples/webhook_handler.py
"""

from __future__ import annotations

import os
from collections.abc import Mapping

from mono import Webhook, WebhookVerificationError


def handle_webhook(secret: str, body: bytes, headers: Mapping[str, str]) -> tuple[int, str]:
    """Verify and process one webhook delivery."""
    try:
        event = Webhook(secret).parse(body, headers)
    except WebhookVerificationError as exc:
        return 401, str(exc)

    if event.event == "mono.events.account_income":
        print("income data for", event.data)
    else:
        print("unhandled event:", event.event)
    return 200, "ok"


def main() -> None:
    secret = os.environ.get("MONO_WEBHOOK_SECRET", "my-webhook-secret")
    body = b'{"event": "mono.events.account_income", "data": {"id": "acc_xxxxxxxx"}}'

    print(handle_webhook(secret, body, {"mono-webhook-secret": secret}))
    print(handle_webhook(secret, body, {"mono-webhook-secret": "wrong"}))


if __name__ == "__main__":
    main()
