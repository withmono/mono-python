"""Resource groups, one module per section of the Mono API reference."""

from ._base import Resource
from .connect import Connect
from .customers import Customers
from .direct_debit import DirectDebit
from .disburse import Disburse
from .lookup import Lookup
from .misc import Misc
from .money_operations import MoneyOperations
from .payments import Payments
from .prove import Prove
from .telco import Telco
from .whatsapp_payments import WhatsAppPayments

__all__ = [
    "Connect",
    "Customers",
    "DirectDebit",
    "Disburse",
    "Lookup",
    "Misc",
    "MoneyOperations",
    "Payments",
    "Prove",
    "Resource",
    "Telco",
    "WhatsAppPayments",
]
