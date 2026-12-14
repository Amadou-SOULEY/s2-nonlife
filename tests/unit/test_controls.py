from s2nonlife.controls.checks import check_triangle
from s2nonlife.reserving import Triangle


def test_raa_has_negative_increment_warning(raa: Triangle) -> None:
    rules = {f.rule for f in check_triangle(raa)}
    assert "monotone" in rules  # 1982 : 15 599 -> 15 496
    assert "non_negative" not in rules
