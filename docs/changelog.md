# Journal des changements

## 0.2.0

- Calibrage sur les données publiques d'Abeille IARD & Santé (SFCR unique 2025 Aéma Groupe) : `data/public/abeille_iard_sante/2025/` avec `SOURCES.md`. L'entité fictive « Ruche IARD » est retirée.
- Lecture des QRT publics (`ingestion/qrt_public.py`).
- Facteur de queue calibré sur le BE publié (`reserving/tail.py`).
- Best Estimate par année calendaire et comparaison au BE publié par survenance (`technical_provisions/best_estimate.py`).
- Risque de primes et de réserves en Formule Standard, PR implicite des USP (`scr/premium_reserve.py`).
- Agrégation du BSCR, risque opérationnel, LAC DT (`scr/aggregation.py`) ; fonds propres éligibles (`balance_sheet/own_funds.py`).
- Chaîne complète et contrôles contre les chiffres publiés (`analytics/public_entity.py`), commentaires actuariels, commande `s2 abeille`, page Streamlit.
- Correction des σ de l'annexe II (crédit et caution, protection juridique, assistance) et ajout des matrices de corrélation (annexe IV, BSCR).
- Tests de validation : BSCR, Op, LAC DT, SCR, fonds propres et ratio publiés retrouvés à l'euro.

## 0.1.0

- Squelette du dépôt, configuration Pydantic, logs, CLI.
- Chain Ladder et Mack validés sur RAA.
- Actualisation et marge de risque (régimes actuel et 2027).
