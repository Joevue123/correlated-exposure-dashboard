"""Maps live Alpaca positions into the plain shape `exposure.py` works
over. No `alpaca-py` import here -- a `TradingClient.get_all_positions()`
result already exposes `.symbol` and `.market_value` as plain attributes,
same duck-typed boundary `risk-pre-trade-checker`'s `risk_check.check()`
uses for the same call.
"""
from __future__ import annotations


def fetch_positions(trading_client) -> list[dict]:
    return [
        {"symbol": p.symbol, "market_value": float(p.market_value)}
        for p in trading_client.get_all_positions()
    ]
