# ARCHETYPE Selector : étude et reproduction (09/12/2026)

Code du sélecteur : `archetype_selector/` (aucun moteur modifié). Rapport : `docs/ARCHETYPE_SELECTOR.md`. Tests : `tests/test_archetype_selector.py`.

## Reproduire

Données lourdes non versionnées : celles de `etudes/audit_2026_12/` (base de rejeu et rejeux des moteurs, voir son README), dans `AUDIT_DONNEES`.
Les sorties intermédiaires vont dans `SELECTEUR_DONNEES`.

1. `construire_rejeu.py` : candidats de Sigma, Élites, Verdict, Catégories et Best sélection sur 20 saisons → `pronostics_rejeu.pkl` (956 788 pronostics).
2. `python -m archetype_selector apprendre --pronostics $SELECTEUR_DONNEES/pronostics_rejeu.pkl --sortie $SELECTEUR_DONNEES/modele_rejeu.json`
   (copié dans `data/selector/modele.json`, le modèle du classement quotidien).
3. `evaluer_rejeu.py` : saison par saison, 2011-12 à 2025-26, tout appris sur le passé → `wf_selecteur.pkl`, `wf_meta.json`.
4. `rapport_rejeu.py` → `resultats_rejeu.json`.
5. `evaluer_reel.py` : journaux gelés des moteurs (vraies cotes BetPawa) et scores du flux `data/archive_test` → `resultats_reel.json`.
   Seule cette étape se refait sans données externes (tout est dans le dépôt, sauf `modele_rejeu.json` et `pronostics_rejeu.pkl` pour le test A).

## Classement du jour

    python -m archetype_selector classement --jour 2026-12-10

Lit les pronostics actuels des moteurs (`data/*/pronostics.json`, `data/verif_pronostics/page_verif.json`) et le flux du jour ; écrit
`data/selector/classement.json`. Expérimental : branché sur aucune page et sur aucun workflow.
