from . import fixtures
from .conftest import approve, option


def test_case_a_end_to_end_transfer_turns_forecast_green(client):
    dash = client.get("/api/dashboard").json()
    assert dash["forecast"]["status"] == "at_risk"
    opt = option(dash, "shortfall", "transfer")

    res = client.post("/api/actions/execute", json=approve(opt))
    assert res.status_code == 200
    body = res.json()
    assert body["receipt"]["status"] == "executed"
    assert body["receipt"]["before"]["shortfall"] == 650
    assert body["receipt"]["after"]["shortfall"] == 0
    assert body["dashboard"]["forecast"]["status"] == "healthy"
    assert not any(a["type"] == "shortfall" for a in body["dashboard"]["alerts"])
    bucket = next(b for b in body["dashboard"]["accounts"]["buckets"] if b["id"] == "bill_buffer")
    assert bucket["balance"] == 8000 - 650


def test_case_b_pause_mandate_then_undo(client):
    dash = client.get("/api/dashboard").json()
    opt = option(dash, "pricehike", "pause_mandate")
    res = client.post("/api/actions/execute", json=approve(opt)).json()
    stream = next(m for m in res["dashboard"]["upcoming"] if m["id"] == "m_stream")
    assert stream["status"] == "paused"

    undo = client.post(f"/api/receipts/{res['receipt']['id']}/undo")
    assert undo.status_code == 200
    stream = next(m for m in undo.json()["dashboard"]["upcoming"] if m["id"] == "m_stream")
    assert stream["status"] == "active"
    assert undo.json()["dashboard"]["audit"]["chain_ok"] is True


def test_transfer_undo_restores_balances(client):
    dash = client.get("/api/dashboard").json()
    opt = option(dash, "shortfall", "transfer")
    receipt = client.post("/api/actions/execute", json=approve(opt)).json()["receipt"]
    after = client.post(f"/api/receipts/{receipt['id']}/undo").json()["dashboard"]
    assert after["accounts"]["checking"]["balance"] == 24350
    assert after["forecast"]["shortfall"] == 650
    assert after["limits"]["moved_today"] == 0


def test_consent_required_and_must_match_exactly(client):
    dash = client.get("/api/dashboard").json()
    opt = option(dash, "shortfall", "transfer")

    not_approved = approve(opt)
    not_approved["consent"]["approved"] = False
    assert client.post("/api/actions/execute", json=not_approved).status_code == 400

    wrong_amount = approve(opt)
    wrong_amount["consent"]["amount"] = opt["consent"]["amount"] + 1
    assert client.post("/api/actions/execute", json=wrong_amount).status_code == 409

    wrong_merchant = approve(opt)
    wrong_merchant["consent"]["merchant"] = "Someone else"
    assert client.post("/api/actions/execute", json=wrong_merchant).status_code == 409

    # Nothing moved
    assert client.get("/api/dashboard").json()["accounts"]["checking"]["balance"] == 24350


def test_unknown_option_is_rejected(client):
    body = {"option_id": "nope|transfer|x", "consent": {"approved": True, "amount": 1, "destination": "x", "merchant": "x"}}
    assert client.post("/api/actions/execute", json=body).status_code == 404


def test_essential_mandates_are_never_offered_for_pausing(client):
    dash = client.get("/api/dashboard").json()
    for alert in dash["alerts"]:
        for o in alert["options"]:
            assert o["params"].get("mandate_id") not in {"m_rent", "m_power", "m_fiber"}


def test_dismiss_hides_alert_and_is_undoable(client):
    dash = client.get("/api/dashboard").json()
    opt = option(dash, "pricehike", "dismiss")
    res = client.post("/api/actions/execute", json=approve(opt)).json()
    assert not any(a["type"] == "pricehike" for a in res["dashboard"]["alerts"])
    undone = client.post(f"/api/receipts/{res['receipt']['id']}/undo").json()["dashboard"]
    assert any(a["type"] == "pricehike" for a in undone["alerts"])


def test_cannot_undo_twice(client):
    dash = client.get("/api/dashboard").json()
    receipt = client.post("/api/actions/execute", json=approve(option(dash, "shortfall", "transfer"))).json()["receipt"]
    assert client.post(f"/api/receipts/{receipt['id']}/undo").status_code == 200
    assert client.post(f"/api/receipts/{receipt['id']}/undo").status_code == 409


def test_dashboard_reports_all_four_cases(client):
    cases = {c["key"]: c for c in client.get("/api/dashboard").json()["cases"]}
    assert set(cases) == {"shortfall", "pricehike", "duplicate", "unused"}
    assert cases["shortfall"]["status"] == "attention" and "650" in cases["shortfall"]["headline"]
    assert cases["pricehike"]["count"] == 1
    assert cases["duplicate"]["count"] == 1
    assert cases["unused"]["count"] == 1


def test_new_user_starts_empty_and_needs_setup(empty_client):
    dash = empty_client.get("/api/dashboard").json()
    assert dash["needs_setup"] is True
    assert dash["alerts"] == [] and dash["upcoming"] == [] and dash["receipts"] == []
    assert all(c["status"] == "clear" for c in dash["cases"])
    assert dash["data"]["buckets"] == [] and dash["data"]["mandates"] == []


def test_user_enters_data_and_agent_finds_overdraft(empty_client):
    from datetime import date, timedelta

    c = empty_client
    day = lambda n: (date.today() + timedelta(days=n)).isoformat()  # noqa: E731
    assert c.put("/api/account", json={"name": "Salary account", "balance": 4000, "last4": "1234"}).json()["needs_setup"] is False
    c.post("/api/buckets", json={"name": "Spare cash", "balance": 5000, "protect_rank": 1})
    c.post("/api/mandates", json={"merchant": "Landlord", "amount": 6000, "next_debit": day(2), "essential": True})
    c.post("/api/income", json={"label": "Salary", "amount": 30000, "next_date": day(6)})
    dash = c.get("/api/dashboard").json()
    assert dash["forecast"]["shortfall"] == 2000
    assert dash["cases"][0]["status"] == "attention"

    opt = option(dash, "shortfall", "transfer")
    assert opt["consent"]["amount"] == 2000
    done = c.post("/api/actions/execute", json=approve(opt)).json()
    assert done["dashboard"]["forecast"]["status"] == "healthy"


def test_validation_rejects_bad_input(empty_client):
    c = empty_client
    assert c.put("/api/account", json={"name": "", "balance": 1}).status_code == 422
    assert c.put("/api/account", json={"name": "A", "balance": 1, "last4": "12345678"}).status_code == 422
    assert c.post("/api/buckets", json={"name": "X", "balance": -5}).status_code == 422
    assert c.post("/api/mandates", json={"merchant": "X", "amount": 0, "next_debit": "2030-01-01"}).status_code == 422
    assert c.post("/api/mandates", json={"merchant": "X", "amount": 5, "next_debit": "not-a-date"}).status_code == 422


def test_edit_and_delete_records(empty_client):
    c = empty_client
    c.put("/api/account", json={"name": "A", "balance": 100})
    bid = c.post("/api/buckets", json={"name": "B", "balance": 10}).json()["data"]["buckets"][0]["id"]
    assert c.put(f"/api/buckets/{bid}", json={"name": "B2", "balance": 20, "protect_rank": 3}).json()["data"]["buckets"][0]["name"] == "B2"
    assert c.delete(f"/api/buckets/{bid}").json()["data"]["buckets"] == []
    assert c.delete(f"/api/buckets/{bid}").status_code == 404
    assert c.put("/api/mandates/nope", json={"merchant": "X", "amount": 5, "next_debit": "2030-01-01"}).status_code == 404


def test_same_service_name_flags_duplicate(empty_client):
    from datetime import date, timedelta

    c = empty_client
    d = (date.today() + timedelta(days=3)).isoformat()
    c.put("/api/account", json={"name": "A", "balance": 50000})
    c.post("/api/mandates", json={"merchant": "Plan One", "service": "Tunes", "amount": 100, "next_debit": d, "last_used_days": 1})
    dash = c.post("/api/mandates", json={"merchant": "Plan Two", "service": "tunes", "amount": 150, "next_debit": d, "last_used_days": 30}).json()
    assert any(a["type"] == "duplicate" for a in dash["alerts"])


def test_reset_erases_everything(client):
    dash = client.post("/api/reset").json()
    assert dash["needs_setup"] is True and dash["upcoming"] == []


def test_data_persists_to_disk_and_reloads(tmp_path):
    from backend.app.state import AppState

    path = tmp_path / "user.json"
    a = AppState(path)
    a.store = fixtures.build("demo")
    a.save()
    b = AppState(path)
    assert b.store.checking.balance == 24350
    assert set(b.store.mandates) == set(a.store.mandates)
    assert b.store.configured is True


def test_demo_load_endpoint_populates_synthetic_scenarios(empty_client):
    response = empty_client.post("/api/demo/load")
    assert response.status_code == 200
    dashboard = response.json()
    assert dashboard["needs_setup"] is False
    assert dashboard["needs_account"] is False
    assert dashboard["kpis"]
    assert len(dashboard["upcoming"]) >= 5
