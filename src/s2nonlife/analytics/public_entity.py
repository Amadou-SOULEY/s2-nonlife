"""Analyse d'une entité réelle à partir de ses QRT publics (ici Abeille IARD & Santé).

Chaîne complète : triangle S.19.01 -> Chain Ladder avec queue calibrée -> Mack ->
Best Estimate et comparaison au BE publié par survenance -> risque de primes et de
réserves standard contre module non-vie publié (USP) -> BSCR, opérationnel, LAC DT,
SCR -> fonds propres éligibles et ratio -> marge de risque actuelle et régime 2027.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from scipy.stats import norm

from s2nonlife.balance_sheet.own_funds import EligibleOwnFunds, eligible_own_funds
from s2nonlife.config import RiskMarginParams, Settings
from s2nonlife.ingestion.qrt_public import PublicQrt
from s2nonlife.reserving import ChainLadderResult, MackResult, chain_ladder, mack
from s2nonlife.reserving.tail import tail_from_published_be
from s2nonlife.scr.aggregation import OperationalRisk, bscr, lac_deferred_taxes, operational_risk
from s2nonlife.scr.premium_reserve import (
    PremiumReserveResult,
    implied_premium_reserve,
    premium_reserve_risk,
    premium_volume,
)
from s2nonlife.technical_provisions.best_estimate import (
    BestEstimateResult,
    best_estimate_from_chain_ladder,
)
from s2nonlife.technical_provisions.risk_margin import project_scr_by_driver, risk_margin

MODULE_KEYS = {
    "market": "scr_market",
    "default": "scr_default",
    "life": "scr_life",
    "health": "scr_health",
    "nonlife": "scr_nonlife",
}


@dataclass(frozen=True)
class Check:
    name: str
    computed: float
    published: float
    tolerance: float

    @property
    def ok(self) -> bool:
        return abs(self.computed - self.published) <= self.tolerance


@dataclass(frozen=True)
class PublicEntityResults:
    qrt: PublicQrt
    tail: float
    cl: ChainLadderResult
    mack: MackResult
    mack_implied_sigma: float
    be: BestEstimateResult
    be_comparison: pd.DataFrame
    nonlife_pr: PremiumReserveResult
    health_pr: PremiumReserveResult
    cat_hypothesis: float
    implied_pr: float
    bscr: float
    op: OperationalRisk
    lac_dt: float
    scr: float
    scr_reference: float
    own_funds: EligibleOwnFunds
    rm_model_current: float
    rm_model_revised: float
    rm_published: float
    rm_revised_estimate: float
    own_funds_revised: EligibleOwnFunds
    checks: list[Check] = field(default_factory=list)

    @property
    def usp_min_reduction(self) -> float:
        """Écart minimal attribuable aux USP : PR standard - module non-vie publié (CAT >= 0)."""
        return max(0.0, self.nonlife_pr.scr - self.qrt.figure("scr_nonlife"))

    @property
    def be_model_total(self) -> float:
        """BE modèle des survenances du triangle + BE publié des survenances antérieures."""
        return float(self.be_comparison["be_modele"].sum()) + self.qrt.be_prior_years

    @property
    def be_ratio(self) -> float:
        """BE sinistres modèle / BE sinistres brut publié (S.19.01, toutes survenances)."""
        return self.be_model_total / self.qrt.figure("be_claims_gross_total")

    @property
    def rm_revised_change(self) -> float:
        return self.rm_model_revised / self.rm_model_current - 1


def _volumes(lines: pd.DataFrame, module: str) -> pd.DataFrame:
    sel = lines[lines["module"] == module]
    return pd.DataFrame(
        {
            "volume_premium": [
                premium_volume(w, e)
                for w, e in zip(sel["written_net"], sel["earned_net"], strict=True)
            ],
            "volume_reserve": sel["be_claims_net"].clip(lower=0).to_numpy(),
        },
        index=sel.index,
    )


def mack_implied_sigma(res: MackResult, multiplier: float = 3.0) -> float:
    """σ de réserve « Formule Standard » implicite : choc lognormal à 99,5 % / (3 x réserve)."""
    reserve = res.cl.total_reserve
    s = float(np.sqrt(np.log(1 + res.cv_total**2)))
    mu = float(np.log(reserve) - s**2 / 2)
    q = float(np.exp(mu + norm.ppf(0.995) * s))
    return (q - reserve) / (multiplier * reserve)


def analyse_public_entity(
    settings: Settings, qrt: PublicQrt, revised_rm: RiskMarginParams
) -> PublicEntityResults:
    reg = settings.regulation
    hyp = settings.closing.assumptions
    tri = qrt.triangle

    # 1. Provisionnement
    oldest = tri.origins[0]
    tail = (
        tail_from_published_be(float(tri.latest[0]), float(qrt.be_by_origin.loc[oldest]))
        if hyp.tail_from_published_be
        else settings.reserving.tail_factor
    )
    cl = chain_ladder(tri, tail_factor=tail)
    mres = mack(tri, extrapolate_last=settings.reserving.mack_extrapolate_last_sigma)
    implied = mack_implied_sigma(mres, reg.scr_multiplier)

    # 2. Best Estimate
    spot = qrt.spot_curve(40)
    be = best_estimate_from_chain_ladder(cl, spot, hyp.ulae_rate)
    comp = pd.DataFrame(
        {
            "reserve_cl": be.future_payments.sum(axis=1),
            "be_modele": be.be_by_origin,
            "be_publie": qrt.be_by_origin.reindex(list(tri.origins)).to_numpy(),
        },
        index=pd.Index(tri.origins, name="origin"),
    )
    comp["ecart"] = comp["be_modele"] - comp["be_publie"]
    comp["ratio"] = comp["be_modele"] / comp["be_publie"]

    # 3. Primes et réserves
    if reg.nonlife_segment_correlation is None or reg.health_nslt_segment_correlation is None:
        raise ValueError("matrices de corrélation des segments absentes de la configuration")
    nl = premium_reserve_risk(
        _volumes(qrt.lines, "nonlife"),
        reg.nonlife_premium_reserve,
        reg.nonlife_segment_correlation,
        reg.premium_reserve_correlation,
        reg.scr_multiplier,
    )
    health = premium_reserve_risk(
        _volumes(qrt.lines, "health_nslt"),
        reg.health_nslt_premium_reserve,
        reg.health_nslt_segment_correlation,
        reg.premium_reserve_correlation,
        reg.scr_multiplier,
    )
    cat = hyp.cat_lapse_hypothesis
    pr_implied = implied_premium_reserve(
        qrt.figure("scr_nonlife"), cat, reg.nonlife_module_correlation.premium_reserve_cat
    )

    # 4. SCR à partir des modules publiés
    if reg.bscr_correlation is None:
        raise ValueError("matrice d'agrégation du BSCR absente de la configuration")
    modules = {m: qrt.figure(k) for m, k in MODULE_KEYS.items()}
    b = bscr(modules, reg.bscr_correlation)
    op = operational_risk(
        b,
        float(qrt.lines["earned_gross"].sum()),
        qrt.figure("be_nonlife_excl_health") + qrt.figure("be_health_nslt"),
        qrt.figure("be_life") + qrt.figure("be_health_slt"),
        reg.operational,
    )
    lac = lac_deferred_taxes(
        b, op.value, settings.entity.tax_rate, qrt.figure("deferred_tax_liabilities")
    )
    scr = b + op.value + lac
    ref = bscr({**modules, "market": 0.0}, reg.bscr_correlation) + op.value

    # 5. Fonds propres
    tiering = reg.tiering
    of = eligible_own_funds(
        qrt.figure("tier1_available"),
        qrt.figure("tier2_available"),
        qrt.figure("tier3_available"),
        scr,
        tiering,
    )

    # 6. Marge de risque
    driver = be.remaining()
    proj = project_scr_by_driver(ref, driver)
    rm_cur = risk_margin(proj, spot, reg.risk_margin)
    rm_rev = risk_margin(proj, spot, revised_rm)
    rm_pub = sum(
        qrt.figure(k)
        for k in ("rm_nonlife_excl_health", "rm_health_nslt", "rm_health_slt", "rm_life")
    )
    rm_rev_est = rm_pub * rm_rev / rm_cur
    gain = (rm_pub - rm_rev_est) * (1 - settings.entity.tax_rate)
    of_rev = eligible_own_funds(
        qrt.figure("tier1_available") + gain,
        qrt.figure("tier2_available"),
        qrt.figure("tier3_available"),
        scr,
        tiering,
    )

    idx = np.arange(tri.size)
    paid_diag = float(tri.incremental()[idx, tri.size - 1 - idx].sum())
    checks = [
        Check(
            "Diagonale S.19.01 + antérieures = total payé de l'année",
            paid_diag + qrt.figure("paid_prior_years_current"),
            qrt.figure("paid_current_year_total"),
            5.0,
        ),
        Check(
            "Somme des BE par survenance = total S.19.01",
            float(qrt.be_by_origin.sum()) + qrt.be_prior_years,
            qrt.figure("be_claims_gross_total"),
            5.0,
        ),
        Check("BSCR recalculé", b, qrt.figure("bscr"), 1_000.0),
        Check("Risque opérationnel", op.value, qrt.figure("operational"), 1_000.0),
        Check("LAC DT", lac, qrt.figure("lac_dt"), 1_000.0),
        Check("SCR", scr, qrt.figure("scr_total"), 1_000.0),
        Check("Fonds propres éligibles", of.total, qrt.figure("eligible_own_funds_scr"), 1_000.0),
        Check("Niveau 3 éligible", of.tier3, qrt.figure("tier3_eligible"), 1_000.0),
        Check(
            "Ratio de couverture (arrondi publié)", of.ratio, qrt.figure("solvency_ratio"), 0.005
        ),
    ]

    return PublicEntityResults(
        qrt=qrt,
        tail=tail,
        cl=cl,
        mack=mres,
        mack_implied_sigma=implied,
        be=be,
        be_comparison=comp,
        nonlife_pr=nl,
        health_pr=health,
        cat_hypothesis=cat,
        implied_pr=pr_implied,
        bscr=b,
        op=op,
        lac_dt=lac,
        scr=scr,
        scr_reference=ref,
        own_funds=of,
        rm_model_current=rm_cur,
        rm_model_revised=rm_rev,
        rm_published=rm_pub,
        rm_revised_estimate=rm_rev_est,
        own_funds_revised=of_rev,
        checks=checks,
    )
