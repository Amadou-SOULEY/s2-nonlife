import numpy as np
import pytest

from s2nonlife.reserving import Triangle, chain_ladder
from s2nonlife.reserving.tail import tail_from_published_be
from s2nonlife.technical_provisions.best_estimate import (
    best_estimate_from_chain_ladder,
    mid_year_discount,
)


def test_flows_sum_to_reserve(raa: Triangle) -> None:
    cl = chain_ladder(raa, tail_factor=1.05)
    be = best_estimate_from_chain_ladder(cl, np.zeros(40), ulae_rate=0.03)
    assert be.undiscounted == pytest.approx(cl.total_reserve * 1.03)
    assert be.total == pytest.approx(be.undiscounted)
    assert be.remaining()[0] == pytest.approx(be.undiscounted)


def test_first_calendar_year_is_next_diagonal(raa: Triangle) -> None:
    cl = chain_ladder(raa)
    be = best_estimate_from_chain_ladder(cl, np.zeros(40))
    n = raa.size
    expected = sum(cl.full[i, n - i] - cl.full[i, n - 1 - i] for i in range(1, n))
    assert be.cash_flows[0] == pytest.approx(expected)


def test_discounting_lowers_be(raa: Triangle) -> None:
    be = best_estimate_from_chain_ladder(chain_ladder(raa), np.full(40, 0.03))
    assert be.total < be.undiscounted
    assert mid_year_discount(np.array([0.04]))[0] == pytest.approx(1.04**-0.5)


def test_tail_from_published_be() -> None:
    assert tail_from_published_be(1_000.0, 50.0) == pytest.approx(1.05)
    with pytest.raises(ValueError):
        tail_from_published_be(0.0, 1.0)
