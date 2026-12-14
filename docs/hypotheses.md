# Hypothèses

| Sujet | Hypothèse | Justification | Phase |
| --- | --- | --- | --- |
| Entité | Abeille IARD & Santé, à partir du SFCR unique 2025 Aéma Groupe et de ses QRT publics | Seules données réelles accessibles ; reconstruction indépendante | 1 |
| Triangle | S.19.01 public, payés bruts tous segments, survenances 2016 à 2025 | Pas de triangle par ligne publié | 2 |
| Queue | 1 + BE publié 2016 / cumul payé 2016 = 1,0779 | Mesure le développement restant après 10 ans (RC, rentes) ; le BE publié est actualisé, la queue est donc légèrement sous-estimée | 2 |
| Paiements de queue | Payés un an après le 10e développement | Simplification ; ils pèsent peu une fois actualisés | 2 |
| Frais de gestion des sinistres | 3 % des paiements futurs | Taux réel non publié | 2 |
| Courbe de taux | Courbe illustrative (2,05 % à 1 an, 2,62 % à 10 ans, 3,10 % à 40 ans), interpolation linéaire, actualisation en milieu d'année | À remplacer par la courbe EIOPA du 31/12/2025 avec correction pour volatilité | 2 |
| Survenances antérieures à 2016 | BE publié repris tel quel (162,4 M€) | Hors triangle | 2 |
| Volume de primes | max(primes émises nettes, primes acquises nettes) par ligne | FP existing et FP future non publiés | 3 |
| Volume de réserves | BE sinistres net par ligne (S.17.01) | Définition réglementaire | 3 |
| σ primes et réserves | Annexe II consolidée (crédit 19 % / 17,2 %, protection juridique 8,3 % / 5,5 %, assistance 6,4 % / 22 %) | Règlement 2015/35 modifié par 2019/981 | 3 |
| CAT et cessation | 150 M€ (paramètre `cat_lapse_hypothesis`) | Détail non publié ; sert à déduire le PR implicite des USP | 3 |
| Modules marché, contrepartie, vie, santé | Repris de S.25.01 | Données de placement et de contrepartie non publiées ligne à ligne | 3 |
| LAC DT | -min(25,83 % x (BSCR + Op), impôts différés passifs) | Reproduit le montant publié | 3 |
| Marge de risque | SCR de l'entreprise de référence (BSCR hors marché + Op) projeté au rythme d'écoulement du BE | Simplification 1 des orientations EIOPA ; la variation 2027 du modèle est appliquée à la RM publiée | 3 |
