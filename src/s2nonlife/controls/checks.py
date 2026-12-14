"""Contrôles élémentaires sur les triangles (règles déclaratives YAML en phase 4)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np

from s2nonlife.reserving.triangle import Triangle


@dataclass(frozen=True)
class Finding:
    rule: str
    severity: Literal["info", "warning", "error"]
    message: str


def check_triangle(tri: Triangle, name: str = "triangle") -> list[Finding]:
    findings: list[Finding] = []
    known = tri.values[~tri.future_mask]
    if (known < 0).any():
        findings.append(Finding("non_negative", "error", f"{name} : valeurs cumulées négatives"))
    inc = tri.incremental()
    neg = int(np.nansum(inc[:, 1:] < 0))
    if neg:
        findings.append(
            Finding(
                "monotone",
                "warning",
                f"{name} : {neg} incréments négatifs (recours, annulations ?)",
            )
        )
    if (tri.latest <= 0).any():
        findings.append(
            Finding("latest_positive", "warning", f"{name} : diagonale nulle ou négative")
        )
    return findings
