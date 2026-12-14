"""Validation contre les résultats publiés pour le triangle RAA.

Référence : Mack (1994) et R ChainLadder::MackChainLadder(RAA) :
réserve totale 52 135, erreur standard totale 26 909.
"""

import numpy as np
import pytest

from s2nonlife.reserving import Triangle, chain_ladder, mack

EXPECTED_SE = [0, 206, 623, 747, 1469, 2002, 2209, 5358, 6333, 24566]


def test_chain_ladder_total(raa: Triangle) -> None:
    assert chain_ladder(raa).total_reserve == pytest.approx(52135, abs=1)


def test_mack_by_origin(raa: Triangle) -> None:
    np.testing.assert_allclose(mack(raa).se_by_origin, EXPECTED_SE, atol=1)


def test_mack_total(raa: Triangle) -> None:
    assert mack(raa).se_total == pytest.approx(26909, abs=1)


def test_against_chainladder_package(raa: Triangle) -> None:
    """Le package Python chainladder extrapole le dernier sigma par régression log-linéaire
    par défaut (26 881) ; avec l'option « mack » il retrouve la formule de Mack (26 909)."""
    cl = pytest.importorskip("chainladder")
    dev = cl.Development(sigma_interpolation="mack").fit_transform(cl.load_sample("raa"))
    ref = float(cl.MackChainladder().fit(dev).total_mack_std_err_.values.squeeze())
    assert ref == pytest.approx(mack(raa).se_total, rel=1e-6)
