"""Lecture des QRT publics d'une entité (SFCR) déposés dans ``data/public/``.

Fichiers attendus dans le dossier d'un exercice :

- ``s19_01_paid_incremental.csv`` : S.19.01.21.01, sinistres bruts payés non cumulés
  (origin, dev, value), développements numérotés à partir de 1 ;
- ``s19_01_be_by_origin.csv`` : S.19.01.21.04, BE sinistres brut actualisé par survenance
  (origin 0 = survenances antérieures au triangle) ;
- ``s05_s17_lines.csv`` : primes, sinistres (S.05.01) et provisions (S.17.01) par ligne ;
- ``qrt_figures.csv`` : chiffres clés de S.02.01, S.19.01, S.23.01 et S.25.01 ;
- ``rfr_illustrative.csv`` : piliers de la courbe de taux (maturity, rate).

Tous les montants sont en euros.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from s2nonlife.reserving.triangle import FloatArray, Triangle

LINE_COLUMNS = (
    "written_gross",
    "written_net",
    "earned_gross",
    "earned_net",
    "claims_gross",
    "be_premium_gross",
    "be_premium_net",
    "be_claims_gross",
    "be_claims_net",
    "risk_margin",
)


@dataclass(frozen=True)
class PublicQrt:
    """Données publiques d'un exercice, prêtes pour les calculs."""

    triangle: Triangle
    paid_incremental: pd.DataFrame
    be_by_origin: pd.Series
    be_prior_years: float
    lines: pd.DataFrame
    figures: dict[str, float]
    curve_pillars: pd.Series

    def figure(self, key: str) -> float:
        if key not in self.figures:
            raise KeyError(f"chiffre QRT absent de qrt_figures.csv : {key}")
        return self.figures[key]

    def spot_curve(self, n: int) -> FloatArray:
        """Taux au comptant pour les maturités 1..n, interpolés linéairement entre piliers."""
        x = self.curve_pillars.index.to_numpy(dtype=np.float64)
        y = self.curve_pillars.to_numpy(dtype=np.float64)
        return np.asarray(np.interp(np.arange(1, n + 1, dtype=np.float64), x, y))


def load_public_qrt(directory: Path | str, rfr_file: str = "rfr_illustrative.csv") -> PublicQrt:
    d = Path(directory)
    paid = pd.read_csv(d / "s19_01_paid_incremental.csv")
    tri = Triangle.from_long(paid, cumulative=False)
    be = pd.read_csv(d / "s19_01_be_by_origin.csv").set_index("origin")["be_gross"]
    be = be.astype(float)
    prior = float(be.loc[0]) if 0 in be.index else 0.0
    be_origin = be.drop(index=0, errors="ignore")
    lines = pd.read_csv(d / "s05_s17_lines.csv").set_index("line")
    missing = [c for c in LINE_COLUMNS if c not in lines.columns]
    if missing:
        raise ValueError(f"colonnes manquantes dans s05_s17_lines.csv : {missing}")
    fig = pd.read_csv(d / "qrt_figures.csv")
    figures = {str(k): float(v) for k, v in zip(fig["key"], fig["value"], strict=True)}
    curve = pd.read_csv(d / rfr_file).set_index("maturity")["rate"].astype(float).sort_index()
    return PublicQrt(
        triangle=tri,
        paid_incremental=paid,
        be_by_origin=be_origin,
        be_prior_years=prior,
        lines=lines,
        figures=figures,
        curve_pillars=curve,
    )
