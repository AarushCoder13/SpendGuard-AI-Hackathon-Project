from datetime import date

from backend.app.agent.detectors import detect
from backend.app.agent.planner import plan
from backend.app.agent.simulator import simulate
from . import fixtures as scenarios
from backend.app.formatting import inr


def test_inr_formatting():
    assert inr(650) == "₹650"
    assert inr(25000) == "₹25,000"
    assert inr(125000) == "₹1,25,000"
    assert inr(-650) == "-₹650"


def test_case_a_overdraft_detected_in_48_hours():
    store = scenarios.build("overdraft", today=date(2026, 1, 10))
    f = simulate(store)
    assert f["status"] == "at_risk"
    assert f["shortfall"] == 650
    assert f["first_shortfall_date"] == "2026-01-12"  # rent debit, 2 days out


def test_case_a_options_fix_forecast_with_exact_amount():
    store = scenarios.build("overdraft", today=date(2026, 1, 10))
    findings, _ = detect(store, simulate(store))
    shortfall = next(x for x in findings if x["type"] == "shortfall")
    options = plan(store, shortfall)
    ranked = [o for o in options if o["rank"]]
    assert len(ranked) == 2
    assert ranked[0]["kind"] == "transfer"
    assert ranked[0]["consent"]["amount"] == 650
    assert ranked[0]["params"]["src"] == "bill_buffer"  # least-protected bucket first
    assert all(o["after"]["shortfall"] == 0 for o in ranked)


def test_case_b_price_hike_detected_with_history():
    store = scenarios.build("pricehike", today=date(2026, 1, 10))
    findings, _ = detect(store, simulate(store))
    hike = next(x for x in findings if x["type"] == "pricehike")
    assert hike["data"]["pct"] == 40.0
    assert hike["history"]["previous"] == [350, 350, 350]
    assert hike["history"]["upcoming"] == 490


def test_minor_change_is_logged_silently_not_alerted():
    store = scenarios.build("clean", today=date(2026, 1, 10))
    findings, silent = detect(store, simulate(store))
    assert not any("power" in f["id"] for f in findings)
    assert any("CityPower" in s["message"] for s in silent)


def test_duplicate_subscription_detected():
    store = scenarios.build("duplicate", today=date(2026, 1, 10))
    findings, _ = detect(store, simulate(store))
    dup = next(x for x in findings if x["type"] == "duplicate")
    assert dup["data"]["redundant_id"] == "m_music2"


def test_clean_scenario_has_no_interrupting_alerts():
    store = scenarios.build("clean", today=date(2026, 1, 10))
    findings, _ = detect(store, simulate(store))
    assert [f for f in findings if f["severity"] != "low"] == []


def test_simulation_is_deterministic():
    a = simulate(scenarios.build("demo", today=date(2026, 1, 10)))
    b = simulate(scenarios.build("demo", today=date(2026, 1, 10)))
    assert a == b
