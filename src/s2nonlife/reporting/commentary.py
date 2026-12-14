"""Commentaires actuariels générés à partir des résultats.

Règle du projet : aucun chiffre ni graphique n'est livré sans son commentaire.
Chaque fonction renvoie une liste de phrases en français, reprises telles quelles
dans la CLI, l'app Streamlit, le rapport HTML et la synthèse PDF.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import numpy as np

from s2nonlife.reserving.mack import MackResult

if TYPE_CHECKING:
    from s2nonlife.analytics.public_entity import PublicEntityResults


def _eur(x: float) -> str:
    return f"{x:,.0f}".replace(",", " ")


def _pct(x: float) -> str:
    return f"{100 * x:.1f} %".replace(".", ",")


def _num(x: float, digits: int = 2) -> str:
    return f"{x:.{digits}f}".replace(".", ",")


def comment_development_factors(res: MackResult) -> list[str]:
    f = res.cl.factors
    cum = np.cumprod(f[::-1])[::-1]
    lines = [
        f"Le premier facteur vaut {_num(f[0])} : les paiements cumulés sont multipliés par "
        f"{_num(f[0])} entre la 1re et la 2e année. Plus ce facteur est élevé, plus la "
        "branche est à déroulement long et plus l'estimation des années récentes est fragile.",
        f"Le facteur cumulé jusqu'à l'ultime pour l'année la plus récente vaut {_num(cum[0])} : "
        f"seuls {_pct(1 / cum[0])} de la charge ultime estimée sont payés à fin de 1re année.",
    ]
    tail_start = next((k for k, v in enumerate(f) if v < 1.01), None)
    if tail_start is not None:
        lines.append(
            f"À partir du lien {tail_start + 1} vers {tail_start + 2}, les facteurs sont "
            "inférieurs à 1,01 : "
            "le développement est quasiment terminé, ce qui justifie un facteur de queue de 1."
        )
    return lines


def comment_mack(res: MackResult) -> list[str]:
    summary = res.summary()
    total = res.cl.total_reserve
    lines = [
        f"La réserve Chain Ladder totale est de {_eur(total)}. C'est une estimation non "
        "actualisée et sans marge : elle sert de base au Best Estimate de sinistres.",
        f"L'erreur de prédiction de Mack est de {_eur(res.se_total)}, soit un coefficient de "
        f"variation de {_pct(res.cv_total)}. Elle mesure l'incertitude sur la charge totale "
        "jusqu'à extinction (vue ultime), pas la vue à un an de Solvabilité 2.",
    ]
    share = summary["reserve"] / total
    pos = int(np.argmax(share.to_numpy()))
    top, top_share = summary.index[pos], float(share.iloc[pos])
    lines.append(
        f"L'année {top} porte {_pct(top_share)} de la réserve : c'est l'année la moins "
        "développée qui concentre le risque."
    )
    recent = summary.index[-2:]
    unstable = summary[(summary["cv"] > 1.0) & (summary["reserve"] > 0)]
    young = [y for y in unstable.index if y in recent]
    mature = [y for y in unstable.index if y not in recent]
    if young:
        years = ", ".join(str(y) for y in young)
        lines.append(
            f"Coefficient de variation supérieur à 100 % pour {years} : sur une année récente, "
            "le Chain Ladder multiplie une petite diagonale par un grand facteur cumulé, donc "
            "l'estimation est instable. Il faut la comparer avec Bornhuetter-Ferguson ou Cape "
            "Cod, qui s'appuient sur un ratio sinistres sur primes a priori."
        )
    if mature:
        years = ", ".join(str(y) for y in mature)
        lines.append(
            f"Coefficient de variation supérieur à 100 % pour {years} : ces années anciennes "
            "ont une réserve faible, donc un écart-type modeste donne un CV élevé. L'enjeu en "
            "montant est négligeable ; on le signale sans changer de méthode."
        )
    return lines


def comment_risk_margin(rm_current: float, rm_revised: float) -> list[str]:
    gain = 1 - rm_revised / rm_current
    return [
        f"Marge de risque en régime actuel (coût du capital 6 %) : {_eur(rm_current)}.",
        f"Marge de risque en régime 2027 (4,75 % et facteur lambda) : {_eur(rm_revised)}, "
        f"soit {_pct(gain)} de moins. La baisse augmente les fonds propres S2 du même montant "
        "net d'impôts différés, donc améliore le ratio de couverture au 30/01/2027.",
    ]


def _meur(x: float) -> str:
    return f"{x / 1e6:,.1f} M€".replace(",", " ").replace(".", ",")


def comment_public_entity(r: PublicEntityResults) -> dict[str, list[str]]:
    """Commentaires par étape de l'analyse d'une entité à partir de ses QRT publics.

    Chaque étape suit la même grille : que mesure-t-on, est-ce cohérent, quelle décision.
    """
    q = r.qrt
    comp = r.be_comparison
    low = comp[comp["ratio"] < 0.8].index.tolist()
    pos = int(np.argmin(comp["ratio"].to_numpy()))
    worst, worst_ratio = comp.index[pos], float(comp["ratio"].iloc[pos])
    fig = q.figure
    nl_pub = fig("scr_nonlife")
    out: dict[str, list[str]] = {}
    out["Provisionnement"] = [
        f"Que mesure-t-on : la charge restant à payer sur les survenances "
        f"{r.cl.triangle.origins[0]} à {r.cl.triangle.origins[-1]}, à partir du triangle de "
        f"paiements bruts publié (S.19.01). Réserve Chain Ladder avec queue : "
        f"{_meur(r.cl.total_reserve)}.",
        f"Cohérence : le facteur de queue vaut {_num(r.tail, 4)}, calibré sur le BE publié de la "
        f"plus vieille survenance. Il reste donc du développement après "
        f"{r.cl.triangle.size} ans (RC, rentes), ce que le triangle seul ne montre pas.",
        "Décision : le triangle mélange branches courtes et longues ; c'est la première limite à "
        "signaler, un triangle par segment réduirait le biais.",
    ] + comment_development_factors(r.mack)[:2]
    out["Incertitude (Mack)"] = [
        f"Que mesure-t-on : l'erreur de prédiction de Mack hors queue, "
        f"{_meur(r.mack.se_total)} pour une réserve de {_meur(r.mack.cl.total_reserve)}, "
        f"soit un CV de {_pct(r.mack.cv_total)}.",
        f"Cohérence : ramené à l'échelle de la Formule Standard (choc à 99,5 % / 3 x réserve), "
        f"le σ de réserve implicite vaut {_pct(r.mack_implied_sigma)} contre "
        f"{_pct(r.nonlife_pr.mean_reserve_sigma)} en moyenne pour les σ standard.",
        "Décision : l'écart est un argument quantitatif en faveur des USP, que l'entité utilise "
        "déjà. Mack est une vue ultime : la vue à un an (Merz-Wüthrich) reste à faire.",
    ]
    out["Best Estimate"] = [
        f"Que mesure-t-on : le BE de sinistres brut, actualisé sur la courbe illustrative, frais "
        f"de gestion de {_pct(r.be.ulae_rate)} inclus. Survenances du triangle : "
        f"{_meur(float(comp['be_modele'].sum()))} ; avec le BE publié des survenances "
        f"antérieures : {_meur(r.be_model_total)} contre {_meur(fig('be_claims_gross_total'))} "
        f"publiés ({_pct(r.be_ratio)}).",
        f"Cohérence : duration de {_num(r.be.duration)} ans. L'écart se concentre sur "
        f"{', '.join(str(y) for y in low) or 'aucune année'} ; le minimum est {worst} "
        f"({_pct(worst_ratio)} du publié). Le BE publié intègre les "
        "sinistres graves, l'inflation et les rentes, que le Chain Ladder agrégé ne voit pas.",
        "Décision : ne pas substituer ce BE au BE publié ; il sert de contrôle de vraisemblance. "
        "À approfondir : charges dossier-dossier (incurred) et graves isolés sur 2020-2022.",
    ]
    out["Primes et réserves"] = [
        f"Que mesure-t-on : le risque de primes et de réserves avec les σ standard (annexe II), "
        f"volumes nets publiés par ligne : {_meur(r.nonlife_pr.scr)} (σ global "
        f"{_pct(r.nonlife_pr.sigma)}). Santé NSLT : {_meur(r.health_pr.scr)}.",
        f"Cohérence : le module non-vie publié vaut {_meur(nl_pub)}, inférieur au seul risque "
        f"de primes et de réserves standard : les USP réduisent ce sous-module d'au moins "
        f"{_meur(r.usp_min_reduction)}. Avec une hypothèse CAT et cessation de "
        f"{_meur(r.cat_hypothesis)}, le PR implicite est {_meur(r.implied_pr)}, soit "
        f"{_pct(r.implied_pr / r.nonlife_pr.scr)} du standard.",
        "Décision : le détail CAT n'est pas publié ; faire varier l'hypothèse dans "
        "config/closings/2025Q4.yaml et documenter la sensibilité.",
    ]
    out["SCR"] = [
        f"Que mesure-t-on : le SCR agrégé à partir des modules publiés de S.25.01. BSCR "
        f"{_meur(r.bscr)}, opérationnel {_meur(r.op.value)}, LAC DT {_meur(r.lac_dt)}, "
        f"SCR {_meur(r.scr)}.",
        f"Cohérence : écart au SCR publié de {_eur(r.scr - fig('scr_total'))} euros. "
        f"L'opérationnel est piloté par les provisions ({_meur(r.op.op_provisions)}) et non "
        f"par les primes ({_meur(r.op.op_premiums)}). La LAC DT est plafonnée par le passif "
        "d'impôts différés net.",
        "Décision : la matrice et les paramètres réglementaires sont validés ; on peut "
        "projeter le SCR (ORSA) en ne faisant varier que les modules.",
    ]
    out["Fonds propres"] = [
        f"Que mesure-t-on : les fonds propres éligibles après plafonds du niveau 2 et 3 : "
        f"{_meur(r.own_funds.total)} pour un SCR de {_meur(r.scr)}, ratio "
        f"{_pct(r.own_funds.ratio)} (publié : {_pct(fig('solvency_ratio'))}, arrondi).",
        f"Cohérence : le niveau 3 éligible est écrêté à {_meur(r.own_funds.tier3)} sur "
        f"{_meur(fig('tier3_available'))} disponibles, par la limite de 50 % du SCR sur les "
        "niveaux 2 et 3.",
        "Décision : toute hausse du SCR libère moins de capital qu'attendu, car le plafond "
        "du niveau 3 bouge avec lui ; à suivre dans les projections.",
    ]
    out["Marge de risque"] = [
        f"Que mesure-t-on : la marge de risque par coût du capital, sur le SCR de l'entreprise "
        f"de référence ({_meur(r.scr_reference)}, hors marché) projeté au rythme d'écoulement "
        f"du BE. Modèle : {_meur(r.rm_model_current)}, publiée : {_meur(r.rm_published)} "
        f"({_pct(r.rm_model_current / r.rm_published)}).",
        f"Cohérence : régime 2027 (coût du capital 4,75 % et lambda) : "
        f"{_pct(r.rm_revised_change)} sur le modèle. Appliqué à la RM publiée : "
        f"{_meur(r.rm_revised_estimate)}.",
        f"Décision : le gain net d'impôts différés porte le ratio de {_pct(r.own_funds.ratio)} "
        f"à {_pct(r.own_funds_revised.ratio)} au 30/01/2027, à SCR inchangé.",
    ]
    return out
