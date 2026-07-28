"""Full Flask flow, with app._get_positions monkeypatched to a canned list
instead of a live Alpaca connection -- same swappable-seam pattern noted in
app.py's docstring for that function.
"""
import pytest

import app


@pytest.fixture
def client():
    app.app.testing = True
    return app.app.test_client()


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json() == {"status": "healthy"}


def test_api_exposure_reflects_positions(client, monkeypatch):
    monkeypatch.setattr(app, "_get_positions", lambda: [
        {"symbol": "SPY", "market_value": 5000.0},
        {"symbol": "AAPL", "market_value": 2000.0},
    ])
    monkeypatch.setattr(app, "MAX_CORRELATED_USD", 10000.0)
    monkeypatch.setattr(app, "CORRELATED_GROUP", {"SPY", "QQQ", "IWM"})

    response = client.get("/api/exposure")
    data = response.get_json()

    assert response.status_code == 200
    assert data["total_usd"] == pytest.approx(5000.0)
    assert data["status"] == "OK"
    assert [b["symbol"] for b in data["breakdown"]] == ["SPY"]


def test_api_exposure_breach_status(client, monkeypatch):
    monkeypatch.setattr(app, "_get_positions", lambda: [{"symbol": "SPY", "market_value": 10000.0}])
    monkeypatch.setattr(app, "MAX_CORRELATED_USD", 10000.0)
    monkeypatch.setattr(app, "CORRELATED_GROUP", {"SPY", "QQQ", "IWM"})

    response = client.get("/api/exposure")
    assert response.get_json()["status"] == "BREACH"


def test_dashboard_renders(client, monkeypatch):
    monkeypatch.setattr(app, "_get_positions", lambda: [])
    response = client.get("/")
    assert response.status_code == 200
    assert b"Correlated Exposure" in response.data
    assert b"/api/exposure" in response.data
