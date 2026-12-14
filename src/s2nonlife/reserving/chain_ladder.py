"""Chain Ladder à facteurs moyens pondérés par les volumes."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from s2nonlife.reserving.triangle import FloatArray, Triangle


@dataclass(frozen=True)
class ChainLadderResult:
    triangle: Triangle
    factors: FloatArray  # f_k, k = 0..n-2 (lien colonne k -> k+1)
    tail_factor: float
    full: FloatArray  # triangle complété (carré)
    ultimate: FloatArray
    reserve: FloatArray  # IBNR au sens large : ultime - dernière diagonale

    @property
    def total_reserve(self) -> float:
        return float(self.reserve.sum())

    def summary(self) -> pd.DataFrame:
        return pd.DataFrame(
            {"latest": self.triangle.latest, "ultimate": self.ultimate, "reserve": self.reserve},
            index=pd.Index(self.triangle.origins, name="origin"),
        )


def development_factors(tri: Triangle) -> FloatArray:
    c = tri.values
    n = tri.size
    factors = np.empty(n - 1)
    for k in range(n - 1):
        rows = slice(0, n - 1 - k)
        denom = c[rows, k].sum()
        if denom <= 0:
            raise ValueError(f"somme nulle ou négative au développement {k + 1}")
        factors[k] = c[rows, k + 1].sum() / denom
    return factors


def project(tri: Triangle, factors: FloatArray) -> FloatArray:
    full = tri.values.copy()
    n = tri.size
    for i in range(n):
        for k in range(n - 1 - i, n - 1):
            full[i, k + 1] = full[i, k] * factors[k]
    return full


def chain_ladder(tri: Triangle, tail_factor: float = 1.0) -> ChainLadderResult:
    factors = development_factors(tri)
    full = project(tri, factors)
    ultimate = full[:, -1] * tail_factor
    return ChainLadderResult(
        triangle=tri,
        factors=factors,
        tail_factor=tail_factor,
        full=full,
        ultimate=ultimate,
        reserve=ultimate - tri.latest,
    )
