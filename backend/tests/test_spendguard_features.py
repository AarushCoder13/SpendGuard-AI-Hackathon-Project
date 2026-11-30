from datetime import date
from .conftest import approve, option


def test_health_indicator_in_dashboard(client):
    dash = client.get("/api/dashboard").json()
    assert "health_indicator" in dash
    health = dash["health_indicator"]
    assert 0 <= health["score"] <= 100
    assert health["grade"] in {"A", "B", "C", "D"}
    assert health["status"]
    assert health["action_tip"]
    assert len(health["factors"]) > 0


def test_health_indicator_improves_after_overdraft_resolution(client):
    dash = client.get("/api/dashboard").json()
    initial_score = dash["health_indicator"]["score"]

    # Execute transfer to cover the shortfall
    opt = option(dash, "shortfall", "transfer")
    res = client.post("/api/actions/execute", json=approve(opt))
    assert res.status_code == 200

    after_dash = res.json()["dashboard"]
    improved_score = after_dash["health_indicator"]["score"]
    assert improved_score >= initial_score
    assert after_dash["health_indicator"]["grade"] in {"A", "B"}


def test_subscription_intelligence_metrics(client):
    dash = client.get("/api/dashboard").json()
    assert "subscription_intelligence" in dash
    subs = dash["subscription_intelligence"]

    assert subs["total_active"] >= 7
    assert subs["total_monthly"] > 0
    assert subs["total_annual"] > 0
    assert subs["anomalies_count"] >= 3  # StreamFlix hike, MusicWave dupe, FitPass unused
    assert subs["potential_savings_annual"] > 0

    # Verify items structure
    items = subs["items"]
    stream = next(item for item in items if item["id"] == "m_stream")
    assert "price_hike" in stream["flags"]

    music_dupe = next(item for item in items if item["id"] == "m_music2")
    assert "duplicate" in music_dupe["flags"]

    gym = next(item for item in items if item["id"] == "m_gym")
    assert "unused" in gym["flags"]


def test_transaction_history_structure(client):
    dash = client.get("/api/dashboard").json()
    assert "transactions" in dash
    txs = dash["transactions"]
    assert len(txs) > 0

    for tx in txs:
        assert tx["simulated"] is True
        assert "date" in tx
        assert "description" in tx
        assert "amount" in tx
        assert "account" in tx


def test_direct_dismiss_endpoint(client):
    dash = client.get("/api/dashboard").json()
    hike_alert = next(a for a in dash["alerts"] if a["type"] == "pricehike")

    res = client.post("/api/alerts/dismiss", json={"finding_id": hike_alert["id"]})
    assert res.status_code == 200
    after_dash = res.json()
    assert not any(a["id"] == hike_alert["id"] for a in after_dash["alerts"])


def test_both_health_endpoints(client):
    res_api = client.get("/api/health")
    assert res_api.status_code == 200
    assert res_api.json()["status"] == "ok"

    res_root = client.get("/health")
    assert res_root.status_code == 200
    assert res_root.json()["status"] == "ok"
    assert res_root.json()["app"] == "SpendGuard AI"
