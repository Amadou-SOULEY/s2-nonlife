from s2nonlife.reporting.commentary import (
    comment_development_factors,
    comment_mack,
    comment_risk_margin,
)
from s2nonlife.reserving import Triangle, mack


def test_every_key_figure_is_commented(raa: Triangle) -> None:
    text = " ".join(comment_development_factors(mack(raa)) + comment_mack(mack(raa)))
    for figure in ("52 135", "26 909", "51,6 %", "3,00", "1990"):
        assert figure in text


def test_risk_margin_comment() -> None:
    text = " ".join(comment_risk_margin(100.0, 64.0))
    assert "36,0 %" in text
