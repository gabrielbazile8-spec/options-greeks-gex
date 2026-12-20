"""Black-Scholes-Merton pricing and Greeks (European options, continuous dividend yield q).

Conventions
- S spot, K strike, T time to expiry in years, r risk-free rate, q dividend yield, sigma volatility
  (all rates and vols as decimals: 0.04, 0.20).
- theta and charm are per year, for the passage of time (dT = -dt).
- vega and vanna are per 1.00 of volatility; divide by 100 for "per vol point".
All functions are vectorised with numpy.
"""
from __future__ import annotations

import numpy as np
from scipy.stats import norm

N = norm.cdf
n = norm.pdf


def _d1_d2(S, K, T, r, q, sigma):
    S, K, T, sigma = (np.asarray(x, dtype=float) for x in (S, K, T, sigma))
    vsqt = sigma * np.sqrt(T)
    d1 = (np.log(S / K) + (r - q + 0.5 * sigma**2) * T) / vsqt
    return d1, d1 - vsqt


def _sign(kind):
    if kind not in ("call", "put"):
        raise ValueError("kind must be 'call' or 'put'")
    return 1.0 if kind == "call" else -1.0


def price(S, K, T, r, q, sigma, kind="call"):
    w = _sign(kind)
    d1, d2 = _d1_d2(S, K, T, r, q, sigma)
    return w * (S * np.exp(-q * T) * N(w * d1) - K * np.exp(-r * T) * N(w * d2))


def delta(S, K, T, r, q, sigma, kind="call"):
    w = _sign(kind)
    d1, _ = _d1_d2(S, K, T, r, q, sigma)
    return w * np.exp(-q * T) * N(w * d1)


def gamma(S, K, T, r, q, sigma):
    """Same for calls and puts: d(delta)/dS."""
    d1, _ = _d1_d2(S, K, T, r, q, sigma)
    return np.exp(-q * T) * n(d1) / (S * sigma * np.sqrt(T))


def vega(S, K, T, r, q, sigma):
    """Same for calls and puts: d(price)/d(sigma)."""
    d1, _ = _d1_d2(S, K, T, r, q, sigma)
    return S * np.exp(-q * T) * n(d1) * np.sqrt(T)


def theta(S, K, T, r, q, sigma, kind="call"):
    """Change in price as one year passes (usually negative for long options)."""
    w = _sign(kind)
    d1, d2 = _d1_d2(S, K, T, r, q, sigma)
    decay = -S * np.exp(-q * T) * n(d1) * sigma / (2 * np.sqrt(T))
    return decay - w * r * K * np.exp(-r * T) * N(w * d2) + w * q * S * np.exp(-q * T) * N(w * d1)


def vanna(S, K, T, r, q, sigma):
    """d(delta)/d(sigma) = d(vega)/dS. Same for calls and puts."""
    d1, d2 = _d1_d2(S, K, T, r, q, sigma)
    return -np.exp(-q * T) * n(d1) * d2 / sigma


def charm(S, K, T, r, q, sigma, kind="call"):
    """Change in delta as one year passes ("delta decay"), i.e. -d(delta)/dT."""
    w = _sign(kind)
    d1, d2 = _d1_d2(S, K, T, r, q, sigma)
    sqt = np.sqrt(T)
    common = np.exp(-q * T) * n(d1) * (2 * (r - q) * T - d2 * sigma * sqt) / (2 * T * sigma * sqt)
    return w * q * np.exp(-q * T) * N(w * d1) - common
