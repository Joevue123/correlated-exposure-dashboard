"""Pure logic: how much of Project #29's correlated-exposure cap
(SPY/QQQ/IWM by default) is currently used up by open positions -- no
network/DB. Exposure is measured in absolute notional per ticker, same
convention as `risk-pre-trade-checker`'s `risk_check.py`
(`abs(float(p.market_value))`), so a short position counts toward the cap
exactly like a long one of the same size.
"""
from __future__ import annotations

# Status becomes WARNING once pct_of_limit crosses this fraction of 100,
# and BREACH at/beyond 100 -- same warn/breach split as Project #32's
# limits.py, just against the correlated-exposure cap instead of drawdown.
DEFAULT_WARN_RATIO = 0.75


def compute_exposure(
    positions: list[dict],
    correlated_group: set[str],
    max_correlated_usd: float,
    warn_ratio: float = DEFAULT_WARN_RATIO,
) -> dict:
    """positions: [{"symbol": ..., "market_value": ...}, ...] -- any position
    not in correlated_group is ignored entirely, not just excluded from the
    total.
    """
    breakdown = sorted(
        (
            {"symbol": p["symbol"], "market_value_usd": abs(p["market_value"])}
            for p in positions
            if p["symbol"] in correlated_group
        ),
        key=lambda b: b["market_value_usd"],
        reverse=True,
    )

    total_usd = sum(b["market_value_usd"] for b in breakdown)
    pct_of_limit = (total_usd / max_correlated_usd * 100) if max_correlated_usd > 0 else 0.0

    return {
        "correlated_group": sorted(correlated_group),
        "breakdown": breakdown,
        "total_usd": total_usd,
        "max_correlated_usd": max_correlated_usd,
        "pct_of_limit": pct_of_limit,
        "headroom_usd": max(max_correlated_usd - total_usd, 0.0),
        "status": _status(pct_of_limit, warn_ratio),
    }


def _status(pct_of_limit: float, warn_ratio: float) -> str:
    if pct_of_limit >= 100.0:
        return "BREACH"
    if pct_of_limit >= warn_ratio * 100.0:
        return "WARNING"
    return "OK"
