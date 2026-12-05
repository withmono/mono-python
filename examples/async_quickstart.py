"""Asynchronous quick start: run several independent calls concurrently.

Run with:  MONO_SEC_KEY=test_sk_xxxxxxxx python examples/async_quickstart.py [account_id]
"""

from __future__ import annotations

import asyncio
import sys

from mono import AsyncMono, MonoError


async def main(account_id: str | None = None) -> None:
    # The key is read from MONO_SEC_KEY.
    async with AsyncMono(max_retries=2) as client:
        try:
            banks = await client.misc.bank_coverage(country="ng")
            print("bank coverage:", banks.status, banks.message)

            if account_id is None:
                print("pass an account id to read account data")
                return

            details, balance, transactions = await asyncio.gather(
                client.connect.accounts.account_details(account_id),
                client.connect.accounts.account_balance(account_id),
                client.connect.transactions.transactions(account_id, limit=10),
            )
            print("account:", details.data)
            print("balance:", balance.data)
            print("transactions:", transactions.data)
        except MonoError as exc:
            print(f"error: {exc}")
            raise SystemExit(1) from exc


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else None))
