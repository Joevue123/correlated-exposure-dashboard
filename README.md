# Correlated Exposure Dashboard

Project #29 enforces a hard cap on combined SPY/QQQ/IWM exposure, but the first anyone
sees of that limit today is the block itself — there's no view of exposure building
up beforehand. This is a small Flask dashboard that polls live Alpaca positions and
shows exactly how much of that cap is currently used, with the same OK/WARNING/BREACH
staging Project #32 uses for drawdown.

Reads live positions from the same Alpaca paper account
[risk-pre-trade-checker](https://github.com/Joevue123/risk-pre-trade-checker)
(Project #29) protects — this repo never submits an order, only reads
`get_all_positions()`.

**Not in scope:** a real-time push. Alpaca positions don't stream, so "real time"
here means the frontend re-polls `/api/exposure` every few seconds
(`REFRESH_SECONDS`, default 5) rather than a WebSocket push like Project #07's
order-book-depth-visualizer, which streams trades/quotes that genuinely do arrive
as a live feed.

## Setup

```bash
cp .env.example .env   # fill in APCA_API_KEY_ID, APCA_API_SECRET_KEY
pip install -r requirements-dev.txt
```

## Usage

```bash
docker build -t correlated-exposure-dashboard .
docker run --rm -p 5000:5000 --env-file .env correlated-exposure-dashboard
```

Open `http://localhost:5000/` for the dashboard, or hit `/api/exposure` directly:

```bash
curl http://localhost:5000/api/exposure
```

```json
{
  "correlated_group": ["IWM", "QQQ", "SPY"],
  "breakdown": [{"symbol": "SPY", "market_value_usd": 5000.0}],
  "total_usd": 5000.0,
  "max_correlated_usd": 10000.0,
  "pct_of_limit": 50.0,
  "headroom_usd": 5000.0,
  "status": "OK"
}
```

`CORRELATED_GROUP` (default `SPY,QQQ,IWM`) and `RISK_MAX_CORRELATED_USD` (default
`ACCOUNT_SIZE * 0.40`, matching Project #29's own default) are both env-configurable
so this stays in sync if the risk checker's limits change.

## How it works

1. **`positions_source.py`** — `fetch_positions(trading_client)` maps a live Alpaca
   `TradingClient.get_all_positions()` result into plain `{"symbol", "market_value"}`
   dicts. No `alpaca-py` import here — a real position object already exposes those
   as plain attributes, same duck-typed boundary `risk-pre-trade-checker`'s
   `risk_check.check()` uses for the identical call.
2. **`exposure.py`** — pure logic, no I/O: filters positions down to the correlated
   group, sums absolute notional (a short counts the same as a long of the same
   size, matching Project #29's own `abs(float(p.market_value))` convention), and
   reports `pct_of_limit`, `headroom_usd`, and a `status` of `OK`/`WARNING`/`BREACH`
   (`WARNING` at 75% of the limit by default, `BREACH` at/beyond it — same
   warn/breach split as Project #32's `limits.py`).
3. **`app.py`** — Flask. `_get_positions()` is a thin, swappable seam: it lazily
   builds a real Alpaca `TradingClient` from `APCA_API_KEY_ID`/`APCA_API_SECRET_KEY`
   on first call, but tests monkeypatch the function directly rather than requiring
   a live connection, same role Project #21's `sor/adapters.py` plays at its own
   broker boundary. `/api/exposure` returns the report as JSON; `/` renders a
   dashboard that polls it every `REFRESH_SECONDS` and color-codes by status.

## Tests

```bash
pytest tests/ -v
```

- `test_exposure.py` — pure logic, no network: only correlated-group tickers
  counted, absolute notional for shorts, sort order, the zero-position and
  zero-limit edge cases, and all three status thresholds.
- `test_positions_source.py` — mapping against a fake Alpaca client/position (same
  `_FakeClient`/`_FakePosition` shape `risk-pre-trade-checker`'s demo uses),
  including the string-valued `market_value` real Alpaca responses return.
- `test_app.py` — full Flask flow via the test client, with `app._get_positions`
  monkeypatched to canned position lists: `/health`, `/api/exposure`'s JSON shape
  and values (including a real BREACH case), and that `/` renders with the polling
  endpoint wired in.

## Notes

- `pct_of_limit` and `status` are computed from `MAX_CORRELATED_USD`
  (`ACCOUNT_SIZE * 0.40` by default), not re-derived from Project #29's own env
  vars at runtime — if #29's `RISK_MAX_CORRELATED_USD` changes, this dashboard's
  `.env` needs the same update to stay in sync.
- A ticker outside `CORRELATED_GROUP` is excluded from the report entirely, not
  just from the total — `/api/exposure`'s `breakdown` only ever lists the
  correlated group's tickers.
