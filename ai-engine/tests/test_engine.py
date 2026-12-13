"""Unit + API tests for the SpendMind AI engine (no network, no real models)."""

import numpy as np
import pytest
from fastapi.testclient import TestClient

import main
from routes import train as train_route, analyze as analyze_route

client = TestClient(main.app)

UID = "64b7f0c2a1b2c3d4e5f60718"
BUDGETS = dict(monthly_budget=30000, monthly_income=60000)


@pytest.fixture(autouse=True)
def isolated_models_dir(tmp_path, monkeypatch):
    """Never write test models into the real saved_models folder."""
    monkeypatch.setattr(train_route, "MODELS_DIR", str(tmp_path))
    monkeypatch.setattr(analyze_route, "MODELS_DIR", str(tmp_path))
    analyze_route._model_cache.clear()


def _expenses(n, amount=300.0):
    return [{"amount": amount + (i % 5) * 20, "category": "food",
             "date": f"2026-11-{(i % 28) + 1:02d}"} for i in range(n)]


def test_health():
    r = client.get("/")
    assert r.status_code == 200 and r.json()["status"] == "ok"


def test_cold_start_flags_large_spend_against_budget():
    body = {"user_id": UID, "expense": {"amount": 20000, "category": "shopping", "date": "2026-11-05"},
            "total_expense_count": 0, **BUDGETS}
    data = client.post("/analyze", json=body).json()
    assert data["is_anomaly"] is True
    assert data["method"] == "cold_start_budget"


def test_cold_start_normal_spend_is_not_flagged():
    body = {"user_id": UID, "expense": {"amount": 150, "category": "food", "date": "2026-11-05"},
            "total_expense_count": 0, **BUDGETS}
    assert client.post("/analyze", json=body).json()["is_anomaly"] is False


def test_cold_start_uses_category_history_when_available():
    history = _expenses(5, amount=100.0)
    body = {"user_id": UID, "expense": {"amount": 1000, "category": "food", "date": "2026-11-05"},
            "history": history, "total_expense_count": 5, **BUDGETS}
    data = client.post("/analyze", json=body).json()
    assert data["method"] == "cold_start_history" and data["is_anomaly"] is True


def test_train_requires_ten_expenses():
    r = client.post("/train", json={"user_id": UID, "expenses": _expenses(5), **BUDGETS})
    assert r.status_code == 400


def _realistic_expenses(n=60):
    """Noisy, log-normally distributed spend (roughly 50-800), like real data."""
    rng = np.random.default_rng(7)
    cats = ["food", "transport", "shopping", "entertainment", "utilities"]
    return [{"amount": float(round(rng.lognormal(5.5, 0.6), 2)), "category": cats[i % 5],
             "date": f"2026-11-{(i % 28) + 1:02d}"} for i in range(n)]


def test_train_then_analyze_uses_ml_path():
    expenses = _realistic_expenses()
    r = client.post("/train", json={"user_id": UID, "expenses": expenses, **BUDGETS})
    assert r.status_code == 200 and r.json()["status"] == "trained"

    def analyze(amount):
        body = {"user_id": UID, "expense": {"amount": amount, "category": "food", "date": "2026-11-20"},
                "history": expenses, "total_expense_count": len(expenses), **BUDGETS}
        return client.post("/analyze", json=body).json()

    assert analyze(25000)["method"] == "ml"
    assert analyze(25000)["is_anomaly"] is True
    assert analyze(250)["is_anomaly"] is False


@pytest.mark.parametrize("bad_id", ["../../etc/passwd", "a/b", "a\b", "x" * 65, "", "a.b"])
def test_user_id_cannot_escape_models_dir(bad_id):
    r = client.post("/train", json={"user_id": bad_id, "expenses": _expenses(12), **BUDGETS})
    assert r.status_code == 422


def test_forecast_with_no_data_uses_budget():
    data = client.post("/forecast", json={"user_id": UID, "daily_totals": [], **BUDGETS}).json()
    assert data["method"] == "budget"
    assert len(data["forecast"]) == 7


def test_forecast_with_some_data_uses_bayesian():
    days = [{"ds": f"2026-11-{d:02d}", "y": 500.0} for d in range(1, 8)]
    data = client.post("/forecast", json={"user_id": UID, "daily_totals": days, **BUDGETS}).json()
    assert data["method"] == "bayesian" and data["days_of_data"] == 7


def test_summary_totals():
    body = {"user_id": UID, "expenses": [
        {"amount": 100, "category": "food", "date": "2026-11-01"},
        {"amount": 300, "category": "travel", "date": "2026-11-02"}], **BUDGETS}
    data = client.post("/summary", json=body).json()
    assert data["monthly_total"] == 400
    assert data["highest_expense"] == 300


def test_api_key_enforced_when_configured(monkeypatch):
    monkeypatch.setenv("AI_ENGINE_API_KEY", "s3cret")
    assert client.get("/").status_code == 401
    assert client.get("/", headers={"X-API-Key": "wrong"}).status_code == 401
    assert client.get("/", headers={"X-API-Key": "s3cret"}).status_code == 200
