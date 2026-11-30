"""BFSI guardrails. Every tool call passes through these checks before it can touch money or mandates."""
from __future__ import annotations

from ..bank.models import Mandate
from ..bank.store import BankStore
from ..config import settings
from ..formatting import inr

POLICY = [
    {
        "title": "Explicit consent gate",
        "text": "The agent never moves money or pauses a mandate without your approval of the exact amount, destination and merchant.",
    },
    {
        "title": "Scoped tool permissions",
        "text": "Transfers work only between your own accounts and savings buckets. External and peer-to-peer transfers are disabled by design.",
    },
    {
        "title": "Strict transaction caps",
        "text": f"At most {inr(settings.per_action_cap)} per action and {inr(settings.daily_cap)} per day.",
    },
    {
        "title": "Essential bills are protected",
        "text": "Rent and utility mandates can never be paused by the agent.",
    },
    {
        "title": "Alert-fatigue prevention",
        "text": f"Changes under {settings.silent_tolerance_pct:g}% are logged silently. You are interrupted only for a concrete fee, price hike or shortfall.",
    },
    {
        "title": "Auditable and reversible",
        "text": "Every action, and every blocked attempt, gets a timestamped, hash-chained receipt. Supported actions can be undone in one click.",
    },
]


class GuardrailViolation(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message


def check_transfer(
    store: BankStore, src_id: str, dst_id: str, amount: int, *, enforce_caps: bool = True
) -> None:
    if isinstance(amount, bool) or not isinstance(amount, int) or amount <= 0:
        raise GuardrailViolation("invalid_amount", "Transfer amount must be a positive whole number of rupees.")

    internal = store.internal_ids()
    if src_id not in internal or dst_id not in internal:
        raise GuardrailViolation(
            "external_transfer_blocked",
            "Blocked: transfers are limited to your own accounts. External and peer-to-peer transfers are disabled.",
        )
    if src_id == dst_id:
        raise GuardrailViolation("invalid_transfer", "Source and destination must be different accounts.")

    if enforce_caps:
        if amount > settings.per_action_cap:
            raise GuardrailViolation(
                "per_action_cap", f"Blocked: {inr(amount)} is above the {inr(settings.per_action_cap)} per-action cap."
            )
        if store.moved_today + amount > settings.daily_cap:
            raise GuardrailViolation(
                "daily_cap", f"Blocked: this would exceed the {inr(settings.daily_cap)} daily cap."
            )

    src = store.account(src_id)
    if src is None or src.balance < amount:
        raise GuardrailViolation("insufficient_funds", "Blocked: the source account does not have enough balance.")


def check_pause(mandate: Mandate | None) -> None:
    if mandate is None:
        raise GuardrailViolation("unknown_mandate", "That mandate does not exist.")
    if mandate.essential:
        raise GuardrailViolation(
            "essential_mandate_protected", f"Blocked: {mandate.merchant} is an essential bill and cannot be paused by the agent."
        )
    if mandate.status != "active":
        raise GuardrailViolation("already_paused", f"{mandate.merchant} is already paused.")
