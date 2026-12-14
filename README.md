# s2-nonlife

🇫🇷 Français | [🇬🇧 English](README.en.md)

Chaîne **Solvabilité 2 non-vie** de bout en bout, du triangle de sinistres au ratio de couverture, appliquée à **Abeille IARD & Santé** à partir de ses seules publications réglementaires (SFCR unique 2025 du groupe Aéma, QRT publics).

> Reconstruction indépendante à partir de données publiques. Les chiffres du modèle ne remplacent pas les chiffres publiés par l'entreprise et n'engagent que leur auteur.

## Résultats sur Abeille IARD & Santé (31/12/2025)

| Indicateur | Modèle | Publié | Lecture |
| --- | ---: | ---: | --- |
| Réserve Chain Ladder (payés S.19.01, queue 1,0779 calibrée) | 2 132,3 M€ | | Estimation indépendante non actualisée |
| Erreur de Mack hors queue | 68,5 M€ (CV 5,4 %) | | σ réserve implicite 4,9 % contre 9,9 % en standard |
| BE sinistres brut | 2 197,0 M€ | 2 568,8 M€ | 85,5 % du publié, écart concentré sur 2019-2022 |
| Primes et réserves, σ standard | 745,9 M€ | module non-vie 692,7 M€ (USP) | Les USP réduisent le sous-module d'au moins 53,3 M€ |
| BSCR | 916 953 540 € | 916 953 540 € | Reproduit à l'euro |
| Risque opérationnel | 73 038 969 € | 73 038 969 € | Piloté par les provisions |
| LAC DT | -58 665 803 € | -58 665 803 € | Plafonnée par les impôts différés passifs |
| SCR | 931 326 706 € | 931 326 706 € | Reproduit à l'euro |
| Fonds propres éligibles | 1 559,5 M€ | 1 559,5 M€ | Niveau 3 écrêté à 87,5 M€ |
| Ratio de couverture | 167,4 % | 167 % | |
| Marge de risque 2027 (CoC 4,75 % et lambda) | 120,7 M€ | 167,2 M€ aujourd'hui | -27,8 %, ratio porté à 171,2 % |

Commande : `s2 abeille` (rapport commenté dans `outputs/2025Q4/entite_publique/rapport.md`). Les données sont dans `data/public/abeille_iard_sante/2025/` avec leurs sources (`SOURCES.md`). Les mêmes calculs existent en version Excel ; les deux implémentations donnent les mêmes chiffres et `tests/validation/test_abeille_public.py` le vérifie.

## Périmètre

| Bloc | Contenu | Statut |
| --- | --- | --- |
| Provisionnement | Chain Ladder, Mack (validé sur RAA : réserve 52 135, erreur 26 909), queue calibrée sur BE publié, bootstrap ODP, BF | Chain Ladder, Mack et queue faits |
| Provisions techniques | BE actualisé par année calendaire, comparaison au BE publié par survenance, marge de risque régimes 6 % et 4,75 % avec lambda | Faits (courbe illustrative, courbe EIOPA à brancher) |
| SCR Formule Standard | Primes et réserves non-vie et santé NSLT, agrégation BSCR, opérationnel, LAC DT, entreprise de référence | Faits ; CAT, marché et contrepartie repris des QRT publiés |
| Bilan et QRT | Lecture S.02, S.05, S.17, S.19, S.23, S.25 publics ; fonds propres éligibles (tiering) | Faits ; production des QRT en phase 3 |
| Production trimestrielle | Walk du ratio, sensibilités, atterrissage, contrôles | Phase 4 |
| Réassurance et ORSA | Optimisation, projection 4 ans, SST, RST, climat, actions de gestion | Phase 5 |
| Au-delà | Modèle interne partiel, USP, pont IFRS 17, régime 2027 | Phase 6 |

## Démarrage

```bash
python -m venv .venv && source .venv/bin/activate   # Windows : .venv\Scripts\activate
make install            # ou : pip install -e ".[dev,app,report,pdf]"
make test               # tests unitaires et de validation
s2 reserve data/sample/raa.csv
s2 abeille              # analyse Abeille IARD & Santé à partir des QRT publics
s2 run --closing 2025Q4 # écrit outputs/2025Q4/ (RAA, triangle Abeille, analyse complète) et logs/
make app                # app Streamlit
```

## Organisation

```text
config/        base.yaml, régimes réglementaires, arrêtés, scénarios ORSA
data/          public (QRT publics et leurs sources), raw (jamais modifié), interim, processed, sample
src/s2nonlife/ ingestion, reserving, technical_provisions, scr, balance_sheet, qrt,
               reinsurance, analytics, projection, orsa, internal_model, ifrs17,
               controls, reporting, cli.py
app/           Streamlit
tests/         unit, validation (contre résultats publiés), regression
docs/          MkDocs : méthodes, hypothèses, journal des changements
```

## Principes

- Aucun paramètre réglementaire en dur : tout est dans `config/regulation/*.yaml`, validé par Pydantic.
- Chaque sortie porte le hash de configuration et l'identifiant d'exécution.
- Chaque formule a un test ; chaque méthode est validée contre un résultat publié ou une bibliothèque de référence.

## Sources de données

- CAS Loss Reserving Database (Schedule P NAIC), données publiées par la Casualty Actuarial Society.
- EIOPA : courbes de taux sans risque, statistiques d'assurance.
- SFCR unique 2025 Aéma Groupe (chapitre Abeille IARD & Santé, QRT S.02, S.05, S.17, S.19, S.23, S.25), détail dans `data/public/abeille_iard_sante/2025/SOURCES.md`.
- Règlement délégué (UE) 2015/35 et règlement délégué (UE) 2026/269.
- ACPR : exercice climatique, chiffres du marché.

## Ce qui n'est pas publié

Le dossier `private/` est ignoré par git et un contrôle de la CI échoue si un de ses fichiers est suivi. Il contient le guide de reproduction, les notes de préparation et les brouillons. Les données publiques des SFCR sont, elles, versionnées dans `data/public/` avec leur source, pour que chaque chiffre soit vérifiable. `data/raw`, `data/interim`, `data/processed`, `outputs/` et `logs/` sont aussi ignorés : on publie le code qui produit les chiffres, pas les fichiers téléchargés.
