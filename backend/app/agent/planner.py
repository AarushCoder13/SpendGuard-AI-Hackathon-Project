"""Stage 3: turn each finding into ranked, preventive options. Pure logic, no model involved.

Every option carries the exact `consent` triple (amount, destination, merchant) the user must approve,
and an `after` preview produced by re-running the simulation on a copy of the bank state.
"""
from __future__ import annotations

from ..bank.models import Mandate
from ..bank.store import BankStore
from ..formatting import inr, short_date
from . import guardrails
from .simulator import simulate, summarize


def _preview(store: BankStore, *, transfer: tuple[str, str, int] | None = None, pause: str | None = None) -> dict:
    what_if = store.clone()
    if transfer:
        src, dst, amount = transfer
        what_if.account(src).balance -= amount
        what_if.account(dst).balance += amount
    if pause:
        what_if.mandates[pause].status = "paused"
    return summarize(simulate(what_if))


def _transfer_option(store: BankStore, fid: str, bucket_id: str, amount: int) -> dict | None:
    try:
        guardrails.check_transfer(store, bucket_id, store.checking.id, amount)
    except guardrails.GuardrailViolation:
        return None
    bucket = store.buckets[bucket_id]
    after = _preview(store, transfer=(bucket_id, store.checking.id, amount))
    healthy = after["shortfall"] == 0
    return {
        "id": f"{fid}|transfer|{bucket_id}",
        "kind": "transfer",
        "title": f"Move {inr(amount)} from {bucket.name}",
        "description": "Covers the exact shortfall. The money stays in your own accounts and you can undo it in one click.",
        "effect": (
            f"Forecast turns healthy. Lowest balance becomes {inr(after['min_balance'])}."
            if healthy
            else f"Shortfall reduced to {inr(after['shortfall'])}."
        ),
        "consent": {
            "amount": amount,
            "destination": f"{store.checking.name} ••{store.checking.mask}",
            "merchant": f"None (internal transfer from {bucket.name})",
        },
        "params": {"src": bucket_id, "dst": store.checking.id, "amount": amount},
        "after": after,
    }


def _pause_option(store: BankStore, fid: str, m: Mandate, *, description: str, effect: str | None = None) -> dict:
    after = _preview(store, pause=m.id)
    return {
        "id": f"{fid}|pause_mandate|{m.id}",
        "kind": "pause_mandate",
        "title": f"Pause {m.merchant} ({inr(m.amount)} on {short_date(m.next_debit)})",
        "description": description,
        "effect": effect or "No money moves. The mandate stays paused until you resume it.",
        "consent": {
            "amount": m.amount,
            "destination": "No funds move (debit cancelled at source)",
            "merchant": m.merchant,
        },
        "params": {"mandate_id": m.id},
        "after": after,
    }


def _dismiss_option(fid: str, *, merchant: str, title: str, description: str, rank_primary: bool) -> dict:
    return {
        "id": f"{fid}|dismiss|-",
        "kind": "dismiss",
        "title": title,
        "description": description,
        "effect": "No money moves and no mandate changes.",
        "consent": {"amount": 0, "destination": "No funds move", "merchant": merchant},
        "params": {"finding_id": fid},
        "after": None,
        "primary": rank_primary,
    }


def _plan_shortfall(store: BankStore, f: dict) -> list[dict]:
    fid, amount = f["id"], f["data"]["shortfall"]
    options: list[dict] = []

    # Transfers from buckets, least-protected bucket first.
    transfers = []
    for bucket in sorted(store.buckets.values(), key=lambda b: b.protect_rank):
        if bucket.balance >= amount:
            opt = _transfer_option(store, fid, bucket.id, amount)
            if opt:
                transfers.append(opt)

    # Pausing a non-essential mandate only counts if the simulation says it truly fixes the gap.
    pauses = []
    for m in sorted(store.mandates.values(), key=lambda m: m.amount):
        if m.essential or m.status != "active":
            continue
        if _preview(store, pause=m.id)["shortfall"] == 0:
            pauses.append(
                _pause_option(
                    store, fid, m,
                    description="Cancels a debit that lands inside the gap, so the balance stays above zero.",
                    effect=f"Forecast turns healthy and you save {inr(m.amount)} per cycle.",
                )
            )

    if transfers:
        options.append(transfers[0])
    second = pauses[0] if pauses else (transfers[1] if len(transfers) > 1 else None)
    if second:
        options.append(second)
    return options


def _plan_pricehike(store: BankStore, f: dict) -> list[dict]:
    fid, d = f["id"], f["data"]
    m = store.mandates[d["mandate_id"]]
    options: list[dict] = []
    if not m.essential:
        options.append(
            _pause_option(
                store, fid, m,
                description=f"Stops the {inr(d['new_amount'])} debit before it happens. You avoid paying {inr(d['new_amount'] - d['baseline'])} more than usual.",
                effect=f"Saves {inr(d['new_amount'])} on the next cycle. You can resume any time.",
            )
        )
    options.append(
        _dismiss_option(
            fid, merchant=d["merchant"], rank_primary=True,
            title="Keep it at the new price",
            description="No action. The new price is logged and you will not be asked about this charge again.",
        )
    )
    return options


def _plan_duplicate(store: BankStore, f: dict) -> list[dict]:
    fid, d = f["id"], f["data"]
    options = []
    redundant, keep = store.mandates[d["redundant_id"]], store.mandates[d["keep_id"]]
    options.append(
        _pause_option(
            store, fid, redundant,
            description=f"Keeps {keep.merchant}, which you use more. Stops the second charge.",
            effect=f"Saves {inr(redundant.amount)} per cycle.",
        )
    )
    options.append(
        _pause_option(
            store, fid, keep,
            description=f"Keeps {redundant.merchant} instead. Pick this only if that plan suits you better.",
            effect=f"Saves {inr(keep.amount)} per cycle.",
        )
    )
    return options


def _plan_unused(store: BankStore, f: dict) -> list[dict]:
    fid, d = f["id"], f["data"]
    m = store.mandates[d["mandate_id"]]
    return [
        _pause_option(
            store, fid, m,
            description=f"You have not used it in {d['last_used_days']} days. Pausing stops the next debit.",
            effect=f"Saves {inr(m.amount)} per cycle. You can resume any time.",
        ),
        _dismiss_option(
            fid, merchant=m.merchant, rank_primary=True,
            title="Keep it",
            description="No action. You will not be reminded about this subscription again.",
        ),
    ]


_PLANNERS = {
    "shortfall": _plan_shortfall,
    "pricehike": _plan_pricehike,
    "duplicate": _plan_duplicate,
    "unused": _plan_unused,
}


def plan(store: BankStore, finding: dict) -> list[dict]:
    """Return at most two ranked options plus, when needed, a secondary 'not now' option."""
    options = _PLANNERS[finding["type"]](store, finding)[:2]
    for rank, opt in enumerate(options, start=1):
        opt["rank"] = rank
        opt.setdefault("primary", True)
    if not any(o["kind"] == "dismiss" for o in options):
        merchant = finding["data"].get("culprit") or "-"
        extra = _dismiss_option(
            finding["id"], merchant=merchant, rank_primary=False,
            title="Not now",
            description="Dismiss this alert without any action. It returns if the forecast still shows a problem after the next cycle.",
        )
        extra["rank"] = None
        options.append(extra)
    return options
