"""Stages 1-2 output: turn ledger + forecast into findings (alerts) and a silent log (no interruption)."""
from __future__ import annotations

from datetime import timedelta

from ..bank.store import BankStore
from ..config import settings
from ..formatting import inr, short_date

SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2}


def _baseline(history: list[int]) -> float:
    recent = history[-3:]
    return sum(recent) / len(recent)


def detect(store: BankStore, forecast: dict) -> tuple[list[dict], list[dict]]:
    findings: list[dict] = []
    silent: list[dict] = []
    horizon_end = store.today + timedelta(days=settings.horizon_days)

    # 1) Liquidity shortfall -------------------------------------------------------------
    if forecast["shortfall"] > 0:
        shortfall = forecast["shortfall"]
        first = forecast["first_shortfall_date"]
        day = next(d for d in forecast["days"] if d["date"] == first)
        debits = [e for e in day["events"] if e["kind"] == "debit"]
        culprit = max(debits, key=lambda e: e["amount"]) if debits else None
        offset = day["offset"]
        when = "today" if offset == 0 else f"in {offset} day{'s' if offset != 1 else ''}"
        facts = [
            {"label": "Predicted shortfall", "value": inr(shortfall)},
            {"label": "First short on", "value": f"{short_date(first)} ({when})"},
        ]
        if culprit:
            facts.append({"label": "Triggering debit", "value": f"{culprit['label']} · {inr(culprit['amount'])}"})
        facts.append({"label": "Estimated overdraft fee", "value": inr(settings.overdraft_fee)})
        findings.append(
            {
                "id": f"shortfall:{first}",
                "type": "shortfall",
                "severity": "high",
                "title": f"Shortfall of {inr(shortfall)} predicted {when}",
                "impact": shortfall + settings.overdraft_fee,
                "facts": facts,
                "data": {
                    "shortfall": shortfall,
                    "first_date": first,
                    "lowest_date": forecast["min_date"],
                    "when": when,
                    "fee": settings.overdraft_fee,
                    "culprit": culprit["label"] if culprit else None,
                    "culprit_amount": culprit["amount"] if culprit else None,
                },
            }
        )

    # 2) Price hikes (alert) and minor drifts (silent) -----------------------------------
    flagged_hike = 0
    within_tolerance = 0
    for m in store.mandates.values():
        if m.status != "active" or not m.history or m.next_debit > horizon_end:
            continue
        base = _baseline(m.history)
        pct = (m.amount - base) / base * 100
        if pct >= settings.price_hike_threshold_pct:
            flagged_hike += 1
            findings.append(
                {
                    "id": f"pricehike:{m.id}",
                    "type": "pricehike",
                    "severity": "medium",
                    "title": f"{m.merchant} is about to charge {pct:.0f}% more",
                    "impact": m.amount - round(base),
                    "facts": [
                        {"label": "Usual price", "value": inr(round(base))},
                        {"label": "Next debit", "value": f"{inr(m.amount)} on {short_date(m.next_debit)}"},
                        {"label": "Increase", "value": f"+{inr(m.amount - round(base))} (+{pct:.0f}%)"},
                    ],
                    "history": {"previous": list(m.history[-3:]), "upcoming": m.amount},
                    "data": {
                        "mandate_id": m.id,
                        "merchant": m.merchant,
                        "baseline": round(base),
                        "new_amount": m.amount,
                        "pct": round(pct, 1),
                        "debit_date": m.next_debit.isoformat(),
                    },
                }
            )
        elif abs(pct) >= 0.5:
            within_tolerance += 1
            note = "within tolerance" if abs(pct) < settings.silent_tolerance_pct else "below the alert threshold"
            silent.append(
                {"message": f"{m.merchant}: {inr(round(base))} → {inr(m.amount)} ({pct:+.1f}%), {note}. Logged, no alert."}
            )
        else:
            within_tolerance += 1

    # 3) Duplicate subscriptions ---------------------------------------------------------
    groups: dict[str, list] = {}
    for m in store.mandates.values():
        if m.status == "active":
            groups.setdefault(m.service_key, []).append(m)
    for key, group in groups.items():
        if len(group) < 2:
            continue
        # Pause the one used least recently; keep the other.
        ordered = sorted(group, key=lambda m: ((m.last_used_days or 0), m.amount), reverse=True)
        redundant, keep = ordered[0], ordered[1]
        findings.append(
            {
                "id": f"duplicate:{key}",
                "type": "duplicate",
                "severity": "medium",
                "title": f"You pay for {keep.service_label} twice",
                "impact": redundant.amount,
                "facts": [
                    {"label": "Mandate A", "value": f"{keep.merchant} · {inr(keep.amount)} on {short_date(keep.next_debit)}"},
                    {"label": "Mandate B", "value": f"{redundant.merchant} · {inr(redundant.amount)} on {short_date(redundant.next_debit)}"},
                    {"label": "Likely wasted", "value": f"{inr(redundant.amount)} per cycle"},
                ],
                "data": {
                    "service": keep.service_label,
                    "keep_id": keep.id,
                    "keep_merchant": keep.merchant,
                    "redundant_id": redundant.id,
                    "redundant_merchant": redundant.merchant,
                    "redundant_amount": redundant.amount,
                    "redundant_last_used": redundant.last_used_days,
                },
            }
        )

    # 4) Forgotten subscriptions (quiet suggestion, not an interruption) -----------------
    duplicate_ids = {f["data"]["redundant_id"] for f in findings if f["type"] == "duplicate"}
    for m in store.mandates.values():
        if (
            m.status == "active"
            and not m.essential
            and m.id not in duplicate_ids
            and (m.last_used_days or 0) >= settings.unused_after_days
        ):
            findings.append(
                {
                    "id": f"unused:{m.id}",
                    "type": "unused",
                    "severity": "low",
                    "title": f"{m.merchant} looks unused",
                    "impact": m.amount,
                    "facts": [
                        {"label": "Last used", "value": f"{m.last_used_days} days ago"},
                        {"label": "Costs", "value": f"{inr(m.amount)} every {m.interval_days} days"},
                        {"label": "Next debit", "value": short_date(m.next_debit)},
                    ],
                    "data": {
                        "mandate_id": m.id,
                        "merchant": m.merchant,
                        "amount": m.amount,
                        "last_used_days": m.last_used_days,
                    },
                }
            )

    # Summary line for the silent log
    upcoming = sum(1 for d in forecast["days"] for e in d["events"] if e["kind"] == "debit")
    silent.insert(
        0,
        {
            "message": f"Scanned {sum(1 for m in store.mandates.values() if m.status == 'active')} active mandates and "
            f"{upcoming} upcoming debits. {within_tolerance} within normal range, {flagged_hike} price hike flagged."
        },
    )

    findings = [f for f in findings if f["id"] not in store.dismissed]
    findings.sort(key=lambda f: (SEVERITY_ORDER[f["severity"]], -f["impact"]))
    return findings, silent
