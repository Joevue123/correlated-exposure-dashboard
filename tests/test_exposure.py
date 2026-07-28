import pytest

import exposure


def test_only_correlated_group_tickers_counted():
    positions = [
        {"symbol": "SPY", "market_value": 5000.0},
        {"symbol": "AAPL", "market_value": 9000.0},
    ]
    report = exposure.compute_exposure(positions, {"SPY", "QQQ", "IWM"}, max_correlated_usd=10000.0)

    assert report["total_usd"] == pytest.approx(5000.0)
    assert [b["symbol"] for b in report["breakdown"]] == ["SPY"]


def test_short_position_counts_as_absolute_notional():
    positions = [{"symbol": "QQQ", "market_value": -3000.0}]
    report = exposure.compute_exposure(positions, {"SPY", "QQQ", "IWM"}, max_correlated_usd=10000.0)

    assert report["total_usd"] == pytest.approx(3000.0)
    assert report["breakdown"][0]["market_value_usd"] == pytest.approx(3000.0)


def test_breakdown_sorted_largest_first():
    positions = [
        {"symbol": "SPY", "market_value": 1000.0},
        {"symbol": "QQQ", "market_value": 5000.0},
        {"symbol": "IWM", "market_value": 2000.0},
    ]
    report = exposure.compute_exposure(positions, {"SPY", "QQQ", "IWM"}, max_correlated_usd=10000.0)

    assert [b["symbol"] for b in report["breakdown"]] == ["QQQ", "IWM", "SPY"]


def test_empty_positions_returns_zero_exposure():
    report = exposure.compute_exposure([], {"SPY", "QQQ", "IWM"}, max_correlated_usd=10000.0)

    assert report["total_usd"] == 0.0
    assert report["breakdown"] == []
    assert report["headroom_usd"] == pytest.approx(10000.0)
    assert report["status"] == "OK"


def test_headroom_floors_at_zero_when_over_limit():
    positions = [{"symbol": "SPY", "market_value": 15000.0}]
    report = exposure.compute_exposure(positions, {"SPY", "QQQ", "IWM"}, max_correlated_usd=10000.0)

    assert report["headroom_usd"] == 0.0


def test_status_ok_below_warn_threshold():
    positions = [{"symbol": "SPY", "market_value": 5000.0}]  # 50% of 10000
    report = exposure.compute_exposure(positions, {"SPY", "QQQ", "IWM"}, max_correlated_usd=10000.0)
    assert report["status"] == "OK"


def test_status_warning_at_warn_threshold():
    positions = [{"symbol": "SPY", "market_value": 7500.0}]  # 75% of 10000
    report = exposure.compute_exposure(positions, {"SPY", "QQQ", "IWM"}, max_correlated_usd=10000.0)
    assert report["status"] == "WARNING"


def test_status_breach_at_max():
    positions = [{"symbol": "SPY", "market_value": 10000.0}]  # 100% of 10000
    report = exposure.compute_exposure(positions, {"SPY", "QQQ", "IWM"}, max_correlated_usd=10000.0)
    assert report["status"] == "BREACH"


def test_pct_of_limit_zero_when_max_is_zero():
    positions = [{"symbol": "SPY", "market_value": 5000.0}]
    report = exposure.compute_exposure(positions, {"SPY", "QQQ", "IWM"}, max_correlated_usd=0.0)
    assert report["pct_of_limit"] == 0.0
