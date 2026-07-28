"""Flask dashboard: how much of Project #29's correlated-exposure cap
(SPY/QQQ/IWM by default) is currently used up by live Alpaca positions.
Alpaca positions don't stream, so this polls -- the frontend re-hits
/api/exposure on a timer rather than pushing updates over a socket, unlike
Project #07's order-book-depth-visualizer.
"""
import os

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template_string

load_dotenv()

import exposure
import positions_source

CORRELATED_GROUP = {t.strip().upper() for t in os.getenv("CORRELATED_GROUP", "SPY,QQQ,IWM").split(",")}
ACCOUNT_SIZE = float(os.getenv("ACCOUNT_SIZE", "25000"))
MAX_CORRELATED_USD = float(os.getenv("RISK_MAX_CORRELATED_USD", str(ACCOUNT_SIZE * 0.40)))
REFRESH_SECONDS = int(os.getenv("REFRESH_SECONDS", "5"))

app = Flask(__name__)

_client = None


def _build_trading_client():
    from alpaca.trading.client import TradingClient

    return TradingClient(os.environ["APCA_API_KEY_ID"], os.environ["APCA_API_SECRET_KEY"], paper=True)


def _get_positions() -> list[dict]:
    """Thin, swappable seam -- tests monkeypatch this function directly
    instead of requiring a live Alpaca connection, same role Project #21's
    sor/adapters.py plays at its own broker boundary.
    """
    global _client
    if _client is None:
        _client = _build_trading_client()
    return positions_source.fetch_positions(_client)


@app.route("/health")
def health():
    return jsonify({"status": "healthy"})


@app.route("/api/exposure")
def api_exposure():
    positions = _get_positions()
    report = exposure.compute_exposure(positions, CORRELATED_GROUP, MAX_CORRELATED_USD)
    return jsonify(report)


DASHBOARD_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Correlated Exposure Dashboard</title>
<style>
  body { background:#0a0a0a; color:#ccc; font-family:monospace; padding:20px; }
  h1 { color:#00ffcc; font-size:1.1rem; }
  #status { font-size:1.4rem; margin:12px 0; }
  .OK { color:#4f8; } .WARNING { color:#fc4; } .BREACH { color:#f66; }
  #bar-track { background:#222; border:1px solid #333; height:22px; width:100%; max-width:520px; }
  #bar-fill { background:#4f8; height:100%; width:0%; transition:width .3s, background .3s; }
  table { border-collapse:collapse; margin-top:16px; width:100%; max-width:520px; }
  td, th { border:1px solid #333; padding:6px 12px; text-align:right; font-size:.85rem; }
  th { text-align:right; color:#888; text-transform:uppercase; font-size:.7rem; }
  td:first-child, th:first-child { text-align:left; }
  #meta { color:#888; font-size:.8rem; margin-top:8px; }
</style>
</head>
<body>
<h1>Correlated Exposure — {{ correlated_group }}</h1>
<div id="status">loading…</div>
<div id="bar-track"><div id="bar-fill"></div></div>
<div id="meta"></div>
<table id="breakdown">
<tr><th>Symbol</th><th>Market Value</th></tr>
</table>
<script>
async function refresh() {
  const res = await fetch("/api/exposure");
  const data = await res.json();

  const statusEl = document.getElementById("status");
  statusEl.textContent = data.status + " — $" + data.total_usd.toLocaleString(undefined, {maximumFractionDigits: 0})
    + " / $" + data.max_correlated_usd.toLocaleString(undefined, {maximumFractionDigits: 0})
    + " (" + data.pct_of_limit.toFixed(1) + "%)";
  statusEl.className = data.status;

  const fill = document.getElementById("bar-fill");
  fill.style.width = Math.min(data.pct_of_limit, 100) + "%";
  fill.style.background = data.status === "BREACH" ? "#f66" : data.status === "WARNING" ? "#fc4" : "#4f8";

  document.getElementById("meta").textContent =
    "Headroom: $" + data.headroom_usd.toLocaleString(undefined, {maximumFractionDigits: 0});

  const table = document.getElementById("breakdown");
  table.innerHTML = "<tr><th>Symbol</th><th>Market Value</th></tr>";
  for (const row of data.breakdown) {
    const tr = table.insertRow();
    tr.insertCell().textContent = row.symbol;
    tr.insertCell().textContent = "$" + row.market_value_usd.toLocaleString(undefined, {maximumFractionDigits: 0});
  }
  if (data.breakdown.length === 0) {
    const tr = table.insertRow();
    const td = tr.insertCell();
    td.colSpan = 2;
    td.textContent = "No open positions in the correlated group.";
  }
}

refresh();
setInterval(refresh, {{ refresh_seconds }} * 1000);
</script>
</body>
</html>"""


@app.route("/")
def dashboard():
    return render_template_string(
        DASHBOARD_TEMPLATE,
        correlated_group="/".join(sorted(CORRELATED_GROUP)),
        refresh_seconds=REFRESH_SECONDS,
    )


if __name__ == "__main__":
    from waitress import serve

    serve(app, host="0.0.0.0", port=int(os.getenv("PORT", 5000)))
