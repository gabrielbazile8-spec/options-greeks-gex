import numpy as np
import pandas as pd
import pytest

from greeks_gex import bs
from greeks_gex.gex import exposures, gex_profile, zero_gamma_level


def _chain():
    return pd.DataFrame({
        "kind": ["call", "put"],
        "strike": [110.0, 90.0],
        "T": [0.1, 0.1],
        "iv": [0.2, 0.2],
        "oi": [1000, 1000],
    })


def test_single_call_gex_formula():
    c = exposures(_chain().iloc[[0]], spot=100, r=0.0, q=0.0)
    g = bs.gamma(100, 110, 0.1, 0.0, 0.0, 0.2)
    assert c["gex"].iloc[0] == pytest.approx(g * 100**2 * 0.01 * 100 * 1000)


def test_dealer_sign_convention_calls_positive_puts_negative():
    c = exposures(_chain(), spot=100, r=0.0, q=0.0)
    assert c.loc[c.kind == "call", "gex"].iloc[0] > 0
    assert c.loc[c.kind == "put", "gex"].iloc[0] < 0


def test_zero_gamma_between_put_and_call_walls():
    # Symmetric walls (put 90, call 110, same OI and IV): total GEX flips sign between them, near 100
    prof = gex_profile(_chain(), np.linspace(80, 120, 401), r=0.0, q=0.0)
    z = zero_gamma_level(prof)
    assert z is not None and 95 < z < 105


def test_zero_gamma_none_when_no_sign_change():
    prof = pd.Series([1.0, 2.0, 3.0], index=[1.0, 2.0, 3.0])
    assert zero_gamma_level(prof) is None
