"""Actualisation de flux annuels sur une courbe de taux au comptant."""

from __future__ import annotations

import numpy as np
import numpy.typing as npt

FloatArray = npt.NDArray[np.float64]


def discount_factors(spot_rates: FloatArray, mid_year: bool = True) -> FloatArray:
    """Facteurs d'actualisation pour des maturités 1..n (taux annuels composés).

    ``mid_year`` actualise chaque flux en milieu d'année (convention usuelle pour
    des paiements de sinistres répartis dans l'année) en interpolant log-linéairement.
    """
    rates = np.asarray(spot_rates, dtype=np.float64)
    t = np.arange(1, rates.size + 1, dtype=np.float64)
    df_end = (1.0 + rates) ** (-t)
    if not mid_year:
        return df_end
    df_prev = np.concatenate(([1.0], df_end[:-1]))
    return np.sqrt(df_prev * df_end)


def present_value(cash_flows: FloatArray, spot_rates: FloatArray, mid_year: bool = True) -> float:
    cf = np.asarray(cash_flows, dtype=np.float64)
    if cf.size > len(spot_rates):
        raise ValueError("la courbe est plus courte que l'échéancier")
    return float((cf * discount_factors(spot_rates[: cf.size], mid_year)).sum())
