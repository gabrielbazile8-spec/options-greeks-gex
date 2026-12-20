"""Dealer gamma exposure (GEX) and vanna exposure from an option chain.

Positioning assumption (the usual public convention, and a strong simplification):
customers are net long calls and net long puts, so dealers are SHORT puts and LONG calls.
-> dealer exposure = +1 x call open interest, -1 x put open interest.
Real dealer positioning is unknown: this gives a sign convention, not the truth.

Units
- GEX: change in dealers' delta, in dollars, for a 1 % move in the underlying.
  Per contract: gamma * S^2 * 0.01 * multiplier. Positive GEX means dealers who hedge
  sell into rallies and buy dips (dampening); negative means they chase moves (amplifying).
- Vanna exposure: change in dealers' delta, in dollars, for a +1 vol point move in implied vol.
  Per contract: vanna * S * 0.01 * multiplier.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import bs

MULTIPLIER = 100  # US equity options


def _dealer_sign(kind: pd.Series) -> np.ndarray:
    return np.where(kind == "call", 1.0, -1.0)


def exposures(chain: pd.DataFrame, spot: float, r: float, q: float) -> pd.DataFrame:
    """Add per-contract gamma/vanna and dealer GEX / vanna exposure columns.

    chain needs columns: kind ('call'/'put'), strike, T (years), iv (decimal), oi (open interest).
    """
    c = chain.copy()
    c["gamma"] = bs.gamma(spot, c["strike"], c["T"], r, q, c["iv"])
    c["vanna"] = bs.vanna(spot, c["strike"], c["T"], r, q, c["iv"])
    sign = _dealer_sign(c["kind"])
    c["gex"] = sign * c["gamma"] * spot**2 * 0.01 * MULTIPLIER * c["oi"]
    c["vanna_exp"] = sign * c["vanna"] * spot * 0.01 * MULTIPLIER * c["oi"]
    return c


def gex_profile(chain: pd.DataFrame, spots: np.ndarray, r: float, q: float) -> pd.Series:
    """Total dealer GEX if the underlying were at each hypothetical spot (implied vols held fixed by strike)."""
    sign = _dealer_sign(chain["kind"])
    out = []
    for s in spots:
        g = bs.gamma(s, chain["strike"].to_numpy(), chain["T"].to_numpy(), r, q, chain["iv"].to_numpy())
        out.append(np.sum(sign * g * s**2 * 0.01 * MULTIPLIER * chain["oi"].to_numpy()))
    return pd.Series(out, index=spots, name="total_gex")


def zero_gamma_level(profile: pd.Series) -> float | None:
    """Spot level where total GEX changes sign (linear interpolation); the crossing closest to the middle of the grid."""
    x, y = profile.index.to_numpy(dtype=float), profile.to_numpy()
    idx = np.where(np.sign(y[:-1]) != np.sign(y[1:]))[0]
    if len(idx) == 0:
        return None
    mid = x[len(x) // 2]
    i = idx[np.argmin(np.abs(x[idx] - mid))]
    return float(x[i] - y[i] * (x[i + 1] - x[i]) / (y[i + 1] - y[i]))
