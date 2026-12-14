from pathlib import Path

from s2nonlife.config import load_regulation, load_settings


def test_load_settings(root: Path) -> None:
    s = load_settings("2025Q4", root / "config")
    assert s.regulation.risk_margin.cost_of_capital == 0.06
    assert s.regulation.nonlife_premium_reserve["motor_liability"].premium == 0.10
    assert len(s.config_hash) == 12


def test_revised_regime_inherits(root: Path) -> None:
    reg = load_regulation(root / "config" / "regulation" / "sf_2027.yaml")
    assert reg["risk_margin"]["cost_of_capital"] == 0.0475
    assert reg["nonlife_premium_reserve"]["fire_property"]["reserve"] == 0.10


def test_annex_ii_and_correlations(root: Path) -> None:
    s = load_settings("2025Q4", root / "config")
    reg = s.regulation
    assert reg.nonlife_premium_reserve["credit_suretyship"].premium == 0.19
    assert reg.nonlife_premium_reserve["legal_expenses"].reserve == 0.055
    assert reg.nonlife_premium_reserve["assistance"].reserve == 0.22
    corr = reg.nonlife_segment_correlation
    assert corr is not None and len(corr) == 12
    assert all(corr[i][j] == corr[j][i] for i in range(12) for j in range(12))
    assert reg.bscr_correlation is not None
    assert s.closing.public_data is not None
