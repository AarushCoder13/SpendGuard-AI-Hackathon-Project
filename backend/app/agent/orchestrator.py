"""The agent loop: Monitor -> Simulate -> Propose -> Execute (consent-gated) -> Audit."""
from __future__ import annotations

from datetime import timedelta

from ..audit.ledger import Ledger
from ..bank.store import BankStore
from ..config import settings
from ..formatting import inr, short_date
from . import guardrails, tools
from .detectors import detect
from .explainer import explain
from .planner import plan
from .simulator import simulate, summarize



class NotFound(Exception):
    pass


class ConsentError(Exception):
    def __init__(self, message: str, *, conflict: bool = False) -> None:
        super().__init__(message)
        self.message = message
        self.conflict = conflict


def analyze(store: BankStore) -> tuple[dict, list[dict], list[dict]]:
    """Stages 1-3. Returns (forecast, alerts with ranked options, silent log)."""
    store.refresh()
    forecast = simulate(store)
    findings, silent = detect(store, forecast)
    for f in findings:
        f["options"] = plan(store, f)
        f["explanation"] = explain(f)
    return forecast, findings, silent


def _trace(store: BankStore, ledger: Ledger, forecast: dict, alerts: list[dict]) -> list[dict]:
    active = sum(1 for m in store.mandates.values() if m.status == "active")
    needs_action = [a for a in alerts if a["severity"] != "low"]
    receipts = ledger.all()
    executed = sum(1 for r in receipts if r["status"] == "executed")
    return [
        {
            "stage": "Monitor",
            "status": "done",
            "detail": f"Read balances, {len(store.buckets)} buckets and {active} active mandates.",
        },
        {
            "stage": "Simulate",
            "status": "done",
            "detail": (
                f"{forecast['horizon_days']}-day forecast: lowest balance {inr(forecast['min_balance'])} on {short_date(forecast['min_date'])}."
            ),
        },
        {
            "stage": "Propose",
            "status": "done" if alerts else "idle",
            "detail": (
                f"{len(alerts)} finding{'s' if len(alerts) != 1 else ''}, ranked options ready."
                if alerts
                else "Nothing to fix. No options needed."
            ),
        },
        {
            "stage": "Execute",
            "status": "waiting" if needs_action else ("done" if executed else "idle"),
            "detail": (
                "Waiting for your one-tap approval."
                if needs_action
                else (f"{executed} approved action{'s' if executed != 1 else ''} executed." if executed else "No action required.")
            ),
        },
        {
            "stage": "Audit",
            "status": "done" if receipts else "idle",
            "detail": (
                f"{len(receipts)} receipt{'s' if len(receipts) != 1 else ''}, chain {'verified' if ledger.verify() else 'BROKEN'}."
                if receipts
                else "Receipts appear after the first action."
            ),
        },
    ]


def _cases(store: BankStore, forecast: dict, alerts: list[dict]) -> list[dict]:
    """One tile per case so the user sees every check at a glance, including the ones that are clear."""
    of = lambda t: [a for a in alerts if a["type"] == t]  # noqa: E731
    shortfall, hikes, dupes, unused = of("shortfall"), of("pricehike"), of("duplicate"), of("unused")
    has_data = bool(store.mandates)
    clear_note = "Checked, nothing found." if has_data else "Add your recurring debits to start checking."
    return [
        {
            "key": "shortfall", "case": "Case A", "name": "Overdraft risk",
            "count": len(shortfall), "status": "attention" if shortfall else "clear",
            "headline": f"{inr(forecast['shortfall'])} short" if shortfall else f"Lowest balance {inr(forecast['min_balance'])}",
            "detail": shortfall[0]["title"] if shortfall else clear_note,
        },
        {
            "key": "pricehike", "case": "Case B", "name": "Silent price hikes",
            "count": len(hikes), "status": "attention" if hikes else "clear",
            "headline": f"+{inr(sum(a['impact'] for a in hikes))} extra next cycle" if hikes else "No price changes",
            "detail": hikes[0]["title"] if hikes else clear_note,
        },
        {
            "key": "duplicate", "case": "Duplicates", "name": "Duplicate subscriptions",
            "count": len(dupes), "status": "attention" if dupes else "clear",
            "headline": f"{inr(sum(a['impact'] for a in dupes))} wasted per cycle" if dupes else "No duplicates",
            "detail": dupes[0]["title"] if dupes else clear_note,
        },
        {
            "key": "unused", "case": "Forgotten", "name": "Unused subscriptions",
            "count": len(unused), "status": "attention" if unused else "clear",
            "headline": f"{inr(sum(a['impact'] for a in unused))} per cycle" if unused else "Nothing unused",
            "detail": unused[0]["title"] if unused else clear_note,
        },
    ]


def _kpis(store: BankStore, forecast: dict, alerts: list[dict]) -> list[dict]:
    debits = sum(e["amount"] for d in forecast["days"] for e in d["events"] if e["kind"] == "debit")
    credits = sum(e["amount"] for d in forecast["days"] for e in d["events"] if e["kind"] == "credit")
    savings = sum(a["impact"] for a in alerts if a["type"] in ("pricehike", "duplicate", "unused"))
    return [
        {"label": "Checking balance", "value": inr(store.checking.balance), "note": store.checking.name},
        {
            "label": f"Lowest balance, next {forecast['horizon_days']} days",
            "value": inr(forecast["min_balance"]),
            "note": f"on {short_date(forecast['min_date'])}",
        },
        {"label": "Debits coming up", "value": inr(debits), "note": f"Income expected: {inr(credits)}"},
        {"label": "Possible savings per cycle", "value": inr(savings), "note": "From price hikes, duplicates and unused plans"},
    ]


def _compute_health_indicator(store: BankStore, forecast: dict, alerts: list[dict]) -> dict:
    score = 100
    factors = []

    # 1. Cash flow & Shortfall (up to -40 pts)
    shortfall = forecast.get("shortfall", 0)
    min_balance = forecast.get("min_balance", 0)
    if shortfall > 0:
        liquid_buckets = sum(b.balance for b in store.buckets.values() if b.protect_rank <= 2)
        if liquid_buckets >= shortfall:
            score -= 22
            factors.append({
                "name": "Overdraft Risk (Absorbable)",
                "impact": "-22 pts",
                "severity": "warn",
                "description": f"Predicted shortfall of {inr(shortfall)}, but savings buffer can absorb it.",
            })
        else:
            score -= 38
            factors.append({
                "name": "Critical Liquidity Deficit",
                "impact": "-38 pts",
                "severity": "danger",
                "description": f"Shortfall of {inr(shortfall)} exceeds easily accessible bucket reserves.",
            })
    elif min_balance < 3000 and (store.configured or store.mandates):
        score -= 10
        factors.append({
            "name": "Low Liquidity Margin",
            "impact": "-10 pts",
            "severity": "warn",
            "description": f"Lowest 14-day balance is tight at {inr(min_balance)}.",
        })
    elif store.configured or store.mandates:
        factors.append({
            "name": "Healthy Cash Runway",
            "impact": "+0 pts",
            "severity": "ok",
            "description": f"Checking balance remains safely positive (lowest: {inr(min_balance)}).",
        })

    # 2. Subscription Anomalies
    hikes = [a for a in alerts if a["type"] == "pricehike"]
    dupes = [a for a in alerts if a["type"] == "duplicate"]
    unused = [a for a in alerts if a["type"] == "unused"]

    if hikes:
        pts = min(15, len(hikes) * 8)
        score -= pts
        factors.append({
            "name": f"Silent Price Hike ({len(hikes)})",
            "impact": f"-{pts} pts",
            "severity": "warn",
            "description": f"{hikes[0]['title']}",
        })
    if dupes:
        pts = min(15, len(dupes) * 10)
        score -= pts
        factors.append({
            "name": f"Duplicate Mandates ({len(dupes)})",
            "impact": f"-{pts} pts",
            "severity": "danger",
            "description": f"Paying twice for {dupes[0]['data']['service']}.",
        })
    if unused:
        pts = min(10, len(unused) * 5)
        score -= pts
        factors.append({
            "name": f"Forgotten Subscriptions ({len(unused)})",
            "impact": f"-{pts} pts",
            "severity": "info",
            "description": f"{unused[0]['title']}",
        })

    # 3. Emergency Cushion
    total_savings = sum(b.balance for b in store.buckets.values())
    if total_savings == 0 and bool(store.mandates):
        score -= 12
        factors.append({
            "name": "Zero Secondary Buffer",
            "impact": "-12 pts",
            "severity": "warn",
            "description": "No savings buckets configured to protect against payment shocks.",
        })
    elif total_savings >= 50000:
        factors.append({
            "name": "Robust Reserve Backing",
            "impact": "Stable",
            "severity": "ok",
            "description": f"{inr(total_savings)} protected across savings pockets.",
        })

    score = max(15, min(100, score))

    if score >= 85:
        grade = "A"
        status = "Strong & Resilient"
        color = "emerald"
        action_tip = "All safeguards active. Cash flow forecast is healthy."
    elif score >= 65:
        grade = "B"
        status = "Good / Minor Optimizations"
        color = "blue"
        action_tip = "Review active alerts to eliminate leaks and improve your score."
    elif score >= 45:
        grade = "C"
        status = "Vulnerable / Attention Needed"
        color = "amber"
        action_tip = "Upcoming payments pose liquidity pressure. Action approval recommended."
    else:
        grade = "D"
        status = "High Risk / Immediate Action Required"
        color = "rose"
        action_tip = "Approve proposed buffer transfers now to prevent overdraft charges."

    return {
        "score": score,
        "grade": grade,
        "status": status,
        "color": color,
        "action_tip": action_tip,
        "factors": factors,
    }


def _build_subscription_intelligence(store: BankStore, alerts: list[dict]) -> dict:
    items = []
    total_monthly = 0
    total_annual = 0
    anomalies_count = 0
    potential_savings_monthly = 0

    hike_mandate_ids = {a["data"].get("mandate_id") for a in alerts if a["type"] == "pricehike"}
    dup_mandate_ids = {a["data"].get("redundant_id") for a in alerts if a["type"] == "duplicate"}
    unused_mandate_ids = {a["data"].get("mandate_id") for a in alerts if a["type"] == "unused"}

    for m in store.mandates.values():
        interval = m.interval_days or 30
        monthly_equiv = round(m.amount * (30 / interval))
        annual_equiv = round(m.amount * (365 / interval))
        total_monthly += monthly_equiv
        total_annual += annual_equiv

        flags = []
        if m.id in hike_mandate_ids:
            flags.append("price_hike")
            anomalies_count += 1
            hike_alert = next((a for a in alerts if a["type"] == "pricehike" and a["data"].get("mandate_id") == m.id), None)
            if hike_alert:
                potential_savings_monthly += hike_alert.get("impact", 0)
        if m.id in dup_mandate_ids:
            flags.append("duplicate")
            anomalies_count += 1
            potential_savings_monthly += monthly_equiv
        if m.id in unused_mandate_ids:
            flags.append("unused")
            anomalies_count += 1
            potential_savings_monthly += monthly_equiv

        items.append({
            "id": m.id,
            "merchant": m.merchant,
            "service": m.service_label,
            "category": m.category,
            "rail": m.rail,
            "amount": m.amount,
            "monthly_amount": monthly_equiv,
            "annual_amount": annual_equiv,
            "next_debit": m.next_debit.isoformat(),
            "interval_days": m.interval_days,
            "status": m.status,
            "essential": m.essential,
            "last_used_days": m.last_used_days,
            "history": m.history,
            "flags": flags,
            "has_anomaly": bool(flags),
        })

    items.sort(key=lambda x: (not x["has_anomaly"], -x["amount"]))

    return {
        "total_active": sum(1 for m in store.mandates.values() if m.status == "active"),
        "total_monthly": total_monthly,
        "total_annual": total_annual,
        "anomalies_count": anomalies_count,
        "potential_savings_monthly": potential_savings_monthly,
        "potential_savings_annual": potential_savings_monthly * 12,
        "items": items,
    }


def _build_transaction_history(store: BankStore, ledger: Ledger) -> list[dict]:
    txs: list[dict] = []
    # 1. Past executed ledger receipts as completed internal operations
    for r in ledger.all():
        if r["status"] == "executed":
            txs.append({
                "id": f"tx_{r['id']}",
                "date": r["timestamp"][:10],
                "time": r["timestamp"][11:16],
                "description": f"Agent Guard: {r['summary']}",
                "category": "Guardrail Transfer" if r["kind"] == "transfer" else "Agent Optimization",
                "rail": "Internal Ledger",
                "amount": r["details"].get("consent", {}).get("amount", 0),
                "type": "internal_transfer" if r["kind"] == "transfer" else "action",
                "account": f"{store.checking.name} ••{store.checking.mask}",
                "status": "Settled",
                "simulated": True,
                "badge": "AGENT EXECUTED",
                "undoable": r.get("undoable", False),
            })

    # 2. Historical simulated transactions based on inflows (past 25 days)
    for i in store.inflows:
        last_date = store.today - timedelta(days=25)
        txs.append({
            "id": f"tx_inf_{i.id or 'sal'}",
            "date": last_date.isoformat(),
            "time": "09:15",
            "description": f"{i.label} Direct Deposit",
            "category": "Salary / Income",
            "rail": "NEFT / Direct Credit",
            "amount": i.amount,
            "type": "credit",
            "account": f"{store.checking.name} ••{store.checking.mask}",
            "status": "Completed",
            "simulated": True,
            "badge": "SIMULATED",
        })

    # 3. Mandates historical simulated debits
    offset_map = {
        "Rent": 28,
        "Entertainment": 24,
        "Utilities": 22,
        "Fitness": 20,
    }
    for idx, m in enumerate(store.mandates.values()):
        past_amt = m.history[-1] if m.history else m.amount
        days_ago = offset_map.get(m.category, 15 + (idx % 12))
        past_date = store.today - timedelta(days=days_ago)
        txs.append({
            "id": f"tx_man_{m.id}",
            "date": past_date.isoformat(),
            "time": f"1{idx % 9}:30",
            "description": f"{m.merchant} Auto-Debit",
            "category": m.category,
            "rail": m.rail,
            "amount": -past_amt,
            "type": "debit",
            "account": f"{store.checking.name} ••{store.checking.mask}",
            "status": "Completed",
            "simulated": True,
            "badge": "SIMULATED",
        })

    txs.sort(key=lambda t: t["date"], reverse=True)
    return txs


def dashboard(store: BankStore, ledger: Ledger) -> dict:
    forecast, alerts, silent = analyze(store)
    upcoming = sorted(store.mandates.values(), key=lambda m: m.next_debit)
    health = _compute_health_indicator(store, forecast, alerts)
    subs = _build_subscription_intelligence(store, alerts)
    txs = _build_transaction_history(store, ledger)
    return {
        "today": store.today.isoformat(),
        # first run = nothing entered yet; needs_account = checking balance not saved yet
        "needs_setup": not (store.configured or store.mandates or store.buckets or store.inflows),
        "needs_account": not store.configured,
        "has_mandates": bool(store.mandates),
        "accounts": {
            "checking": {
                "id": store.checking.id,
                "name": store.checking.name,
                "mask": store.checking.mask,
                "balance": store.checking.balance,
            },
            "buckets": [
                {"id": b.id, "name": b.name, "balance": b.balance}
                for b in sorted(store.buckets.values(), key=lambda b: b.protect_rank)
            ],
        },
        "upcoming": [
            {
                "id": m.id,
                "merchant": m.merchant,
                "category": m.category,
                "rail": m.rail,
                "amount": m.amount,
                "date": m.next_debit.isoformat(),
                "status": m.status,
                "essential": m.essential,
            }
            for m in upcoming
        ],
        "forecast": forecast,
        "kpis": _kpis(store, forecast, alerts),
        "cases": _cases(store, forecast, alerts),
        "alerts": alerts,
        "silent_log": silent,
        "trace": _trace(store, ledger, forecast, alerts),
        "receipts": [Ledger.public(r) for r in reversed(ledger.all())],
        "audit": {"count": len(ledger.all()), "chain_ok": ledger.verify()},
        "policy": guardrails.POLICY,
        "limits": {
            "per_action_cap": settings.per_action_cap,
            "daily_cap": settings.daily_cap,
            "moved_today": store.moved_today,
        },
        "health_indicator": health,
        "subscription_intelligence": subs,
        "transactions": txs,
        # Raw records for the "My data" forms
        "data": {
            "checking": {"name": store.checking.name, "last4": store.checking.mask, "balance": store.checking.balance},
            "buckets": [
                {"id": b.id, "name": b.name, "balance": b.balance, "protect_rank": b.protect_rank}
                for b in sorted(store.buckets.values(), key=lambda b: b.protect_rank)
            ],
            "mandates": [
                {
                    "id": m.id, "merchant": m.merchant, "service": m.service, "category": m.category, "rail": m.rail,
                    "amount": m.amount, "next_debit": m.next_debit.isoformat(), "interval_days": m.interval_days,
                    "essential": m.essential, "last_used_days": m.last_used_days, "history": m.history, "status": m.status,
                }
                for m in upcoming
            ],
            "income": [
                {"id": i.id, "label": i.label, "amount": i.amount, "next_date": i.next_date.isoformat(), "interval_days": i.interval_days}
                for i in sorted(store.inflows, key=lambda i: i.next_date)
            ],
        },
    }


def _find_option(store: BankStore, option_id: str) -> tuple[dict, dict]:
    _, alerts, _ = analyze(store)
    for alert in alerts:
        for option in alert["options"]:
            if option["id"] == option_id:
                return alert, option
    raise NotFound("That option is no longer available. Refresh to see the current plan.")


def execute(store: BankStore, ledger: Ledger, option_id: str, consent: dict) -> dict:
    """Stage 4. Nothing happens unless the consent triple exactly matches what the agent proposed."""
    alert, option = _find_option(store, option_id)

    if consent.get("approved") is not True:
        raise ConsentError("Approval is required before the agent can act.")
    for key in ("amount", "destination", "merchant"):
        if consent.get(key) != option["consent"][key]:
            raise ConsentError(
                f"The approved {key} does not match the proposed action. Refresh and review again.", conflict=True
            )

    before = summarize(simulate(store))
    try:
        if option["kind"] == "transfer":
            p = option["params"]
            tools.transfer_internal(store, p["src"], p["dst"], p["amount"])
            undo = {"type": "transfer", **p}
            summary = f"Moved {inr(p['amount'])} from {store.buckets[p['src']].name} to {store.checking.name}"
        elif option["kind"] == "pause_mandate":
            mandate_id = option["params"]["mandate_id"]
            tools.pause_mandate(store, mandate_id)
            undo = {"type": "resume", "mandate_id": mandate_id}
            summary = f"Paused {store.mandates[mandate_id].merchant} ({inr(option['consent']['amount'])})"
        else:  # dismiss
            finding_id = option["params"]["finding_id"]
            store.dismissed.add(finding_id)
            undo = {"type": "undismiss", "finding_id": finding_id}
            summary = f"Dismissed: {alert['title']}"
    except guardrails.GuardrailViolation as violation:
        ledger.record(
            kind="blocked",
            status="blocked",
            summary=violation.message,
            details={"option_id": option_id, "code": violation.code},
        )
        raise

    after = summarize(simulate(store))
    return ledger.record(
        kind=option["kind"],
        status="executed",
        summary=summary,
        details={"option_id": option_id, "consent": option["consent"], "finding": alert["id"]},
        before=before,
        after=after,
        undo=undo,
    )


def undo(store: BankStore, ledger: Ledger, receipt_id: str) -> dict:
    receipt = ledger.get(receipt_id)
    if receipt is None:
        raise NotFound("Receipt not found.")
    if receipt["status"] != "executed" or receipt["undo"] is None:
        raise ConsentError("This action cannot be undone.", conflict=True)

    u = receipt["undo"]
    before = summarize(simulate(store))
    if u["type"] == "transfer":
        # Reverse the move; the daily cap does not apply to returning money to its origin.
        tools.transfer_internal(store, u["dst"], u["src"], u["amount"], enforce_caps=False)
        store.moved_today = max(0, store.moved_today - u["amount"])
        summary = f"Undid {receipt['id']}: returned {inr(u['amount'])} to {store.buckets[u['src']].name}"
    elif u["type"] == "resume":
        tools.resume_mandate(store, u["mandate_id"])
        summary = f"Undid {receipt['id']}: resumed {store.mandates[u['mandate_id']].merchant}"
    else:
        store.dismissed.discard(u["finding_id"])
        summary = f"Undid {receipt['id']}: alert restored"

    receipt["status"] = "undone"
    after = summarize(simulate(store))
    return ledger.record(kind="undo", status="executed", summary=summary, details={"undoes": receipt_id}, before=before, after=after)
