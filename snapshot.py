"""Save a dated snapshot of the SPY option chain (expiries within 45 days) to data/.

Source: Yahoo Finance via yfinance (free, delayed, unofficial). Open interest is updated
once a day by OCC; implied vols are Yahoo's, computed from last prices. A snapshot is
saved so that the analysis stays reproducible after the market moves.

Run:  uv run python snapshot.py
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import yfinance as yf

TICKER = "SPY"
MAX_DAYS = 45
NY = ZoneInfo("America/New_York")
ROOT = Path(__file__).parent

t = yf.Ticker(TICKER)
hist = t.history(period="5d")
spot = float(hist["Close"].iloc[-1])
asof = hist.index[-1].tz_convert(NY).replace(hour=16, minute=0)  # last close
irx = yf.Ticker("^IRX").history(period="5d")["Close"].iloc[-1] / 100  # 13-week T-bill yield

rows = []
for exp in t.options:
    expiry = datetime.fromisoformat(exp).replace(hour=16, tzinfo=NY)
    days = (expiry - asof).total_seconds() / 86400
    if days <= 0 or days > MAX_DAYS:
        continue
    ch = t.option_chain(exp)
    for kind, df in (("call", ch.calls), ("put", ch.puts)):
        rows.append(pd.DataFrame({
            "kind": kind, "expiry": exp, "T": days / 365.0,
            "strike": df["strike"], "iv": df["impliedVolatility"], "oi": df["openInterest"],
            "bid": df["bid"], "ask": df["ask"],
        }))

chain = pd.concat(rows, ignore_index=True)
chain.attrs = {}
out = ROOT / "data" / f"{TICKER}_{asof:%Y-%m-%d}.csv"
out.parent.mkdir(exist_ok=True)
meta = f"# ticker={TICKER} asof={asof.isoformat()} spot={spot:.4f} rate_13w_tbill={irx:.5f}\n"
out.write_text(meta + chain.to_csv(index=False))
print(f"Saved {len(chain)} contracts, spot {spot:.2f}, 13w T-bill {irx:.3%} -> {out}")
