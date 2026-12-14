"""Risque de primes et de réserves en Formule Standard (articles 115 à 117).

Pour chaque segment s :
    sigma_s = racine(sp² Vp² + 2 alpha sp sr Vp Vr + sr² Vr²) / (Vp + Vr)
puis sigma = racine(somme_st Corr(s,t) sigma_s V_s sigma_t V_t) / V
et SCR = 3 x sigma x V (diversification géographique ignorée).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

import numpy as np
import pandas as pd

from s2nonlife.config import PremiumReserveSigma
from s2nonlife.reserving.triangle import FloatArray


@dataclass(frozen=True)
class PremiumReserveResult:
    table: pd.DataFrame  # une ligne par segment : volumes, sigma, sigma x V
    sigma: float
    volume: float
    scr: float

    @property
    def mean_reserve_sigma(self) -> float:
        """σ réserve moyen pondéré par le volume de réserve."""
        vr = self.table["volume_reserve"]
        return float((self.table["sigma_reserve"] * vr).sum() / vr.sum())


def premium_volume(written_net: float, earned_net: float) -> float:
    """Volume de primes simplifié : max(primes émises nettes, primes acquises nettes).

    Le volume réglementaire ajoute la valeur actuelle des primes futures ; elle n'est pas
    publiée par ligne, on l'omet.
    """
    return max(written_net, earned_net, 0.0)


def premium_reserve_risk(
    volumes: pd.DataFrame,
    sigmas: Mapping[str, PremiumReserveSigma],
    correlation: Sequence[Sequence[float]],
    alpha: float = 0.5,
    multiplier: float = 3.0,
) -> PremiumReserveResult:
    """``volumes`` : index = ligne (clé de ``sigmas``), colonnes volume_premium, volume_reserve.

    Les lignes d'un même segment sont additionnées avant le calcul du σ combiné.
    """
    corr = np.asarray(correlation, dtype=np.float64)
    n_seg = corr.shape[0]
    vp = np.zeros(n_seg)
    vr = np.zeros(n_seg)
    sp = np.zeros(n_seg)
    sr = np.zeros(n_seg)
    names: list[list[str]] = [[] for _ in range(n_seg)]
    for line, row in volumes.iterrows():
        key = str(line)
        if key not in sigmas:
            raise KeyError(f"pas de σ réglementaire pour la ligne {key}")
        param = sigmas[key]
        if param.segment is None:
            raise ValueError(f"segment non renseigné pour {key}")
        s = param.segment - 1
        vp[s] += float(row["volume_premium"])
        vr[s] += float(row["volume_reserve"])
        sp[s], sr[s] = param.premium, param.reserve
        names[s].append(key)
    v = vp + vr
    with np.errstate(divide="ignore", invalid="ignore"):
        var = (sp * vp) ** 2 + 2 * alpha * sp * sr * vp * vr + (sr * vr) ** 2
        sig = np.where(v > 0, np.sqrt(var) / v, 0.0)
    sv: FloatArray = sig * v
    total_v = float(v.sum())
    sigma = float(np.sqrt(sv @ corr @ sv) / total_v) if total_v > 0 else 0.0
    table = pd.DataFrame(
        {
            "lignes": [", ".join(n) for n in names],
            "volume_premium": vp,
            "volume_reserve": vr,
            "sigma_premium": sp,
            "sigma_reserve": sr,
            "sigma": sig,
            "sigma_x_volume": sv,
        },
        index=pd.Index(range(1, n_seg + 1), name="segment"),
    )
    table = table[table["volume_premium"] + table["volume_reserve"] > 0]
    return PremiumReserveResult(
        table=table, sigma=sigma, volume=total_v, scr=multiplier * sigma * total_v
    )


def nonlife_module(pr: float, cat: float, lapse: float = 0.0, corr_pr_cat: float = 0.25) -> float:
    """Module non-vie : racine(PR² + CAT² + cessation² + 2 x 0,25 x PR x CAT)."""
    return float(np.sqrt(pr**2 + cat**2 + lapse**2 + 2 * corr_pr_cat * pr * cat))


def implied_premium_reserve(module: float, cat: float, corr_pr_cat: float = 0.25) -> float:
    """PR tel que ``nonlife_module(PR, cat) = module`` (cessation nulle)."""
    disc = (corr_pr_cat * cat) ** 2 - cat**2 + module**2
    if disc < 0:
        raise ValueError("hypothèse CAT incompatible avec le module publié")
    return float(-corr_pr_cat * cat + np.sqrt(disc))
