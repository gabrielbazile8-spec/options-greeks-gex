"""Every analytic Greek is checked against a finite-difference derivative of the price."""
import numpy as np
import pytest

from greeks_gex import bs

S, K, T, r, q, sig = 100.0, 105.0, 0.5, 0.04, 0.015, 0.22
h = 1e-4


def test_textbook_value():
    # Classic textbook example (Hull, Options, Futures & Other Derivatives): S=42, K=40, r=10%, sigma=20%, T=0.5 -> call 4.76, put 0.81
    assert bs.price(42, 40, 0.5, 0.10, 0.0, 0.20, "call") == pytest.approx(4.76, abs=0.005)
    assert bs.price(42, 40, 0.5, 0.10, 0.0, 0.20, "put") == pytest.approx(0.81, abs=0.005)


def test_put_call_parity():
    c = bs.price(S, K, T, r, q, sig, "call")
    p = bs.price(S, K, T, r, q, sig, "put")
    assert c - p == pytest.approx(S * np.exp(-q * T) - K * np.exp(-r * T), abs=1e-10)


@pytest.mark.parametrize("kind", ["call", "put"])
def test_delta(kind):
    fd = (bs.price(S + h, K, T, r, q, sig, kind) - bs.price(S - h, K, T, r, q, sig, kind)) / (2 * h)
    assert bs.delta(S, K, T, r, q, sig, kind) == pytest.approx(fd, abs=1e-6)


@pytest.mark.parametrize("kind", ["call", "put"])
def test_gamma(kind):
    fd = (bs.delta(S + h, K, T, r, q, sig, kind) - bs.delta(S - h, K, T, r, q, sig, kind)) / (2 * h)
    assert bs.gamma(S, K, T, r, q, sig) == pytest.approx(fd, abs=1e-6)


def test_vega():
    fd = (bs.price(S, K, T, r, q, sig + h) - bs.price(S, K, T, r, q, sig - h)) / (2 * h)
    assert bs.vega(S, K, T, r, q, sig) == pytest.approx(fd, abs=1e-5)


@pytest.mark.parametrize("kind", ["call", "put"])
def test_theta(kind):
    fd = -(bs.price(S, K, T + h, r, q, sig, kind) - bs.price(S, K, T - h, r, q, sig, kind)) / (2 * h)
    assert bs.theta(S, K, T, r, q, sig, kind) == pytest.approx(fd, abs=1e-5)


@pytest.mark.parametrize("kind", ["call", "put"])
def test_vanna_is_dDelta_dSigma(kind):
    fd = (bs.delta(S, K, T, r, q, sig + h, kind) - bs.delta(S, K, T, r, q, sig - h, kind)) / (2 * h)
    assert bs.vanna(S, K, T, r, q, sig) == pytest.approx(fd, abs=1e-6)


def test_vanna_is_also_dVega_dS():
    fd = (bs.vega(S + h, K, T, r, q, sig) - bs.vega(S - h, K, T, r, q, sig)) / (2 * h)
    assert bs.vanna(S, K, T, r, q, sig) == pytest.approx(fd, abs=1e-6)


@pytest.mark.parametrize("kind", ["call", "put"])
def test_charm(kind):
    fd = -(bs.delta(S, K, T + h, r, q, sig, kind) - bs.delta(S, K, T - h, r, q, sig, kind)) / (2 * h)
    assert bs.charm(S, K, T, r, q, sig, kind) == pytest.approx(fd, abs=1e-6)
