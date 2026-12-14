# s2-nonlife

[🇫🇷 Français](README.md) | 🇬🇧 English

End-to-end **Solvency II non-life** pipeline, from the claims triangle to the solvency ratio, applied to **Abeille IARD & Santé** (French P&C and health insurer, Aéma group) using only its regulatory disclosures (2025 single SFCR of the Aéma group, public QRTs).

> Independent reconstruction from public data. Model figures do not replace the figures published by the company and are the sole responsibility of their author.

## Results on Abeille IARD & Santé (31/12/2025)

| Indicator | Model | Published | Reading |
| --- | ---: | ---: | --- |
| Chain Ladder reserve (S.19.01 paid, calibrated tail 1.0779) | €2,132.3m | | Independent undiscounted estimate |
| Mack prediction error (excluding tail) | €68.5m (CV 5.4%) | | Implied reserve σ 4.9% vs 9.9% in the standard formula |
| Gross claims Best Estimate | €2,197.0m | €2,568.8m | 85.5% of published, gap concentrated on 2019-2022 |
| Premium and reserve risk, standard σ | €745.9m | non-life module €692.7m (USP) | USPs reduce the sub-module by at least €53.3m |
| BSCR | €916,953,540 | €916,953,540 | Reproduced to the euro |
| Operational risk | €73,038,969 | €73,038,969 | Driven by technical provisions |
| LAC DT | -€58,665,803 | -€58,665,803 | Capped at net deferred tax liabilities |
| SCR | €931,326,706 | €931,326,706 | Reproduced to the euro |
| Eligible own funds | €1,559.5m | €1,559.5m | Tier 3 capped at €87.5m |
| Solvency ratio | 167.4% | 167% | |
| 2027 risk margin (CoC 4.75% and lambda) | €120.7m | €167.2m today | -27.8%, ratio up to 171.2% |

Command: `s2 abeille` (commented report in `outputs/2025Q4/entite_publique/rapport.md`). Data sit in `data/public/abeille_iard_sante/2025/` with their sources (`SOURCES.md`). The same calculations exist as an Excel workbook; both implementations give identical figures, checked by `tests/validation/test_abeille_public.py`.

## Scope

| Block | Content | Status |
| --- | --- | --- |
| Reserving | Chain Ladder, Mack (validated on RAA: reserve 52,135, error 26,909), tail calibrated on published BE, ODP bootstrap, BF | Chain Ladder, Mack and tail done |
| Technical provisions | BE discounted by calendar year, comparison with published BE by accident year, risk margin under 6% and 4.75% with lambda | Done (illustrative curve, EIOPA curve to plug in) |
| SCR standard formula | Non-life and NSLT health premium and reserve risk, BSCR aggregation, operational risk, LAC DT, reference undertaking | Done; CAT, market and counterparty taken from published QRTs |
| Balance sheet and QRTs | Reading of public S.02, S.05, S.17, S.19, S.23, S.25; eligible own funds (tiering) | Done; QRT production in phase 3 |
| Quarterly production | Ratio walk, sensitivities, forecasting, controls | Phase 4 |
| Reinsurance and ORSA | Optimisation, 4-year projection, stress and reverse stress tests, climate, management actions | Phase 5 |
| Beyond | Partial internal model, USP, IFRS 17 bridge, 2027 regime | Phase 6 |

## Getting started

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev,app]"
pytest -m "not network"   # unit and validation tests
s2 reserve data/sample/raa.csv
s2 abeille                # Abeille IARD & Santé analysis from public QRTs
s2 run --closing 2025Q4   # writes outputs/2025Q4/ (RAA, Abeille triangle, full analysis) and logs/
streamlit run app/streamlit_app.py
```

## Repository layout

```text
config/        base.yaml, regulatory regimes, closings, ORSA scenarios
data/          public (public QRTs and their sources), raw (never modified), interim, processed, sample
src/s2nonlife/ ingestion, reserving, technical_provisions, scr, balance_sheet, qrt,
               reinsurance, analytics, projection, orsa, internal_model, ifrs17,
               controls, reporting, cli.py
app/           Streamlit
tests/         unit, validation (against published results), regression
docs/          MkDocs: methods, assumptions, changelog
```

## Principles

- No hard-coded regulatory parameter: everything lives in `config/regulation/*.yaml`, validated with Pydantic.
- Every output carries the configuration hash and the run identifier.
- Every formula has a test; every method is validated against a published result or a reference library.

## Data sources

- CAS Loss Reserving Database (NAIC Schedule P), published by the Casualty Actuarial Society.
- EIOPA: risk-free interest rate term structures, insurance statistics.
- Aéma group 2025 single SFCR (Abeille IARD & Santé chapter, QRTs S.02, S.05, S.17, S.19, S.23, S.25), details in `data/public/abeille_iard_sante/2025/SOURCES.md`.
- Delegated Regulation (EU) 2015/35 and Delegated Regulation (EU) 2026/269.
- ACPR: climate exercise, market figures.

## What is not published

The `private/` folder is ignored by git and a CI check fails if any of its files is tracked. Public SFCR data are versioned in `data/public/` with their source so that every figure can be checked. `data/raw`, `data/interim`, `data/processed`, `outputs/` and `logs/` are ignored too: the repository publishes the code that produces the figures, not downloaded files.

Comments and outputs of the tool are in French.
