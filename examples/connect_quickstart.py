"""Synchronous quick start: list banks, then link an account and read its data.

Run with:  MONO_SEC_KEY=test_sk_xxxxxxxx python examples/connect_quickstart.py [code]

Pass the code returned by Mono Connect as the first argument to exchange it and read
account details. Without it, the script only lists bank coverage.
"""

from __future__ import annotations

import sys

from mono import APIStatusError, Mono, MonoError


def main(code: str | None = None) -> None:
    # The key is read from MONO_SEC_KEY.
    with Mono() as client:
        try:
            banks = client.misc.bank_coverage(country="ng", scope="financial_data")
            print("bank coverage:", banks.status, banks.message)

            if code is None:
                session = client.connect.auth.initiate_account_linking(
                    customer={"name": "Samuel Olamide", "email": "samuel@example.com"},
                    scope="auth",
                    redirect_url="https://example.com/mono/callback",
                    meta={"ref": "quickstart-0123456789"},
                )
                print("send the customer to:", session.data)
                return

            auth = client.connect.auth.exchange_token(code=code)
            account_id = auth.data["id"]

            details = client.connect.accounts.account_details(account_id)
            print("account:", details.data)

            transactions = client.connect.transactions.transactions(
                account_id, start="01-10-2020", end="07-10-2020", paginate=False
            )
            print("transactions:", transactions.data)
        except APIStatusError as exc:
            print(f"API error {exc.status_code}: {exc.message}")
            raise SystemExit(1) from exc
        except MonoError as exc:
            print(f"error: {exc}")
            raise SystemExit(1) from exc


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
