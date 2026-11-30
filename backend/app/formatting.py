"""Small helpers for human-readable money and dates (Indian digit grouping)."""
from __future__ import annotations

from datetime import date


def inr(amount: int | float) -> str:
    """25000 -> '₹25,000', 125000 -> '₹1,25,000', -650 -> '-₹650'."""
    n = int(round(amount))
    sign = "-" if n < 0 else ""
    digits = str(abs(n))
    if len(digits) > 3:
        head, tail = digits[:-3], digits[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        digits = ",".join(parts + [tail])
    return f"{sign}₹{digits}"


def short_date(d: date | str) -> str:
    """'2026-12-01' -> '1 Dec'."""
    if isinstance(d, str):
        d = date.fromisoformat(d)
    return f"{d.day} {d.strftime('%b')}"
