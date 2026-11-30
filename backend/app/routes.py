"""HTTP API. The browser UI and any other client talk to the agent only through these endpoints."""
from __future__ import annotations

from datetime import date
from typing import Annotated

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .agent import guardrails, orchestrator
from .demo import build_demo_store
from .audit.ledger import Ledger
from .bank.models import Account, Inflow, Mandate
from .bank.store import new_id
from .state import LOCK, state

router = APIRouter(prefix="/api")

Money = Annotated[int, Field(gt=0, le=10_000_000)]
Name = Annotated[str, Field(min_length=1, max_length=60)]


# ---------- request bodies (validation lives here) ----------
class AccountBody(BaseModel):
    name: Name
    balance: Annotated[int, Field(ge=-100_000_000, le=1_000_000_000)]
    last4: Annotated[str, Field(pattern=r"^\d{0,4}$")] = ""


class BucketBody(BaseModel):
    name: Name
    balance: Annotated[int, Field(ge=0, le=1_000_000_000)]
    protect_rank: Annotated[int, Field(ge=1, le=3)] = 2


class MandateBody(BaseModel):
    merchant: Name
    amount: Money
    next_debit: date
    interval_days: Annotated[int, Field(ge=0, le=366)] = 30
    category: Annotated[str, Field(max_length=40)] = "Other"
    rail: Annotated[str, Field(max_length=40)] = "UPI AutoPay"
    essential: bool = False
    last_used_days: Annotated[int, Field(ge=0, le=3650)] | None = None
    history: Annotated[list[Money], Field(max_length=6)] = []
    service: Annotated[str, Field(max_length=60)] = ""


class IncomeBody(BaseModel):
    label: Name
    amount: Money
    next_date: date
    interval_days: Annotated[int, Field(ge=0, le=366)] = 30


class Consent(BaseModel):
    approved: bool
    amount: int
    destination: str
    merchant: str


class ExecuteBody(BaseModel):
    option_id: str
    consent: Consent


class DismissBody(BaseModel):
    finding_id: str


# ---------- helpers ----------
def _violation(v: guardrails.GuardrailViolation) -> HTTPException:
    return HTTPException(status_code=403, detail={"code": v.code, "message": v.message})


def _not_found(what: str) -> HTTPException:
    return HTTPException(status_code=404, detail={"code": "not_found", "message": f"{what} not found."})


def _commit() -> dict:
    """Data changed: forget old dismissals so checks run fresh, save to disk, return the new dashboard."""
    state.store.clear_dismissed()
    state.save()
    return orchestrator.dashboard(state.store, state.ledger)


# ---------- read ----------
@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.get("/dashboard")
def get_dashboard() -> dict:
    with LOCK:
        return orchestrator.dashboard(state.store, state.ledger)


@router.post("/agent/run")
def run_cycle() -> dict:
    """Re-run the whole loop on current data and return the fresh dashboard."""
    with LOCK:
        return orchestrator.dashboard(state.store, state.ledger)


# ---------- user data: checking account ----------
@router.put("/account")
def save_account(body: AccountBody) -> dict:
    with LOCK:
        state.store.checking = Account("chk", body.name.strip(), body.balance, mask=body.last4)
        state.store.configured = True
        return _commit()


# ---------- user data: savings buckets ----------
@router.post("/buckets")
def add_bucket(body: BucketBody) -> dict:
    with LOCK:
        bid = new_id("b")
        state.store.buckets[bid] = Account(bid, body.name.strip(), body.balance, kind="bucket", protect_rank=body.protect_rank)
        return _commit()


@router.put("/buckets/{bucket_id}")
def update_bucket(bucket_id: str, body: BucketBody) -> dict:
    with LOCK:
        bucket = state.store.buckets.get(bucket_id)
        if bucket is None:
            raise _not_found("Bucket")
        bucket.name, bucket.balance, bucket.protect_rank = body.name.strip(), body.balance, body.protect_rank
        return _commit()


@router.delete("/buckets/{bucket_id}")
def delete_bucket(bucket_id: str) -> dict:
    with LOCK:
        if state.store.buckets.pop(bucket_id, None) is None:
            raise _not_found("Bucket")
        return _commit()


# ---------- user data: recurring debits (mandates) ----------
def _apply_mandate(m: Mandate, body: MandateBody) -> None:
    m.merchant, m.amount, m.next_debit = body.merchant.strip(), body.amount, body.next_debit
    m.interval_days, m.category, m.rail = body.interval_days, body.category.strip() or "Other", body.rail.strip() or "Other"
    m.essential, m.last_used_days, m.history = body.essential, body.last_used_days, list(body.history)
    m.service = body.service.strip()


@router.post("/mandates")
def add_mandate(body: MandateBody) -> dict:
    with LOCK:
        mid = new_id("m")
        m = Mandate(mid, "", "", "", "", 1, body.next_debit)
        _apply_mandate(m, body)
        state.store.mandates[mid] = m
        return _commit()


@router.put("/mandates/{mandate_id}")
def update_mandate(mandate_id: str, body: MandateBody) -> dict:
    with LOCK:
        m = state.store.mandates.get(mandate_id)
        if m is None:
            raise _not_found("Mandate")
        _apply_mandate(m, body)
        return _commit()


@router.delete("/mandates/{mandate_id}")
def delete_mandate(mandate_id: str) -> dict:
    with LOCK:
        if state.store.mandates.pop(mandate_id, None) is None:
            raise _not_found("Mandate")
        return _commit()


# ---------- user data: income ----------
@router.post("/income")
def add_income(body: IncomeBody) -> dict:
    with LOCK:
        state.store.inflows.append(Inflow(body.label.strip(), body.amount, body.next_date, body.interval_days, id=new_id("i")))
        return _commit()


@router.put("/income/{income_id}")
def update_income(income_id: str, body: IncomeBody) -> dict:
    with LOCK:
        item = next((i for i in state.store.inflows if i.id == income_id), None)
        if item is None:
            raise _not_found("Income")
        item.label, item.amount, item.next_date, item.interval_days = body.label.strip(), body.amount, body.next_date, body.interval_days
        return _commit()


@router.delete("/income/{income_id}")
def delete_income(income_id: str) -> dict:
    with LOCK:
        before = len(state.store.inflows)
        state.store.inflows = [i for i in state.store.inflows if i.id != income_id]
        if len(state.store.inflows) == before:
            raise _not_found("Income")
        return _commit()


@router.post("/demo/load")
def load_demo_data() -> dict:
    """Replace the current prototype dataset with synthetic hackathon demo data."""
    with LOCK:
        state.store = build_demo_store()
        state.ledger = Ledger()
        state.save()
        return orchestrator.dashboard(state.store, state.ledger)


@router.post("/reset")
def delete_everything() -> dict:
    """Erase all saved data and receipts (the UI asks for confirmation first)."""
    with LOCK:
        state.clear()
        return orchestrator.dashboard(state.store, state.ledger)


# ---------- agent actions ----------
@router.post("/actions/execute")
def execute_action(body: ExecuteBody) -> dict:
    with LOCK:
        try:
            receipt = orchestrator.execute(state.store, state.ledger, body.option_id, body.consent.model_dump())
        except orchestrator.NotFound as e:
            raise HTTPException(status_code=404, detail={"code": "not_found", "message": str(e)})
        except orchestrator.ConsentError as e:
            raise HTTPException(
                status_code=409 if e.conflict else 400, detail={"code": "consent", "message": e.message}
            )
        except guardrails.GuardrailViolation as v:
            state.save()  # keep the "blocked" receipt
            raise _violation(v)
        state.save()
        return {"receipt": Ledger.public(receipt), "dashboard": orchestrator.dashboard(state.store, state.ledger)}


@router.post("/alerts/dismiss")
def dismiss_alert(body: DismissBody) -> dict:
    with LOCK:
        state.store.dismissed.add(body.finding_id)
        state.save()
        return orchestrator.dashboard(state.store, state.ledger)


@router.get("/receipts")
def list_receipts() -> dict:
    with LOCK:
        return {
            "receipts": [Ledger.public(r) for r in reversed(state.ledger.all())],
            "chain_ok": state.ledger.verify(),
        }


@router.post("/receipts/{receipt_id}/undo")
def undo_action(receipt_id: str) -> dict:
    with LOCK:
        try:
            receipt = orchestrator.undo(state.store, state.ledger, receipt_id)
        except orchestrator.NotFound as e:
            raise HTTPException(status_code=404, detail={"code": "not_found", "message": str(e)})
        except orchestrator.ConsentError as e:
            raise HTTPException(status_code=409, detail={"code": "not_undoable", "message": e.message})
        except guardrails.GuardrailViolation as v:
            raise _violation(v)
        state.save()
        return {"receipt": Ledger.public(receipt), "dashboard": orchestrator.dashboard(state.store, state.ledger)}
