"""Mono Connect (bank data) operations."""

from __future__ import annotations

from ..._transport import R, Transport
from .._base import Resource
from .accounts import Accounts
from .auth import Auth
from .enrichment import Enrichment
from .investments import Investments
from .partners import Partners
from .statements import Statements
from .transactions import Transactions

__all__ = [
    "Accounts",
    "Auth",
    "Connect",
    "Enrichment",
    "Investments",
    "Partners",
    "Statements",
    "Transactions",
]


class Connect(Resource[R]):
    """Mono Connect endpoints (https://docs.mono.co/api/bank-data)."""

    auth: Auth[R]
    accounts: Accounts[R]
    transactions: Transactions[R]
    statements: Statements[R]
    enrichment: Enrichment[R]
    investments: Investments[R]
    partners: Partners[R]

    def __init__(self, transport: Transport[R]) -> None:
        super().__init__(transport)
        self.auth = Auth(transport)
        self.accounts = Accounts(transport)
        self.transactions = Transactions(transport)
        self.statements = Statements(transport)
        self.enrichment = Enrichment(transport)
        self.investments = Investments(transport)
        self.partners = Partners(transport)
