"""Greeks behaviour + dealer gamma / vanna exposure on the latest SPY snapshot in data/.

Run:  uv run python analysis.py            (English figures + results/summary.md)
      uv run python analysis.py --lang fr  (French figures in figures/fr/)
Outputs: figures/*.png and results/summary.md
"""
from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from greeks_gex import bs
from greeks_gex.gex import exposures, gex_profile, zero_gamma_level

ROOT = Path(__file__).parent
LANG = sys.argv[sys.argv.index("--lang") + 1] if "--lang" in sys.argv else "en"
FIG = ROOT / ("figures/fr" if LANG == "fr" else "figures")
FIG.mkdir(parents=True, exist_ok=True)
L = {
    "en": {"days": "{} days", "titles": ["Delta (call)", "Gamma", "Vanna: change in delta per +1 vol pt", "Charm (call): change in delta per day"],
           "xs": "spot (strike = 100)", "sup": "Black-Scholes Greeks: gamma, vanna and charm concentrate near the strike as expiry approaches",
           "g1": "SPY dealer gamma exposure by strike, expiries ≤ 45 days (close of {})", "y1": "$bn of delta per 1 % move",
           "spot": "spot", "g2": "Total dealer GEX if SPY moved to each level (implied vols held fixed by strike)", "x2": "SPY price",
           "y2": "$bn per 1 % move", "zg": "zero-gamma ≈ {:.1f}", "foot": "Assumption: dealers long calls, short puts. Data: Yahoo Finance (delayed, unofficial)."},
    "fr": {"days": "{} jours", "titles": ["Delta (call)", "Gamma", "Vanna : variation du delta pour +1 pt de vol", "Charm (call) : variation du delta par jour"],
           "xs": "cours du sous-jacent (strike = 100)", "sup": "Grecques de Black-Scholes : gamma, vanna et charm se concentrent près du strike à l'approche de l'échéance",
           "g1": "Exposition gamma des dealers sur SPY par strike, échéances ≤ 45 jours (clôture du {})", "y1": "Md$ de delta pour un mouvement de 1 %",
           "spot": "cours", "g2": "GEX total des dealers si SPY allait à chaque niveau (vol implicite fixe par strike)", "x2": "cours de SPY",
           "y2": "Md$ pour un mouvement de 1 %", "zg": "zero-gamma ≈ {:.1f}", "foot": "Hypothèse : dealers acheteurs des calls, vendeurs des puts. Données : Yahoo Finance (différé, non officiel)."},
}[LANG]
(ROOT / "results").mkdir(exist_ok=True)
# SPY went ex-dividend on 18 Dec 2026 ($2.337); the next is expected in March 2027 (quarterly), after every
# expiry studied here (<= 45 days). So no dividend falls inside the options life: q = 0.
Q = 0.0

# --- Part 1: how the Greeks behave (illustrative option, S = 100) -------------
S = np.linspace(70, 130, 400)
K, r, sig = 100.0, 0.04, 0.20
fig, axes = plt.subplots(2, 2, figsize=(11, 7))
for days, style in ((90, "-"), (30, "--"), (7, ":")):
    T = days / 365
    lab = L["days"].format(days)
    axes[0, 0].plot(S, bs.delta(S, K, T, r, 0, sig, "call"), style, label=lab)
    axes[0, 1].plot(S, bs.gamma(S, K, T, r, 0, sig), style, label=lab)
    axes[1, 0].plot(S, bs.vanna(S, K, T, r, 0, sig) / 100, style, label=lab)
    axes[1, 1].plot(S, bs.charm(S, K, T, r, 0, sig, "call") / 365, style, label=lab)
titles = L["titles"]
for ax, t in zip(axes.flat, titles):
    ax.set_title(t, fontsize=10)
    ax.axvline(K, color="grey", lw=0.5)
    ax.axhline(0, color="grey", lw=0.5)
    ax.set_xlabel(L["xs"])
axes[0, 0].legend(fontsize=8)
fig.suptitle(L["sup"], fontsize=11)
fig.tight_layout()
fig.savefig(FIG / "greeks.png", dpi=150)

# --- Part 2: dealer exposure on a real chain ---------------------------------
snap = sorted((ROOT / "data").glob("*.csv"))[-1]
meta = dict(kv.split("=") for kv in snap.read_text().splitlines()[0][2:].split())
spot, rate, asof = float(meta["spot"]), float(meta["rate_13w_tbill"]), meta["asof"][:10]
raw = pd.read_csv(snap, comment="#")

# Cleaning: open interest > 0, plausible vols, strikes within +/-20 % of spot
chain = raw[(raw.oi > 0) & raw.iv.between(0.03, 2.0) & raw.strike.between(0.8 * spot, 1.2 * spot)].copy()
excluded_oi_share = 1 - chain.oi.sum() / raw.oi.sum()

c = exposures(chain, spot, rate, Q)
by_strike = c.groupby("strike")[["gex", "vanna_exp"]].sum()
grid = np.linspace(0.9 * spot, 1.1 * spot, 201)
profile = gex_profile(chain, grid, rate, Q)
zg = zero_gamma_level(profile)
total_gex = c.gex.sum()
total_vanna = c.vanna_exp.sum()
call_wall = by_strike.gex.idxmax()
put_wall = by_strike.gex.idxmin()
by_expiry = c.groupby("expiry").gex.sum()
share_front = by_expiry.iloc[0] / total_gex if total_gex else np.nan

fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 8))
near = by_strike.loc[0.93 * spot: 1.07 * spot] / 1e9
ax1.bar(near.index, near.gex, width=1.0, color=np.where(near.gex >= 0, "tab:green", "tab:red"))
ax1.axvline(spot, color="black", lw=1, label=f"{L['spot']} {spot:.2f}")
ax1.set_title(L["g1"].format(asof))
ax1.set_ylabel(L["y1"])
ax1.legend(fontsize=8)
ax2.plot(profile.index, profile / 1e9, color="tab:blue")
ax2.axhline(0, color="grey", lw=0.6)
ax2.axvline(spot, color="black", lw=1, label=L["spot"])
if zg:
    ax2.axvline(zg, color="tab:red", ls="--", label=L["zg"].format(zg))
ax2.set_title(L["g2"])
ax2.set_xlabel(L["x2"])
ax2.set_ylabel(L["y2"])
ax2.legend(fontsize=8)
fig.text(0.01, 0.005, L["foot"], fontsize=7, color="grey")
fig.tight_layout()
fig.savefig(FIG / "gex.png", dpi=150)
if LANG != "en":
    print(f"French figures written to {FIG}")
    sys.exit()

zg_txt = f"{zg:.1f} ({(zg / spot - 1):+.1%} vs spot)" if zg else "none in ±10 %"
summary = f"""# Results (generated by analysis.py)

Snapshot: SPY, close of **{asof}**, spot **{spot:.2f}**, 13-week T-bill {rate:.2%}, dividend yield {Q:.1%} (SPY ex-dividend on 18 Dec 2026, next ex-date after all expiries studied).
Contracts kept: {len(chain)} of {len(raw)} (open interest excluded by the filters: {excluded_oi_share:.1%}).

| Metric | Value |
|---|---|
| Total dealer GEX | **${total_gex/1e9:+.2f} bn** of delta per 1 % move ({'positive: hedging dampens moves' if total_gex > 0 else 'negative: hedging amplifies moves'}) |
| Zero-gamma level | {zg_txt} |
| Largest positive-GEX strike ("call wall") | {call_wall:.0f} |
| Largest negative-GEX strike ("put wall") | {put_wall:.0f} |
| Share of total GEX from the nearest expiry ({by_expiry.index[0]}) | {share_front:.0%} |
| Total dealer vanna exposure | ${total_vanna/1e9:+.2f} bn of delta per +1 vol point |

How to read the vanna figure: if implied vol rises by 1 point, dealers' delta changes by that amount and they must
trade the opposite way to stay hedged. The sign rests on the same positioning assumption as GEX.
"""
(ROOT / "results/summary.md").write_text(summary)
print(summary)
