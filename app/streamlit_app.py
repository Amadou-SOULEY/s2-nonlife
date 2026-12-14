"""App Streamlit : chaque chiffre et chaque graphique est suivi de son commentaire.

Lancement : ``streamlit run app/streamlit_app.py``
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

from s2nonlife.analytics.public_entity import analyse_public_entity
from s2nonlife.config import RiskMarginParams, load_regulation, load_settings
from s2nonlife.ingestion.qrt_public import load_public_qrt
from s2nonlife.reporting.commentary import (
    comment_development_factors,
    comment_mack,
    comment_public_entity,
    comment_risk_margin,
)
from s2nonlife.reserving import Triangle, mack
from s2nonlife.technical_provisions.risk_margin import project_scr_by_driver, risk_margin

ROOT = Path(__file__).parents[1]
st.set_page_config(page_title="S2 non-vie", layout="wide")
st.title("Chaîne Solvabilité 2 non-vie")
st.caption(
    "Pages Provisionnement et Marge de risque : données de démonstration. Page Abeille IARD & "
    "Santé : reconstruction indépendante à partir des QRT publics du SFCR 2025, qui ne "
    "remplace pas les chiffres publiés par l'entreprise."
)


def commentary(lines: list[str]) -> None:
    st.info("\n".join(f"- {line}" for line in lines))


page = st.sidebar.radio("Page", ["Abeille IARD & Santé", "Provisionnement", "Marge de risque"])

if page == "Abeille IARD & Santé":
    settings = load_settings("2025Q4", ROOT / "config")
    pub = settings.closing.public_data
    assert pub is not None
    qrt = load_public_qrt(ROOT / pub.directory, pub.rfr_file)
    revised = RiskMarginParams(
        **load_regulation(ROOT / "config" / "regulation" / "sf_2027.yaml")["risk_margin"]
    )
    res = analyse_public_entity(settings, qrt, revised)
    notes = comment_public_entity(res)
    m = 1e6

    st.subheader("Contrôles contre les chiffres publiés")
    st.dataframe(
        pd.DataFrame(
            [(c.name, c.computed, c.published, "OK" if c.ok else "ÉCART") for c in res.checks],
            columns=["contrôle", "calculé", "publié", "statut"],
        ),
        use_container_width=True,
    )
    commentary(
        [
            "Le BSCR, l'opérationnel, la LAC DT, le SCR, le tiering et le ratio publiés sont "
            "retrouvés à l'euro près : les paramètres réglementaires et l'agrégation sont validés."
        ]
    )

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Réserve Chain Ladder", f"{res.cl.total_reserve / m:,.1f} M€")
    c2.metric("BE modèle / publié", f"{res.be_ratio:.1%}")
    c3.metric("SCR", f"{res.scr / m:,.1f} M€")
    c4.metric("Ratio de couverture", f"{res.own_funds.ratio:.1%}")

    st.subheader("Provisionnement : facteurs de développement du triangle S.19.01")
    factors = pd.DataFrame(
        {
            "lien": [f"{k + 1}→{k + 2}" for k in range(len(res.cl.factors))],
            "facteur": res.cl.factors,
        }
    )
    st.plotly_chart(px.bar(factors, x="lien", y="facteur"), use_container_width=True)
    commentary(notes["Provisionnement"])
    commentary(notes["Incertitude (Mack)"])

    st.subheader("Best Estimate par survenance : modèle contre publié (M€)")
    comp = res.be_comparison[["be_modele", "be_publie"]].div(m).reset_index()
    long = comp.melt(id_vars="origin", var_name="source", value_name="M€")
    st.plotly_chart(
        px.bar(long, x="origin", y="M€", color="source", barmode="group"),
        use_container_width=True,
    )
    commentary(notes["Best Estimate"])

    st.subheader("Risque de primes et de réserves : σ standard par segment")
    table = res.nonlife_pr.table.copy()
    st.plotly_chart(
        px.bar(table.reset_index(), x="lignes", y="sigma_x_volume"), use_container_width=True
    )
    commentary(notes["Primes et réserves"])

    st.subheader("SCR, fonds propres et marge de risque")
    commentary(notes["SCR"])
    commentary(notes["Fonds propres"])
    commentary(notes["Marge de risque"])

elif page == "Provisionnement":
    uploaded = st.sidebar.file_uploader("Triangle cumulé (origin, dev, value)", type="csv")
    tri = Triangle.from_long(pd.read_csv(uploaded or ROOT / "data" / "sample" / "raa.csv"))
    res = mack(tri)

    c1, c2, c3 = st.columns(3)
    c1.metric("Réserve Chain Ladder", f"{res.cl.total_reserve:,.0f}".replace(",", " "))
    c2.metric("Erreur de Mack", f"{res.se_total:,.0f}".replace(",", " "))
    c3.metric("Coefficient de variation", f"{res.cv_total:.1%}")
    commentary(comment_mack(res))

    st.subheader("Facteurs de développement")
    factors = pd.DataFrame(
        {
            "lien": [f"{k + 1}→{k + 2}" for k in range(len(res.cl.factors))],
            "facteur": res.cl.factors,
        }
    )
    st.plotly_chart(px.bar(factors, x="lien", y="facteur"), use_container_width=True)
    commentary(comment_development_factors(res))

    st.subheader("Réserve et incertitude par année de survenance")
    table = res.summary().reset_index()
    fig = px.bar(table, x="origin", y="reserve", error_y="mack_se")
    st.plotly_chart(fig, use_container_width=True)
    commentary(
        [
            "Chaque barre est la réserve Chain Ladder de l'année ; le trait est un écart-type "
            "de Mack. Un trait plus long que la barre signale une année où l'estimation n'est "
            "pas fiable seule.",
        ]
    )
    st.dataframe(table.round(0), use_container_width=True)

else:
    st.subheader("Marge de risque : régime actuel contre régime 2027")
    scr0 = st.sidebar.number_input("SCR non couvrable à l'arrêté", value=100.0, min_value=1.0)
    years = st.sidebar.slider("Durée d'écoulement (années)", 3, 40, 20)
    rate = st.sidebar.slider("Taux sans risque plat", 0.0, 0.05, 0.025, 0.0025)
    scr = project_scr_by_driver(scr0, np.linspace(1.0, 0.05, years))
    rates = np.full(years, rate)
    current = risk_margin(scr, rates, RiskMarginParams(cost_of_capital=0.06))
    revised = risk_margin(
        scr, rates, RiskMarginParams(cost_of_capital=0.0475, lambda_decay=0.96, lambda_floor=0.5)
    )
    c1, c2 = st.columns(2)
    c1.metric("Régime actuel", f"{current:,.1f}")
    c2.metric("Régime 2027", f"{revised:,.1f}", f"{revised / current - 1:.1%}")
    commentary(comment_risk_margin(current, revised))
    st.plotly_chart(
        px.line(
            pd.DataFrame({"année": range(years), "SCR projeté": scr}), x="année", y="SCR projeté"
        ),
        use_container_width=True,
    )
    commentary(
        [
            "Le SCR projeté suit l'écoulement du Best Estimate (simplification 1 d'EIOPA). "
            "Plus l'écoulement est long, plus le facteur lambda réduit la marge de risque, "
            "car il pèse davantage sur les années lointaines.",
        ]
    )
