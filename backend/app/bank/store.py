"""The user's financial data (balances, savings buckets, mandates, income) with JSON (de)serialisation."""
from __future__ import annotations

import copy
import math
import uuid
from dataclasses import asdict
from datetime import date, timedelta

from .models import Account, Inflow, Mandate


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


def _roll(day: date, interval_days: int, today: date) -> date:
    """Move a recurring date forward to its next occurrence on or after today."""
    if interval_days <= 0 or day >= today:
        return day
    steps = math.ceil((today - day).days / interval_days)
    return day + timedelta(days=steps * interval_days)


class BankStore:
    def __init__(self, today: date | None = None) -> None:
        self.today = today or date.today()
        self.configured = False   # becomes True once the user has entered their checking account
        self.checking: Account = Account("chk", "Checking account", 0)
        self.buckets: dict[str, Account] = {}
        self.mandates: dict[str, Mandate] = {}
        self.inflows: list[Inflow] = []
        self.dismissed: set[str] = set()
        self.moved_today: int = 0
        self.moved_date: date = self.today

    # --- lookups -----------------------------------------------------------------
    def internal_ids(self) -> set[str]:
        """Only user-owned accounts exist in this set. Anything else is 'external'."""
        return {self.checking.id, *self.buckets.keys()}

    def account(self, account_id: str) -> Account | None:
        if account_id == self.checking.id:
            return self.checking
        return self.buckets.get(account_id)

    def clone(self) -> "BankStore":
        """Deep copy used for what-if simulations (never touches live state)."""
        return copy.deepcopy(self)

    # --- housekeeping --------------------------------------------------------------
    def refresh(self, today: date | None = None) -> None:
        """Use the real date: roll recurring dates forward and reset the daily transfer counter."""
        self.today = today or date.today()
        if self.moved_date != self.today:
            self.moved_today = 0
            self.moved_date = self.today
        for m in self.mandates.values():
            m.next_debit = _roll(m.next_debit, m.interval_days, self.today)
        for i in self.inflows:
            i.next_date = _roll(i.next_date, i.interval_days, self.today)

    def clear_dismissed(self) -> None:
        self.dismissed.clear()

    # --- persistence ---------------------------------------------------------------
    def to_dict(self) -> dict:
        return {
            "configured": self.configured,
            "checking": asdict(self.checking),
            "buckets": [asdict(b) for b in self.buckets.values()],
            "mandates": [{**asdict(m), "next_debit": m.next_debit.isoformat()} for m in self.mandates.values()],
            "inflows": [{**asdict(i), "next_date": i.next_date.isoformat()} for i in self.inflows],
            "dismissed": sorted(self.dismissed),
            "moved_today": self.moved_today,
            "moved_date": self.moved_date.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: dict) -> "BankStore":
        store = cls()
        store.configured = bool(data.get("configured"))
        if data.get("checking"):
            store.checking = Account(**data["checking"])
        store.buckets = {b["id"]: Account(**b) for b in data.get("buckets", [])}
        store.mandates = {
            m["id"]: Mandate(**{**m, "next_debit": date.fromisoformat(m["next_debit"])})
            for m in data.get("mandates", [])
        }
        store.inflows = [Inflow(**{**i, "next_date": date.fromisoformat(i["next_date"])}) for i in data.get("inflows", [])]
        store.dismissed = set(data.get("dismissed", []))
        store.moved_today = int(data.get("moved_today", 0))
        if data.get("moved_date"):
            store.moved_date = date.fromisoformat(data["moved_date"])
        return store
