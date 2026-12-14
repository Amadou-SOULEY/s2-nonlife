import numpy as np
import pytest

from s2nonlife.config import RiskMarginParams
from s2nonlife.technical_provisions.discounting import discount_factors, present_value
from s2nonlife.technical_provisions.risk_margin import (
    lambda_factors,
    project_scr_by_driver,
    risk_margin,
)

CURRENT = RiskMarginParams(cost_of_capital=0.06)
REVISED = RiskMarginParams(cost_of_capital=0.0475, lambda_decay=0.96, lambda_floor=0.5)


def test_lambda_current_is_one() -> None:
    assert (lambda_factors(5, CURRENT) == 1).all()


def test_lambda_revised_floor_reached_year_17() -> None:
    lam = lambda_factors(30, REVISED)
    assert lam[0] == 1.0
    assert lam[16] > 0.5
    assert lam[17] == pytest.approx(0.5)


def test_risk_margin_zero_rates() -> None:
    scr = np.array([100.0, 50.0])
    assert risk_margin(scr, np.zeros(2), CURRENT) == pytest.approx(0.06 * 150)


def test_revised_regime_lowers_rm() -> None:
    scr = project_scr_by_driver(100.0, np.linspace(1.0, 0.05, 20))
    rates = np.full(20, 0.025)
    assert risk_margin(scr, rates, REVISED) < risk_margin(scr, rates, CURRENT)


def test_discounting() -> None:
    np.testing.assert_allclose(discount_factors(np.array([0.0, 0.0])), [1.0, 1.0])
    assert present_value(np.array([100.0]), np.array([0.05]), mid_year=False) == pytest.approx(
        100 / 1.05
    )
