# Sources : Abeille IARD & Santé, exercice 2025

Document : SFCR unique 2025 du groupe Aéma (rapport sur la solvabilité et la situation
financière), chapitre Abeille IARD & Santé p. 408 à 436 et annexes QRT p. 603 à 618.
URL : https://www.abeille-assurances.fr/documents/abeille/pdf/corpo/sfcr-unique-aema-groupe-2025.pdf

Montants en euros, recopiés des états publics sans retraitement.

| Fichier | État | Contenu |
| --- | --- | --- |
| `s19_01_paid_incremental.csv` | S.19.01.21.01 | Sinistres bruts payés non cumulés, survenances 2016 à 2025, développements 1 à 10 |
| `s19_01_be_by_origin.csv` | S.19.01.21.04 | BE sinistres brut actualisé par survenance (0 = survenances antérieures) |
| `s05_s17_lines.csv` | S.05.01 et S.17.01 | Primes émises et acquises (brutes = direct + acceptations, nettes), charge de sinistres brute, BE primes et sinistres bruts et nets, marge de risque, par ligne d'activité |
| `qrt_figures.csv` | S.02.01, S.19.01, S.23.01, S.25.01 | Chiffres clés du bilan, des fonds propres et du SCR |
| `rfr_illustrative.csv` | aucun | Courbe de taux illustrative (piliers, interpolation linéaire) en attendant la courbe EIOPA du 31/12/2025 |

## Contrôles de saisie

- Diagonale du triangle + paiements de l'année sur survenances antérieures = total publié (C0170 R0260), écart de 1 € d'arrondi.
- Somme des BE par survenance = total S.19.01 (2 568 840 307 €), écart de 2 € d'arrondi.
- Somme des lignes de `s05_s17_lines.csv` = totaux publiés de S.05.01 et S.17.01, à l'euro d'arrondi près.
- Le test `tests/validation/test_abeille_public.py` rejoue ces contrôles et le SCR publié.

## Limites

- S.19.01 public est un triangle tous segments confondus : on ne peut pas faire de Chain Ladder par ligne.
- Le module non-vie est calculé avec des USP ; le détail primes et réserves, catastrophe et cessation n'est pas publié.
- Les volumes de primes futures (FP existing, FP future) ne sont pas publiés : le volume de primes est approché par max(primes émises nettes, primes acquises nettes).
