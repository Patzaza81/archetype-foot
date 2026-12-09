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
   Contrôle des horodatages et des empreintes, Omega et Sigma Europe neutralisés ; A (transfert) est la seule validation, B une variante de sensibilité sur les mêmes journées.
   Seule cette étape se refait sans données externes (tout est dans le dépôt, sauf `modele_rejeu.json` et `pronostics_rejeu.pkl` pour le test A).
6. `calibration_marches.py` : calibration par marché contre calibration globale, saison par saison 2014-25 → `resultats_calibration_marches.json` ;
   `garde_fou_marches.py` : garde-fou par marché, règle de 7aa1294 contre règle corrigée, walk-forward 2014-25 et réel A
   → `resultats_garde_fou_marches.json` (demande `modele_7aa1294.json`, le modèle gelé du commit 7aa1294, dans `SELECTEUR_DONNEES`) ;
   `productivite.py` : règles de seuil (unitaire, ensemble, ensemble + plancher), gagnants par jour et stabilité, walk-forward 2014-25
   → `resultats_productivite.json` ;
   puis `python -m archetype_selector calibrer --predictions $SELECTEUR_DONNEES/wf_selecteur.pkl` (contrôle par marché de `modele.json`).

## Classement du jour

    python -m archetype_selector geler --jour 2026-12-10
    python -m archetype_selector verifier
    python -m archetype_selector bilan

Lit les pronostics actuels des moteurs (`data/*/pronostics.json`, `data/verif_pronostics/page_verif.json`, Best sélection recalculée) et le
flux du jour ; écrit `data/selector/classement.json` et ajoute le gel au journal immuable `data/selector/journal.jsonl`.
Expérimental : branché sur aucune page et sur aucun workflow.
