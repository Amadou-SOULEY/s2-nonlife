"""Marge de risque par coût du capital (article 37 du règlement 2015/35).

RM = CoC * somme_t  lambda(t) * SCR(t) / (1 + r_{t+1})^{t+1}

avec lambda(t) = 1 dans le régime actuel et max(decay^t, floor) dans le régime
révisé applicable au 30/01/2027 (règlement délégué 2026/269).
"""

from __future__ import annotations

import numpy as np
import numpy.typing as npt

from s2nonlife.config import RiskMarginParams

FloatArray = npt.NDArray[np.float64]


def lambda_factors(n: int, params: RiskMarginParams) -> FloatArray:
    t = np.arange(n, dtype=np.float64)
    if params.lambda_decay is None:
        return np.ones(n)
    floor = params.lambda_floor if params.lambda_floor is not None else 0.0
    return np.maximum(params.lambda_decay**t, floor)


def risk_margin(
    projected_scr: FloatArray, spot_rates: FloatArray, params: RiskMarginParams
) -> float:
    """``projected_scr[t]`` = SCR non couvrable en début d'année t (t = 0 à l'arrêté)."""
    scr = np.asarray(projected_scr, dtype=np.float64)
    n = scr.size
    if len(spot_rates) < n:
        raise ValueError("la courbe est plus courte que la projection des SCR")
    t = np.arange(1, n + 1, dtype=np.float64)
    df = (1.0 + np.asarray(spot_rates[:n], dtype=np.float64)) ** (-t)
    return float(params.cost_of_capital * (lambda_factors(n, params) * scr * df).sum())


def project_scr_by_driver(scr_0: float, driver: FloatArray) -> FloatArray:
    """Simplification 1 des orientations EIOPA : SCR(t) proportionnel au BE restant."""
    d = np.asarray(driver, dtype=np.float64)
    if d[0] <= 0:
        raise ValueError("le driver initial doit être positif")
    return np.asarray(scr_0 * d / d[0], dtype=np.float64)
