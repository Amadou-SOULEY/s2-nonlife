import numpy as np
import pandas as pd
import pytest

from s2nonlife.balance_sheet.own_funds import eligible_own_funds
from s2nonlife.config import (
    BscrCorrelation,
    OperationalParams,
    PremiumReserveSigma,
    TieringParams,
)
from s2nonlife.scr.aggregation import bscr, lac_deferred_taxes, operational_risk
from s2nonlife.scr.premium_reserve import (
    implied_premium_reserve,
    nonlife_module,
    premium_reserve_risk,
    premium_volume,
)

SIGMAS = {
    "a": PremiumReserveSigma(segment=1, premium=0.10, reserve=0.09),
    "b": PremiumReserveSigma(segment=2, premium=0.08, reserve=0.08),
}
CORR = [[1.0, 0.5], [0.5, 1.0]]


def test_single_segment_formula() -> None:
    vol = pd.DataFrame({"volume_premium": [100.0], "volume_reserve": [200.0]}, index=["a"])
    res = premium_reserve_risk(vol, SIGMAS, CORR)
    expected = np.sqrt(10**2 + 2 * 0.5 * 10 * 18 + 18**2) / 300
    assert res.sigma == pytest.approx(expected)
    assert res.scr == pytest.approx(3 * expected * 300)


def test_diversification_lowers_sigma() -> None:
    vol = pd.DataFrame(
        {"volume_premium": [100.0, 100.0], "volume_reserve": [100.0, 100.0]}, index=["a", "b"]
    )
    res = premium_reserve_risk(vol, SIGMAS, CORR)
    assert res.sigma < float((res.table["sigma"] * res.table["sigma_x_volume"]).sum())
    assert res.sigma < float(res.table["sigma"].max())


def test_unknown_line_raises() -> None:
    vol = pd.DataFrame({"volume_premium": [1.0], "volume_reserve": [1.0]}, index=["z"])
    with pytest.raises(KeyError):
        premium_reserve_risk(vol, SIGMAS, CORR)


def test_premium_volume() -> None:
    assert premium_volume(120.0, 100.0) == 120.0
    assert premium_volume(-5.0, -1.0) == 0.0


def test_implied_pr_inverts_module() -> None:
    module = nonlife_module(600.0, 150.0)
    assert implied_premium_reserve(module, 150.0) == pytest.approx(600.0)


def test_bscr_and_operational() -> None:
    corr = BscrCorrelation(modules=["x", "y"], matrix=[[1.0, 0.0], [0.0, 1.0]])
    assert bscr({"x": 3.0, "y": 4.0}, corr) == pytest.approx(5.0)
    op = operational_risk(100.0, 1_000.0, 500.0, 0.0, OperationalParams())
    assert op.op_premiums == pytest.approx(30.0)
    assert op.value == pytest.approx(30.0)  # plafond 30 % du BSCR = 30
    assert lac_deferred_taxes(100.0, 10.0, 0.25, 20.0) == pytest.approx(-20.0)
    assert lac_deferred_taxes(100.0, 10.0, 0.25, 1_000.0) == pytest.approx(-27.5)


def test_tiering_limits() -> None:
    of = eligible_own_funds(100.0, 40.0, 30.0, 100.0, TieringParams())
    assert of.tier2 == 40.0
    assert of.tier3 == pytest.approx(10.0)  # 50 % du SCR moins le niveau 2
    assert of.ratio == pytest.approx(1.5)
