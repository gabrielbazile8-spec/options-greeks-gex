# Options Greeks & Dealer Gamma Exposure

*[Version française](README.fr.md)*

Two things in one small, tested Python project:
1. **A Black-Scholes-Merton library** for prices and Greeks, including the second-order Greeks **vanna** and **charm**. Each analytic formula is checked against a finite-difference derivative (18 unit tests).
2. **Dealer gamma and vanna exposure (GEX)** computed on a real SPY option chain: gamma by strike, the "zero-gamma" level, and what dealer hedging implies for market dynamics.

## 1. The Greeks
![Greeks](figures/greeks.png)

| Greek | Definition | Why it matters |
|---|---|---|
| Delta | ∂V/∂S | hedge ratio |
| Gamma | ∂²V/∂S² | how fast the hedge must be adjusted; peaks at the money near expiry |
| Vega | ∂V/∂σ | exposure to implied volatility |
| **Vanna** | ∂Δ/∂σ = ∂Vega/∂S | a change in implied vol forces delta re-hedging even if spot does not move |
| **Charm** | −∂Δ/∂T | delta drifts as time passes ("delta decay"), forcing hedges into expiry |

As expiry approaches, gamma, vanna and charm concentrate around the strike. That is why short-dated options dominate hedging flows.

**Testing.** For every Greek, the closed form is compared with a central finite difference of the price or of delta, for both calls and puts. Put-call parity, $C - P = Se^{-qT} - Ke^{-rT}$, and a textbook value (Hull) are checked too: `uv run pytest -q`.

## 2. Dealer gamma exposure on SPY
![GEX](figures/gex.png)

Snapshot at the close of **18 Dec 2026** (SPY 727.39, expiries within 45 days). Full output: [`results/summary.md`](results/summary.md).

| Metric | Value |
|---|---|
| Total dealer GEX | **+$2.78 bn** of delta per 1 % move |
| Zero-gamma level | **720.4** (1.0 % below spot) |
| Largest positive / negative strike | 750 / 700 |
| Share of GEX from the nearest expiry (21 Dec) | 32 % |
| Dealer vanna exposure | +$1.78 bn of delta per +1 vol point |

**Reading.** GEX is positive above roughly 720.4. Dealers who hedge would then sell into rallies and buy dips, which tends to **dampen** volatility. Below that level the sign flips: hedging chases the move and **amplifies** it. About a third of the exposure (32 %) sits in an expiry three days away, so the profile can change quickly after it rolls off.

### Method
- GEX per contract = Γ × S² × 1 % × 100 (multiplier) × open interest; vanna exposure = vanna × S × 1 vol pt × 100 × OI.
- **Positioning assumption:** dealers are long calls and short puts (customers buy both). This is the common public convention, **not observed data**. Real positioning (for example overwriting funds that sell calls) can reverse signs.
- The profile recomputes gamma at hypothetical spot levels, holding each strike's implied vol fixed ("sticky strike").
- Rate: 13-week T-bill yield (4.29 %, Yahoo ^IRX), used as an approximation of the risk-free rate.
- Dividend yield: 0. SPY went ex-dividend on 18 Dec 2026 ($2.337), and the next one (expected in March 2027: SPY pays quarterly) falls after every expiry studied, so no dividend is paid during the options' life.

### Limitations
- Yahoo Finance data are free, delayed and unofficial. Implied vols are Yahoo's own (methodology not documented), and some look stale. Filters: OI > 0, IV between 3 % and 200 %, strikes within ±20 % of spot. These filters exclude 18.6 % of open interest, almost all of it (18.57 pt) in strikes more than 20 % from spot, where gamma for expiries under 45 days is close to zero.
- Open interest is updated once a day, so intraday positioning changes are invisible.
- SPY options are American-style; they are priced here as European (Black-Scholes), a standard approximation for short-dated options on a non-dividend window.
- Only SPY options are included. SPX index options and S&P 500 futures options are not, so this is a partial picture of index hedging flows.

## Reproduce
```bash
uv sync
uv run pytest -q           # 18 tests
uv run python snapshot.py  # saves today's chain to data/ (optional: a snapshot is included)
uv run python analysis.py  # figures/ and results/summary.md from the latest snapshot
```
