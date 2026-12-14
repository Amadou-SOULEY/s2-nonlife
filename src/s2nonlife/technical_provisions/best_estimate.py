"""Best Estimate de sinistres à partir d'un Chain Ladder.

Les paiements futurs de la cellule (i, k) tombent l'année calendaire future
t = rang(i) + k - (n + 1) (rang et k comptés à partir de 1, n = taille du triangle) ;
t <= 0 désigne le passé.
La queue (ultime - projeté au dernier développement) est payée un an après le
dernier développement. Les frais de gestion des sinistres (ULAE) sont un pourcentage
des paiements. L'actualisation se fait en milieu d'année : facteur (1 + r_t)^-(t - 0,5).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import numpy.typing as npt
import pandas as pd

from s2nonlife.reserving.chain_ladder import ChainLadderResult
from s2nonlife.reserving.triangle import FloatArray


@dataclass(frozen=True)
class BestEstimateResult:
    future_payments: FloatArray  # origines x (développements + queue), sans frais
    calendar_year: npt.NDArray[np.int64]  # année calendaire future de chaque cellule
    cash_flows: FloatArray  # flux par année calendaire t = 1..T, frais inclus
    discount: FloatArray  # facteurs d'actualisation par année calendaire
    be_by_origin: FloatArray  # BE actualisé frais inclus par origine
    origins: tuple[int, ...]
    ulae_rate: float

    @property
    def undiscounted(self) -> float:
        return float(self.cash_flows.sum())

    @property
    def total(self) -> float:
        return float((self.cash_flows * self.discount).sum())

    @property
    def duration(self) -> float:
        t = np.arange(1, self.cash_flows.size + 1) - 0.5
        pv = self.cash_flows * self.discount
        return float((t * pv).sum() / pv.sum())

    def remaining(self) -> FloatArray:
        """Flux non actualisés restant à payer au début de chaque année t = 0..T-1."""
        return np.asarray(self.cash_flows[::-1].cumsum()[::-1], dtype=np.float64)

    def schedule(self) -> pd.DataFrame:
        t = np.arange(1, self.cash_flows.size + 1)
        return pd.DataFrame(
            {
                "flux": self.cash_flows,
                "facteur_actualisation": self.discount,
                "flux_actualise": self.cash_flows * self.discount,
                "reste_a_payer_debut": self.remaining(),
            },
            index=pd.Index(t, name="t"),
        )


def mid_year_discount(spot_rates: FloatArray) -> FloatArray:
    rates = np.asarray(spot_rates, dtype=np.float64)
    t = np.arange(1, rates.size + 1, dtype=np.float64)
    return np.asarray((1.0 + rates) ** (-(t - 0.5)))


def best_estimate_from_chain_ladder(
    cl: ChainLadderResult, spot_rates: FloatArray, ulae_rate: float = 0.0
) -> BestEstimateResult:
    tri = cl.triangle
    n = tri.size
    full = cl.full
    payments = np.zeros((n, n + 1))
    cal = np.zeros((n, n + 1), dtype=np.int64)
    future = tri.future_mask
    for i in range(n):
        for k in range(n):
            cal[i, k] = (i + 1) + (k + 1) - (n + 1)
            if future[i, k]:
                payments[i, k] = full[i, k] - full[i, k - 1]
        cal[i, n] = i + 1
        payments[i, n] = cl.ultimate[i] - full[i, n - 1]
    horizon = int(cal.max())
    if len(spot_rates) < horizon:
        raise ValueError(f"la courbe doit couvrir {horizon} ans")
    discount = mid_year_discount(np.asarray(spot_rates[:horizon], dtype=np.float64))
    flows = np.zeros(horizon)
    for t in range(1, horizon + 1):
        flows[t - 1] = payments[cal == t].sum() * (1.0 + ulae_rate)
    cell_df = np.where(cal >= 1, discount[np.clip(cal, 1, horizon) - 1], 0.0)
    by_origin = (payments * cell_df).sum(axis=1) * (1.0 + ulae_rate)
    return BestEstimateResult(
        future_payments=payments,
        calendar_year=cal,
        cash_flows=flows,
        discount=discount,
        be_by_origin=np.asarray(by_origin, dtype=np.float64),
        origins=tri.origins,
        ulae_rate=ulae_rate,
    )
