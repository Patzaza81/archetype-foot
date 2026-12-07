# Étude Europe (décembre 2026) : coupes d'Europe et Ligue des nations

Lancer depuis la racine du dépôt. Résultats : `docs/ETUDE_EUROPE_QUASI_PARFAITE.md`.

1. Archive (déjà faite, `data/historique_europe/`) : cloner dans `sources/` les dépôts GitHub
   `openfootball/champions-league` (→ `sources/ofcl`), `footballcsv/europe-champions-league` (→ `sources/fcsv`),
   `martj42/international_results` (→ `sources/intl`), puis `parse_of.py`, `parse_fcsv.py`, `unifier.py`
   (noms de clubs unifiés par pays ; écrit `coupes_unifiees.json`, découpé par saison dans `data/historique_europe/coupes/`).
2. `elo.py` : Elo des clubs (réglages choisis sur 1999-2016) ; `test_elo.py` et `leviers.py` : test sur 2016-17 → 2025-26.
3. `nations.py` : Elo des sélections (1990 →), test sur la Ligue des nations 2018-2026.
