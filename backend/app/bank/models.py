"""Domain objects for the bank data the user enters. Amounts are whole rupees."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date


@dataclass
class Account:
    id: str
    name: str
    balance: int
    mask: str = ""              # optional last 4 digits only, never a full account number
    kind: str = "checking"      # checking | bucket
    protect_rank: int = 0       # buckets only: higher = more important to protect


@dataclass
class Mandate:
    id: str
    merchant: str
    service: str                # optional group name; two mandates with the same service are flagged as duplicates
    category: str
    rail: str                   # e.g. "UPI AutoPay", "Utility bill"
    amount: int                 # amount of the next debit
    next_debit: date
    interval_days: int = 30     # 0 = one-time
    status: str = "active"      # active | paused
    essential: bool = False     # rent, utilities, EMIs: the agent may never pause these
    last_used_days: int | None = None
    history: list[int] = field(default_factory=list)  # amounts of previous billing cycles

    @property
    def service_label(self) -> str:
        return self.service.strip() or self.merchant

    @property
    def service_key(self) -> str:
        return re.sub(r"[^a-z0-9]", "", self.service_label.lower())


@dataclass
class Inflow:
    label: str
    amount: int
    next_date: date
    interval_days: int = 30
    id: str = ""
