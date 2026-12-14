"""Agrégation du SCR : BSCR, risque opérationnel, capacité d'absorption des impôts différés."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np

from s2nonlife.config import BscrCorrelation, OperationalParams


def bscr(modules: Mapping[str, float], corr: BscrCorrelation, intangible: float = 0.0) -> float:
    """BSCR = racine(x' Corr x) + risque des immobilisations incorporelles."""
    x = np.array([modules.get(m, 0.0) for m in corr.modules], dtype=np.float64)
    mat = np.asarray(corr.matrix, dtype=np.float64)
    return float(np.sqrt(x @ mat @ x) + intangible)


@dataclass(frozen=True)
class OperationalRisk:
    op_premiums: float
    op_provisions: float
    cap: float

    @property
    def value(self) -> float:
        return min(self.cap, max(self.op_premiums, self.op_provisions))


def operational_risk(
    bscr_value: float,
    earned_gross_nonlife: float,
    be_gross_nonlife: float,
    be_gross_life: float,
    params: OperationalParams,
) -> OperationalRisk:
    """Article 204 sans les termes de croissance des primes ni les unités de compte."""
    return OperationalRisk(
        op_premiums=params.premium_factor_nonlife * max(earned_gross_nonlife, 0.0),
        op_provisions=params.provision_factor_nonlife * max(be_gross_nonlife, 0.0)
        + params.provision_factor_life * max(be_gross_life, 0.0),
        cap=params.cap_bscr * bscr_value,
    )


def lac_deferred_taxes(bscr_value: float, op: float, tax_rate: float, dtl_cap: float) -> float:
    """LAC DT = -min(taux d'IS x (BSCR + Op), plafond de recouvrabilité).

    Le plafond retenu est le passif d'impôts différés net du bilan (test de recouvrabilité
    sans bénéfices futurs).
    """
    return -min(tax_rate * (bscr_value + op), max(dtl_cap, 0.0))
