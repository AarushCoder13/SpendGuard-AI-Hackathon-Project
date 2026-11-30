"""Stage 2: deterministic 14-day cash-flow simulation. No randomness, no model: same input, same output."""
from __future__ import annotations

from datetime import date, timedelta

from ..bank.store import BankStore
from ..config import settings


def _occurs(first: date, interval_days: int, day: date) -> bool:
    if day < first:
        return False
    if interval_days <= 0:
        return day == first
    return (day - first).days % interval_days == 0


def simulate(store: BankStore, horizon_days: int | None = None) -> dict:
    horizon = horizon_days if horizon_days is not None else settings.horizon_days
    balance = store.checking.balance
    days: list[dict] = []

    for offset in range(horizon + 1):
        day = store.today + timedelta(days=offset)
        events: list[dict] = []

        # Conservative ordering: debits are applied before credits on the same day.
        for m in store.mandates.values():
            if m.status == "active" and _occurs(m.next_debit, m.interval_days, day):
                events.append({"kind": "debit", "label": m.merchant, "amount": m.amount, "mandate_id": m.id})
                balance -= m.amount
        for inflow in store.inflows:
            if _occurs(inflow.next_date, inflow.interval_days, day):
                events.append({"kind": "credit", "label": inflow.label, "amount": inflow.amount})
                balance += inflow.amount

        days.append({"date": day.isoformat(), "offset": offset, "balance": balance, "events": events})

    lowest = min(days, key=lambda d: (d["balance"], d["offset"]))
    first_short = next((d for d in days if d["balance"] < 0), None)
    shortfall = max(0, -lowest["balance"])

    return {
        "horizon_days": horizon,
        "start_balance": store.checking.balance,
        "days": days,
        "min_balance": lowest["balance"],
        "min_date": lowest["date"],
        "shortfall": shortfall,
        "first_shortfall_date": first_short["date"] if first_short else None,
        "status": "at_risk" if shortfall > 0 else "healthy",
    }


def summarize(forecast: dict) -> dict:
    """Compact before/after view used in receipts and option previews."""
    return {
        "shortfall": forecast["shortfall"],
        "min_balance": forecast["min_balance"],
        "status": forecast["status"],
    }
