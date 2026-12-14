"""Validation de la chaîne sur les QRT publics d'Abeille IARD & Santé (SFCR 2025).

Les montants publiés viennent de S.02.01, S.19.01, S.23.01 et S.25.01. Les valeurs du
modèle (Chain Ladder, Mack, BE, marge de risque) sont aussi celles du classeur Excel
de reproduction : les deux implémentations doivent rester identiques.
"""

from pathlib import Path

import numpy as np
import pytest

from s2nonlife.analytics.public_entity import PublicEntityResults, analyse_public_entity
from s2nonlife.config import RiskMarginParams, load_regulation, load_settings
from s2nonlife.ingestion.qrt_public import load_public_qrt

M = 1e6


@pytest.fixture(scope="module")
def res() -> PublicEntityResults:
    root = Path(__file__).parents[2]
    settings = load_settings("2025Q4", root / "config")
    assert settings.closing.public_data is not None
    qrt = load_public_qrt(root / settings.closing.public_data.directory)
    revised = RiskMarginParams(
        **load_regulation(root / "config" / "regulation" / "sf_2027.yaml")["risk_margin"]
    )
    return analyse_public_entity(settings, qrt, revised)


def test_all_published_checks_pass(res: PublicEntityResults) -> None:
    failed = [c.name for c in res.checks if not c.ok]
    assert not failed, failed


def test_scr_reproduced_to_the_euro(res: PublicEntityResults) -> None:
    assert res.bscr == pytest.approx(916_953_540, abs=1)
    assert res.op.value == pytest.approx(73_038_969, abs=1)
    assert res.lac_dt == pytest.approx(-58_665_803, abs=1)
    assert res.scr == pytest.approx(931_326_706, abs=1)
    assert res.own_funds.total == pytest.approx(1_559_491_555, abs=1)
    assert res.own_funds.ratio == pytest.approx(1.6745, abs=1e-4)


def test_chain_ladder_and_tail(res: PublicEntityResults) -> None:
    assert res.tail == pytest.approx(1.07787, abs=1e-5)
    assert res.cl.factors[0] == pytest.approx(1.4615, abs=1e-4)
    assert res.cl.total_reserve / M == pytest.approx(2132.25, abs=0.01)
    assert float(res.cl.triangle.latest.sum()) / M == pytest.approx(9919.46, abs=0.01)


def test_mack(res: PublicEntityResults) -> None:
    assert res.mack.se_total / M == pytest.approx(68.48, abs=0.01)
    assert res.mack.cv_total == pytest.approx(0.0543, abs=1e-4)
    assert res.mack_implied_sigma == pytest.approx(0.0494, abs=1e-4)


def test_best_estimate(res: PublicEntityResults) -> None:
    assert res.be.total / M == pytest.approx(2034.65, abs=0.01)
    assert res.be.duration == pytest.approx(3.20, abs=0.01)
    assert res.be_ratio == pytest.approx(0.855, abs=1e-3)
    assert float(res.be_comparison.loc[2016, "ratio"]) == pytest.approx(1.02, abs=0.005)
    np.testing.assert_allclose(res.be.be_by_origin.sum(), res.be.total, rtol=1e-12)


def test_premium_reserve_and_usp(res: PublicEntityResults) -> None:
    assert res.nonlife_pr.scr / M == pytest.approx(745.94, abs=0.01)
    assert res.health_pr.scr / M == pytest.approx(52.11, abs=0.01)
    assert res.usp_min_reduction / M == pytest.approx(53.28, abs=0.01)
    assert res.implied_pr / M == pytest.approx(639.76, abs=0.01)


def test_risk_margin(res: PublicEntityResults) -> None:
    assert res.scr_reference / M == pytest.approx(830.50, abs=0.01)
    assert res.rm_model_current / M == pytest.approx(179.90, abs=0.01)
    assert res.rm_revised_change == pytest.approx(-0.278, abs=1e-3)
    assert res.rm_revised_estimate / M == pytest.approx(120.67, abs=0.01)
    assert res.own_funds_revised.ratio == pytest.approx(1.712, abs=1e-3)
