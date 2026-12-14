"""Erreur de prédiction des réserves Chain Ladder (Mack, 1993).

Référence : T. Mack, « Distribution-free calculation of the standard error of
chain ladder reserve estimates », ASTIN Bulletin 23(2), 1993.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from s2nonlife.reserving.chain_ladder import ChainLadderResult, chain_ladder
from s2nonlife.reserving.triangle import FloatArray, Triangle


@dataclass(frozen=True)
class MackResult:
    cl: ChainLadderResult
    sigma2: FloatArray
    se_by_origin: FloatArray
    se_total: float

    @property
    def cv_total(self) -> float:
        return self.se_total / self.cl.total_reserve

    def summary(self) -> pd.DataFrame:
        out = self.cl.summary()
        out["mack_se"] = self.se_by_origin
        with np.errstate(divide="ignore", invalid="ignore"):
            out["cv"] = np.where(out["reserve"] > 0, out["mack_se"] / out["reserve"], np.nan)
        return out


def mack_sigma2(tri: Triangle, factors: FloatArray, extrapolate_last: bool = True) -> FloatArray:
    c = tri.values
    n = tri.size
    sigma2 = np.full(n - 1, np.nan)
    for k in range(n - 1):
        n_obs = n - 1 - k
        if n_obs < 2:
            continue
        rows = slice(0, n_obs)
        ratios = c[rows, k + 1] / c[rows, k]
        sigma2[k] = float((c[rows, k] * (ratios - factors[k]) ** 2).sum() / (n_obs - 1))
    if extrapolate_last and n >= 4:
        a, b = sigma2[n - 4], sigma2[n - 3]
        sigma2[n - 2] = min(b**2 / a, a, b)
    elif np.isnan(sigma2[-1]):
        sigma2[-1] = 0.0
    return sigma2


def mack(tri: Triangle, tail_factor: float = 1.0, extrapolate_last: bool = True) -> MackResult:
    if tail_factor != 1.0:
        raise NotImplementedError("erreur de Mack avec facteur de queue : prévu en phase 2")
    cl = chain_ladder(tri)
    f, full, n = cl.factors, cl.full, tri.size
    sigma2 = mack_sigma2(tri, f, extrapolate_last)
    col_sums = np.array([tri.values[: n - 1 - k, k].sum() for k in range(n - 1)])
    ult = full[:, -1]

    mse = np.zeros(n)
    for i in range(1, n):
        ks = range(n - 1 - i, n - 1)
        mse[i] = ult[i] ** 2 * sum(
            sigma2[k] / f[k] ** 2 * (1 / full[i, k] + 1 / col_sums[k]) for k in ks
        )

    total = mse.sum()
    for i in range(1, n):
        later = ult[i + 1 :].sum()
        param = sum(2 * sigma2[k] / f[k] ** 2 / col_sums[k] for k in range(n - 1 - i, n - 1))
        total += ult[i] * later * param

    return MackResult(
        cl=cl, sigma2=sigma2, se_by_origin=np.sqrt(mse), se_total=float(np.sqrt(total))
    )
