"""Sandbox tools the agent may call. Each one re-validates guardrails, so a bug upstream cannot bypass them."""
from __future__ import annotations

from ..bank.store import BankStore
from . import guardrails


def transfer_internal(store: BankStore, src_id: str, dst_id: str, amount: int, *, enforce_caps: bool = True) -> dict:
    guardrails.check_transfer(store, src_id, dst_id, amount, enforce_caps=enforce_caps)
    store.account(src_id).balance -= amount
    store.account(dst_id).balance += amount
    if enforce_caps:
        store.moved_today += amount
    return {"src": src_id, "dst": dst_id, "amount": amount}


def pause_mandate(store: BankStore, mandate_id: str) -> dict:
    mandate = store.mandates.get(mandate_id)
    guardrails.check_pause(mandate)
    mandate.status = "paused"
    return {"mandate_id": mandate_id}


def resume_mandate(store: BankStore, mandate_id: str) -> dict:
    mandate = store.mandates.get(mandate_id)
    if mandate is None:
        raise guardrails.GuardrailViolation("unknown_mandate", "That mandate does not exist.")
    mandate.status = "active"
    return {"mandate_id": mandate_id}
