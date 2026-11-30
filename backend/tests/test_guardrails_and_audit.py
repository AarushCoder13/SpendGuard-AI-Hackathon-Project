from datetime import date

import pytest

from backend.app.agent import guardrails, tools
from backend.app.audit.ledger import Ledger
from . import fixtures as scenarios


def fresh():
    return scenarios.build("demo", today=date(2026, 1, 10))


def test_external_destination_blocked():
    with pytest.raises(guardrails.GuardrailViolation) as e:
        tools.transfer_internal(fresh(), "chk", "external:upi:x@upi", 100)
    assert e.value.code == "external_transfer_blocked"


def test_per_action_and_daily_caps():
    store = fresh()
    with pytest.raises(guardrails.GuardrailViolation) as e:
        tools.transfer_internal(store, "emergency", "chk", 10_001)
    assert e.value.code == "per_action_cap"

    tools.transfer_internal(store, "emergency", "chk", 10_000)
    tools.transfer_internal(store, "emergency", "chk", 10_000)
    with pytest.raises(guardrails.GuardrailViolation) as e:
        tools.transfer_internal(store, "emergency", "chk", 6_000)
    assert e.value.code == "daily_cap"


def test_insufficient_funds_and_invalid_amounts():
    store = fresh()
    with pytest.raises(guardrails.GuardrailViolation):
        tools.transfer_internal(store, "bill_buffer", "chk", 9_000)
    for bad in (0, -5, 10.5, True):
        with pytest.raises(guardrails.GuardrailViolation):
            tools.transfer_internal(store, "bill_buffer", "chk", bad)


def test_essential_mandate_cannot_be_paused():
    with pytest.raises(guardrails.GuardrailViolation) as e:
        tools.pause_mandate(fresh(), "m_rent")
    assert e.value.code == "essential_mandate_protected"


def test_ledger_hash_chain_detects_tampering():
    ledger = Ledger()
    ledger.record(kind="transfer", status="executed", summary="a", details={})
    ledger.record(kind="transfer", status="executed", summary="b", details={})
    assert ledger.verify()
    ledger._receipts[0]["summary"] = "tampered"
    assert not ledger.verify()
