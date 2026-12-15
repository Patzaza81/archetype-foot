# Liste classée des fichiers — Mission 1

Arbre de `main` au SHA `913aa04ef58aa087d37bbe2912b5ee8dbde0c42c` (1887 fichiers). Proposition, aucune décision appliquée.
Colonnes : taille dans l'arbre (brute) et poids de toutes ses versions dans l'historique Git (compressé dans le pack, deltas compris,
donc parfois plus petit que la taille brute) en Mio, commits de main en 30 jours,
risque d'un déplacement, raison principale. Le détail (tous les motifs, lecteurs, pages) est dans `AUDIT_CLASSEMENT.json`
et `AUDIT_DEPENDANCES_DONNEES.json`.

## Ne jamais toucher

785 fichiers, 8.40 Mio dans l'arbre, 4.78 Mio dans l'historique (toutes versions).

| Fichier | Arbre (Mio) | Historique compressé (Mio) | Commits 30 j | Risque | Raison |
|---|---:|---:|---:|---|---|
| `export_moteur/diagnostic_pont.json` | 0.04 | 0.80 | 59 |  | lu par des tests : à adapter avant tout déplacement |
| `archetype_verif.js` | 0.05 | 0.07 | 30 |  | logiciel ou configuration (logiciel/javascript) |
| `verif_pronostic.py` | 0.06 | 0.07 | 20 |  | code d'Analyse Verdict : aucun changement de logique |
| `index.html` | 0.02 | 0.05 | 16 |  | logiciel ou configuration (site/pages) |
| `docs/ALPHA_SERIE.md` | 0.06 | 0.05 | 0 |  | logiciel ou configuration (documentation/textes) |
| `CLAUDE.md` | 0.02 | 0.05 | 62 |  | logiciel ou configuration (configuration/projet) |
| `.github/workflows/pipeline.yml` | 0.02 | 0.05 | 11 |  | workflow : aucune rupture de programmation |
| `tests/categories_exemples.json` | 0.05 | 0.05 | 6 |  | tests et fixtures : référence de non-régression |
| `precalcul.py` | 0.06 | 0.05 | 0 |  | logiciel ou configuration (logiciel/python) |
| `scraper_details.py` | 0.04 | 0.04 | 0 |  | composant protégé (feuille de route §4) : pas de modification de la collecte métier |
| `run_pipeline.py` | 0.04 | 0.04 | 1 |  | composant protégé (feuille de route §4) : pas de modification des calculs |
| `selection_adaptative.py` | 0.04 | 0.04 | 2 |  | logiciel ou configuration (logiciel/python) |
| `ROADMAP.md` | 0.04 | 0.04 | 0 |  | logiciel ou configuration (documentation/textes) |
| `README.md` | 0.02 | 0.04 | 1 |  | logiciel ou configuration (documentation/textes) |
| `export_moteur/matchs_moteur_2026-12-15.json` | 0.02 | 0.03 | 19 |  | seuils, paramètres et calibrations : aucun ajustement pendant la migration |
| `test_scraping_betpawa_liste.py` | 0.01 | 0.03 | 0 |  | logiciel ou configuration (logiciel/python) |
| `journal.js` | 0.03 | 0.03 | 0 |  | logiciel ou configuration (logiciel/javascript) |
| `calculs.py` | 0.05 | 0.03 | 0 |  | composant protégé (feuille de route §4) : pas de modification fonctionnelle |
| `archetype_elites.js` | 0.03 | 0.03 | 16 |  | logiciel ou configuration (logiciel/javascript) |
| `archetype.js` | 0.03 | 0.03 | 0 |  | logiciel ou configuration (logiciel/javascript) |
| `journal_rentabilite.py` | 0.04 | 0.03 | 1 |  | logiciel ou configuration (logiciel/python) |
| `alpha_serie/robustesse.py` | 0.04 | 0.03 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_verif_pronostic.py` | 0.03 | 0.03 | 4 |  | tests et fixtures : référence de non-régression |
| `DIALOGUE_IA_MATRICE.md` | 0.04 | 0.03 | 0 |  | logiciel ou configuration (documentation/textes) |
| `export_moteur/matchs_moteur_2026-12-17.json` | 0.04 | 0.03 | 11 |  | seuils, paramètres et calibrations : aucun ajustement pendant la migration |
| `archetype_v3.js` | 0.03 | 0.03 | 0 |  | logiciel ou configuration (logiciel/javascript) |
| `archetype_pat.js` | 0.03 | 0.03 | 15 |  | logiciel ou configuration (logiciel/javascript) |
| `tests/test_moteur_omega_v3.py` | 0.04 | 0.03 | 3 |  | tests et fixtures : référence de non-régression |
| `moteur_v3_pipeline.py` | 0.05 | 0.02 | 0 |  | logiciel ou configuration (logiciel/python) |
| `archive_donnees_test.py` | 0.04 | 0.02 | 2 |  | logiciel ou configuration (logiciel/python) |
| `export_moteur/matchs_moteur_2026-12-18.json` | 0.09 | 0.02 | 3 |  | seuils, paramètres et calibrations : aucun ajustement pendant la migration |
| `tests/test_moteur_omega.py` | 0.03 | 0.02 | 1 |  | tests et fixtures : référence de non-régression |
| `tests/test_verif_categories.py` | 0.03 | 0.02 | 14 |  | tests et fixtures : référence de non-régression |
| `justification.py` | 0.01 | 0.02 | 0 |  | logiciel ou configuration (logiciel/python) |
| `docs/CONCEPTION_HISTORIQUE_ET_CONTROLES.md` | 0.03 | 0.02 | 0 |  | logiciel ou configuration (documentation/textes) |
| `docs/MOTEUR_DC.md` | 0.01 | 0.02 | 0 |  | logiciel ou configuration (documentation/textes) |
| `moteur_v2_6_9.py` | 0.08 | 0.02 | 0 |  | logiciel ou configuration (logiciel/python) |
| `docs/CATEGORIES_INTERVALLES.md` | 0.02 | 0.02 | 14 |  | logiciel ou configuration (documentation/textes) |
| `docs/PAT_SELECTION.md` | 0.02 | 0.02 | 17 |  | logiciel ou configuration (documentation/textes) |
| `tests/test_moteur_dc.py` | 0.03 | 0.02 | 0 |  | tests et fixtures : référence de non-régression |
| `docs/MATRICE_SCENARIOS.md` | 0.01 | 0.02 | 0 |  | logiciel ou configuration (documentation/textes) |
| `moteur_omega/parametres.json` | 0.07 | 0.02 | 0 |  | code d'un moteur : aucun changement de logique |
| `matrice_scenarios/core.py` | 0.05 | 0.02 | 0 |  | code d'un moteur : aucun changement de logique |
| `pat_selection/suivi.py` | 0.02 | 0.02 | 14 |  | code d'un moteur : aucun changement de logique |
| `assemblage_equipes.py` | 0.02 | 0.02 | 1 |  | logiciel ou configuration (logiciel/python) |
| `tests/test_archetype_selector.py` | 0.05 | 0.02 | 11 |  | tests et fixtures : référence de non-régression |
| `journal.html` | 0.01 | 0.02 | 3 |  | logiciel ou configuration (site/pages) |
| `tests/test_moteur_v.py` | 0.02 | 0.02 | 1 |  | tests et fixtures : référence de non-régression |
| `tests/test_pat_selection.py` | 0.04 | 0.02 | 15 |  | tests et fixtures : référence de non-régression |
| `docs/ARCHETYPE_SELECTOR.md` | 0.03 | 0.02 | 8 |  | logiciel ou configuration (documentation/textes) |
| `systeme.js` | 0.01 | 0.02 | 1 |  | logiciel ou configuration (logiciel/javascript) |
| `docs/CLAUDE_SELECTION.md` | 0.02 | 0.02 | 1 |  | logiciel ou configuration (documentation/textes) |
| `scraper_betpawa.py` | 0.02 | 0.02 | 0 |  | logiciel ou configuration (logiciel/python) |
| `tests/test_alpha_tickets_suivi.py` | 0.01 | 0.02 | 1 |  | tests et fixtures : référence de non-régression |
| `style.css` | 0.02 | 0.02 | 0 |  | logiciel ou configuration (site/styles) |
| `banc_historique.py` | 0.04 | 0.02 | 0 |  | logiciel ou configuration (logiciel/python) |
| `moteur_europe/rendu.py` | 0.05 | 0.02 | 0 |  | code d'un moteur : aucun changement de logique |
| `export_moteur/matchs_moteur_2026-12-16.json` | 0.02 | 0.02 | 16 |  | seuils, paramètres et calibrations : aucun ajustement pendant la migration |
| `pronostics_selections.html` | 0.01 | 0.02 | 3 |  | logiciel ou configuration (site/pages) |
| `alpha_serie/suivi.py` | 0.03 | 0.01 | 0 |  | code d'un moteur : aucun changement de logique |
| `docs/CLAUDE_DATA.md` | 0.01 | 0.01 | 5 |  | logiciel ou configuration (documentation/textes) |
| `docs/MOTEUR_OMEGA.md` | 0.02 | 0.01 | 0 |  | logiciel ou configuration (documentation/textes) |
| `tests/test_meilleures_selections.py` | 0.02 | 0.01 | 1 |  | tests et fixtures : référence de non-régression |
| `accueil_tickets.py` | 0.02 | 0.01 | 8 |  | logiciel ou configuration (logiciel/python) |
| `moteur_dc/calibrage.py` | 0.02 | 0.01 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_journal_regularites.py` | 0.01 | 0.01 | 1 |  | tests et fixtures : référence de non-régression |
| `megapower/suivi.py` | 0.02 | 0.01 | 6 |  | code d'un moteur : aucun changement de logique |
| `docs/MOTEUR_ELITES.md` | 0.02 | 0.01 | 15 |  | logiciel ou configuration (documentation/textes) |
| `pronostics_europe.html` | 0.02 | 0.01 | 6 |  | logiciel ou configuration (site/pages) |
| `panier.html` | 0.01 | 0.01 | 3 |  | logiciel ou configuration (site/pages) |
| `calcule_roi.py` | 0.02 | 0.01 | 1 |  | logiciel ou configuration (logiciel/python) |
| `archetype_model/statistics/profil_equipe.py` | 0.02 | 0.01 | 0 |  | code d'un moteur : aucun changement de logique |
| `pronostics_pat.html` | 0.02 | 0.01 | 16 |  | logiciel ou configuration (site/pages) |
| `inventaire_football_data.py` | 0.04 | 0.01 | 0 |  | logiciel ou configuration (logiciel/python) |
| `alpha_serie/tickets.py` | 0.02 | 0.01 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_archive_donnees_test.py` | 0.03 | 0.01 | 1 |  | tests et fixtures : référence de non-régression |
| `tests/test_journal_classement.py` | 0.02 | 0.01 | 1 |  | tests et fixtures : référence de non-régression |
| `data/inventaire/classement_descriptif.md` | 0.01 | 0.01 | 0 |  | logiciel ou configuration (football-data/inventaire) |
| `moteur_omega_v3/audit.py` | 0.04 | 0.01 | 0 |  | code d'un moteur : aucun changement de logique |
| `matrice_scenarios/validation.py` | 0.04 | 0.01 | 0 |  | code d'un moteur : aucun changement de logique |
| `pouvoir_predictif.py` | 0.01 | 0.01 | 0 |  | logiciel ou configuration (logiciel/python) |
| `moteur_omega_v3/coeur.py` | 0.02 | 0.01 | 0 |  | code d'un moteur : aucun changement de logique |
| `bibliotheque_justification.py` | 0.03 | 0.01 | 0 |  | logiciel ou configuration (logiciel/python) |
| `moteur_v2_6_10/noyau.py` | 0.04 | 0.01 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_moteur_elites.py` | 0.02 | 0.01 | 14 |  | tests et fixtures : référence de non-régression |
| `archive_indices.py` | 0.02 | 0.01 | 1 |  | logiciel ou configuration (logiciel/python) |
| `archetype_model/signals/matrice_croisement.py` | 0.02 | 0.01 | 0 |  | code d'un moteur : aucun changement de logique |
| `af-selector.js` | 0.02 | 0.01 | 6 |  | logiciel ou configuration (logiciel/javascript) |
| `collecte_football_data.py` | 0.01 | 0.01 | 0 |  | logiciel ou configuration (logiciel/python) |
| `moteur_elites/suivi.py` | 0.02 | 0.01 | 11 |  | code d'un moteur : aucun changement de logique |
| `classement_descriptif.py` | 0.01 | 0.01 | 0 |  | logiciel ou configuration (logiciel/python) |
| `docs/CLAUDE_RENTABILITE.md` | 0.01 | 0.01 | 1 |  | logiciel ou configuration (documentation/textes) |
| `tickets.html` | 0.01 | 0.01 | 2 |  | logiciel ou configuration (site/pages) |
| `panier.js` | 0.00 | 0.01 | 0 |  | logiciel ou configuration (logiciel/javascript) |
| `alpha_serie/campagne.py` | 0.03 | 0.01 | 0 |  | code d'un moteur : aucun changement de logique |
| `admin.js` | 0.01 | 0.01 | 0 |  | logiciel ou configuration (logiciel/javascript) |
| `construit_etat_systeme.py` | 0.00 | 0.01 | 1 |  | logiciel ou configuration (logiciel/python) |
| `netlify/functions/trigger.js` | 0.01 | 0.01 | 0 |  | logiciel ou configuration (logiciel/netlify-functions) |
| `corners_cartons.py` | 0.03 | 0.01 | 0 |  | logiciel ou configuration (logiciel/python) |
| `archetype_model/backtest/boucle_b.py` | 0.01 | 0.01 | 1 |  | code d'un moteur : aucun changement de logique |
| `tests/test_verif_regle_buts.py` | 0.02 | 0.01 | 6 |  | tests et fixtures : référence de non-régression |
| `tests/test_alpha_calibrees.py` | 0.01 | 0.01 | 1 |  | tests et fixtures : référence de non-régression |
| `meilleures_selections/regles.py` | 0.02 | 0.01 | 0 |  | code d'un moteur : aucun changement de logique |
| `branchement_moteur.py` | 0.02 | 0.01 | 0 |  | logiciel ou configuration (logiciel/python) |
| `tests/test_accueil_tickets.py` | 0.01 | 0.01 | 8 |  | tests et fixtures : référence de non-régression |
| `traduction_marches.js` | 0.01 | 0.01 | 0 |  | logiciel ou configuration (logiciel/javascript) |
| `tests/fixtures/tickets_generateur_reel.json` | 0.09 | 0.01 | 0 |  | tests et fixtures : référence de non-régression |
| `tests/test_moteur_v3_pipeline.py` | 0.03 | 0.01 | 0 |  | tests et fixtures : référence de non-régression |
| `moteur_dc/selecteur.py` | 0.01 | 0.01 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_verif_best_selection.py` | 0.01 | 0.01 | 15 |  | tests et fixtures : référence de non-régression |
| `enregistre_scores_historique.py` | 0.01 | 0.01 | 1 |  | logiciel ou configuration (logiciel/python) |
| `pronostics_v3.html` | 0.01 | 0.01 | 3 |  | logiciel ou configuration (site/pages) |
| `tests/test_renseignements.py` | 0.02 | 0.01 | 7 |  | tests et fixtures : référence de non-régression |
| `archetype_selector/selecteur.py` | 0.02 | 0.01 | 5 |  | code d'un moteur : aucun changement de logique |
| `tests/test_page_p1.py` | 0.01 | 0.01 | 1 |  | tests et fixtures : référence de non-régression |
| `docs/RAPPORT_VALIDATION_MATRICE_2026-10-18.md` | 0.01 | 0.01 | 0 |  | logiciel ou configuration (documentation/textes) |
| `pont_moteur.py` | 0.02 | 0.01 | 0 |  | logiciel ou configuration (logiciel/python) |
| `archetype_sigma_europe.js` | 0.02 | 0.01 | 3 |  | logiciel ou configuration (logiciel/javascript) |
| `tests/test_moteur_v2_6_10.py` | 0.03 | 0.01 | 0 |  | tests et fixtures : référence de non-régression |
| `docs/MATRICE_CATEGORIES.md` | 0.01 | 0.01 | 9 |  | logiciel ou configuration (documentation/textes) |
| `config/matrice_best_figee.json` | 0.06 | 0.01 | 1 |  | seuils, paramètres et calibrations : aucun ajustement pendant la migration |
| `archetype.css` | 0.02 | 0.01 | 0 |  | logiciel ou configuration (site/styles) |
| `parse_betpawa.py` | 0.01 | 0.01 | 0 |  | logiciel ou configuration (logiciel/python) |
| `tests/test_branchement_moteur.py` | 0.02 | 0.01 | 0 |  | tests et fixtures : référence de non-régression |
| `tests/test_bibliotheque_couverture_marches.py` | 0.02 | 0.01 | 0 |  | tests et fixtures : référence de non-régression |
| `moteur_omega/calibrage.py` | 0.02 | 0.01 | 0 |  | code d'un moteur : aucun changement de logique |
| `scraper.py` | 0.02 | 0.01 | 0 |  | logiciel ou configuration (logiciel/python) |
| `pronostics_verif.html` | 0.02 | 0.01 | 27 |  | logiciel ou configuration (site/pages) |
| `moteur_v3/performance.py` | 0.01 | 0.01 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_dc/coeur.py` | 0.01 | 0.01 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/fixtures/pages_equipes/bradford.html` | 0.34 | 0.01 | 0 |  | lu par des tests : à adapter avant tout déplacement |
| `tests/test_matrice_validation.py` | 0.03 | 0.01 | 0 |  | tests et fixtures : référence de non-régression |
| `docs/MOTEUR_MEGAPOWER.md` | 0.01 | 0.01 | 4 |  | logiciel ou configuration (documentation/textes) |
| `moteur_omega_v3/mixte.py` | 0.02 | 0.01 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_verif_regle_plus25.py` | 0.01 | 0.01 | 1 |  | tests et fixtures : référence de non-régression |
| `moteur_omega_v3/evaluation.py` | 0.02 | 0.01 | 0 |  | code d'un moteur : aucun changement de logique |
| `evaluation/moteur_v/analyses_conception/moteur_v_calibre.py` | 0.02 | 0.01 | 0 |  | logiciel ou configuration (recherche/evaluation) |
| `evaluation_moteur.py` | 0.02 | 0.01 | 0 |  | logiciel ou configuration (logiciel/python) |
| `moteur_omega/suivi.py` | 0.02 | 0.01 | 0 |  | code d'un moteur : aucun changement de logique |
| `archive_football_data.py` | 0.02 | 0.01 | 0 |  | logiciel ou configuration (logiciel/python) |
| `tests/test_alpha_robustesse.py` | 0.01 | 0.01 | 0 |  | tests et fixtures : référence de non-régression |
| `moteur_europe_gamma/coeur.py` | 0.02 | 0.01 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_elites/etude.py` | 0.01 | 0.01 | 11 |  | code d'un moteur : aucun changement de logique |
| `renseignements/collecte.py` | 0.02 | 0.01 | 7 |  | logiciel ou configuration (logiciel/python) |
| `calibrage_externe.py` | 0.02 | 0.01 | 0 |  | logiciel ou configuration (logiciel/python) |
| `tickets_note.py` | 0.02 | 0.01 | 2 |  | logiciel ou configuration (logiciel/python) |
| `.github/workflows/journal.yml` | 0.01 | 0.01 | 1 |  | workflow : aucune rupture de programmation |
| `etudes/pat_selection/rapport_2026-12-12.md` | 0.03 | 0.01 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `docs/AUDIT_OMEGA_V3.md` | 0.02 | 0.01 | 0 |  | logiciel ou configuration (documentation/textes) |
| `journal_regularites.py` | 0.01 | 0.01 | 0 |  | logiciel ou configuration (logiciel/python) |
| `archetype_selector/__main__.py` | 0.01 | 0.01 | 5 |  | code d'un moteur : aucun changement de logique |
| `alpha_serie/indice_alpha.py` | 0.02 | 0.01 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_omega_v3/poisson.py` | 0.01 | 0.01 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_matrice_scenarios.py` | 0.02 | 0.01 | 0 |  | tests et fixtures : référence de non-régression |
| `tests/test_page_accueil.py` | 0.01 | 0.01 | 6 |  | tests et fixtures : référence de non-régression |
| `verif_matrice.py` | 0.02 | 0.01 | 3 |  | code d'Analyse Verdict : aucun changement de logique |
| `regles_selection.py` | 0.03 | 0.01 | 0 |  | logiciel ou configuration (logiciel/python) |
| `tests/test_banc_historique.py` | 0.02 | 0.01 | 0 |  | tests et fixtures : référence de non-régression |
| `archetype_model/audit/telemetry.py` | 0.02 | 0.01 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_moteur_europe.py` | 0.01 | 0.01 | 1 |  | tests et fixtures : référence de non-régression |
| `af-pronostics.css` | 0.01 | 0.01 | 0 |  | logiciel ou configuration (site/styles) |
| `tests/test_presentation_marches.py` | 0.00 | 0.01 | 2 |  | tests et fixtures : référence de non-régression |
| `tests/test_selection_adaptative.py` | 0.01 | 0.01 | 1 |  | tests et fixtures : référence de non-régression |
| `af-date-navigation.js` | 0.01 | 0.01 | 0 |  | logiciel ou configuration (logiciel/javascript) |
| `tests/test_mixte_omega_v3.py` | 0.01 | 0.01 | 1 |  | tests et fixtures : référence de non-régression |
| `controle_saisons.py` | 0.01 | 0.01 | 1 |  | logiciel ou configuration (logiciel/python) |
| `evaluation/README.md` | 0.01 | 0.01 | 0 |  | logiciel ou configuration (recherche/evaluation) |
| `tests/test_v2r_modere.py` | 0.01 | 0.01 | 1 |  | tests et fixtures : référence de non-régression |
| `moteur_omega_v3/parametres.json` | 0.01 | 0.01 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_assemblage_equipes.py` | 0.02 | 0.01 | 0 |  | tests et fixtures : référence de non-régression |
| `tests/test_megapower.py` | 0.01 | 0.01 | 2 |  | tests et fixtures : référence de non-régression |
| `docs/REGLE_MOINS_3_5.md` | 0.00 | 0.01 | 3 |  | logiciel ou configuration (documentation/textes) |
| `integration_calibration.py` | 0.01 | 0.01 | 0 |  | logiciel ou configuration (logiciel/python) |
| `tests/test_alpha_selection_provisoire.py` | 0.01 | 0.01 | 1 |  | tests et fixtures : référence de non-régression |
| `archetype_model/data/odds_provider.py` | 0.00 | 0.01 | 0 |  | code d'un moteur : aucun changement de logique |
| `docs/AUDIT_OMEGA_V3_MISSION2.md` | 0.02 | 0.01 | 0 |  | logiciel ou configuration (documentation/textes) |
| `moteur_elites/regle.py` | 0.01 | 0.01 | 12 |  | code d'un moteur : aucun changement de logique |
| `moteur_europe_gamma/suivi.py` | 0.02 | 0.01 | 0 |  | code d'un moteur : aucun changement de logique |
| `.github/workflows/calibration_parallele.yml` | 0.00 | 0.01 | 4 |  | workflow : aucune rupture de programmation |
| `pronostics_elites.html` | 0.02 | 0.01 | 22 |  | logiciel ou configuration (site/pages) |
| `moteur_europe/regles.py` | 0.03 | 0.01 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_omega_v3/donnees.py` | 0.01 | 0.01 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/fixtures/pages_equipes/cosenza.html` | 0.31 | 0.01 | 0 |  | lu par des tests : à adapter avant tout déplacement |
| `evaluation/moteur_v/analyses_conception/moteur_v_test.py` | 0.02 | 0.01 | 0 |  | logiciel ou configuration (recherche/evaluation) |
| `docs/MOTEUR_V_HISTORIQUE.md` | 0.01 | 0.01 | 0 |  | logiciel ou configuration (documentation/textes) |
| `docs/MOTEUR_OMEGA_V3.md` | 0.01 | 0.01 | 2 |  | logiciel ou configuration (documentation/textes) |
| `moteur_sigma_europe/suivi.py` | 0.02 | 0.01 | 2 |  | code d'un moteur : aucun changement de logique |
| `moteur_dc/suivi.py` | 0.01 | 0.01 | 0 |  | code d'un moteur : aucun changement de logique |
| `docs/CLAUDE_ARCHIVE.md` | 0.01 | 0.01 | 1 |  | logiciel ou configuration (documentation/textes) |
| `tests/test_p1_source_med.py` | 0.01 | 0.01 | 0 |  | tests et fixtures : référence de non-régression |
| `verif_regle_plus25.py` | 0.01 | 0.01 | 1 |  | logiciel ou configuration (logiciel/python) |
| `collecte_europe.py` | 0.01 | 0.01 | 0 |  | logiciel ou configuration (logiciel/python) |
| `tests/test_alpha_serie.py` | 0.01 | 0.01 | 0 |  | tests et fixtures : référence de non-régression |
| `moteur_omega_v3/suivi.py` | 0.02 | 0.01 | 1 |  | code d'un moteur : aucun changement de logique |
| `abonnement.html` | 0.01 | 0.01 | 1 |  | logiciel ou configuration (site/pages) |
| `archetype_selections.js` | 0.02 | 0.01 | 0 |  | logiciel ou configuration (logiciel/javascript) |
| `tests/fixtures/pages_equipes/the_new_saints.html` | 0.30 | 0.01 | 0 |  | lu par des tests : à adapter avant tout déplacement |
| `docs/RENSEIGNEMENTS_GEMINI.md` | 0.01 | 0.01 | 7 |  | logiciel ou configuration (documentation/textes) |
| `tests/test_verif_etude.py` | 0.01 | 0.01 | 3 |  | tests et fixtures : référence de non-régression |
| `corrige_dates_historique.py` | 0.01 | 0.01 | 1 |  | logiciel ou configuration (logiciel/python) |
| `moteur_dc/modele.py` | 0.01 | 0.01 | 0 |  | code d'un moteur : aucun changement de logique |
| `docs/REGLE_BUTS_PLUS_2_5.md` | 0.00 | 0.01 | 1 |  | logiciel ou configuration (documentation/textes) |
| `pat_selection/matrice.py` | 0.02 | 0.01 | 5 |  | code d'un moteur : aucun changement de logique |
| `etudes/selector_2026_12/evaluer_reel.py` | 0.01 | 0.01 | 4 |  | logiciel ou configuration (recherche/etudes) |
| `af-barre.css` | 0.01 | 0.01 | 1 |  | logiciel ou configuration (site/styles) |
| `data/football_data/CONTRAT.md` | 0.01 | 0.01 | 0 |  | logiciel ou configuration (football-data/autres) |
| `moteur_omega_v3/calibrage.py` | 0.01 | 0.01 | 0 |  | code d'un moteur : aucun changement de logique |
| `evaluation/verifie_meilleures_selections.py` | 0.01 | 0.01 | 0 |  | logiciel ou configuration (recherche/evaluation) |
| `admin.html` | 0.01 | 0.01 | 0 |  | logiciel ou configuration (site/pages) |
| `af-selector.css` | 0.02 | 0.01 | 5 |  | logiciel ou configuration (site/styles) |
| `alpha_serie/coeur.py` | 0.02 | 0.01 | 0 |  | code d'un moteur : aucun changement de logique |
| `megapower/modele.py` | 0.01 | 0.01 | 1 |  | code d'un moteur : aucun changement de logique |
| `tests/test_calibration_europe.py` | 0.01 | 0.01 | 1 |  | tests et fixtures : référence de non-régression |
| `docs/MOTEUR_V.md` | 0.01 | 0.01 | 0 |  | logiciel ou configuration (documentation/textes) |
| `archetype_selector/sources.py` | 0.01 | 0.01 | 2 |  | code d'un moteur : aucun changement de logique |
| `journal_classement.py` | 0.01 | 0.01 | 0 |  | logiciel ou configuration (logiciel/python) |
| `tests/fixtures/pages_equipes/aston_villa.html` | 0.29 | 0.01 | 0 |  | lu par des tests : à adapter avant tout déplacement |
| `adapte_justification.py` | 0.01 | 0.01 | 0 |  | logiciel ou configuration (logiciel/python) |
| `meilleures_selections.js` | 0.01 | 0.01 | 0 |  | logiciel ou configuration (logiciel/javascript) |
| `megapower/donnees.py` | 0.00 | 0.01 | 3 |  | code d'un moteur : aucun changement de logique |
| `tests/test_moteur_europe_gamma.py` | 0.01 | 0.01 | 0 |  | tests et fixtures : référence de non-régression |
| `moteur_omega/coeur.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `p1_page_donnees.py` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `systeme.html` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (site/pages) |
| `docs/REGLE_BUTS_PLUS_1_5.md` | 0.00 | 0.00 | 7 |  | logiciel ou configuration (documentation/textes) |
| `archetype_model/signals/selector.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `megapower/tri_moteurs.py` | 0.01 | 0.00 | 1 |  | code d'un moteur : aucun changement de logique |
| `verif_categories.py` | 0.01 | 0.00 | 5 |  | code d'Analyse Verdict : aucun changement de logique |
| `corners_cartons.js` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (logiciel/javascript) |
| `moteur_v2_6_10/calibration.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `renseignements/collecte_fotmob.py` | 0.01 | 0.00 | 2 |  | logiciel ou configuration (logiciel/python) |
| `moteur_sigma_europe/regle.py` | 0.01 | 0.00 | 2 |  | code d'un moteur : aucun changement de logique |
| `filtre_championnat.py` | 0.01 | 0.00 | 1 |  | logiciel ou configuration (logiciel/python) |
| `docs/INVENTAIRE_FOOTBALL_DATA.md` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `archetype_model/signals/selection_edv_directe.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `archetype_model/signals/convergence.py` | 0.02 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `archetype_model/learning/archive.py` | 0.02 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `pat_selection/robuste.py` | 0.01 | 0.00 | 4 |  | code d'un moteur : aucun changement de logique |
| `verif_regles.py` | 0.00 | 0.00 | 1 |  | code d'Analyse Verdict : aucun changement de logique |
| `archetype_model/poisson/markets.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_v2r_super_favori.py` | 0.01 | 0.00 | 1 |  | tests et fixtures : référence de non-régression |
| `moteur_dc/donnees.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `scraper_semaine.py` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `parse_combines_betpawa.py` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `tests/test_moteur_selections.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `tests/test_audit_telemetry.py` | 0.02 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `docs/CALIBRATION_P1_INTEGRATION.md` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `journal.css` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (site/styles) |
| `moteur_dc/module1.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `evaluation/compare_moteurs_v2.py` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (recherche/evaluation) |
| `moteur_europe_gamma/donnees.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `resolution_betpawa_precalcul.py` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `alpha_serie/selection_provisoire.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `docs/ETUDE_AFFICHAGE_V2_V3.md` | 0.02 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `docs/V2R.md` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `corners_cartons.html` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (site/pages) |
| `evaluation/etude_affichage_v2_v3.py` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (recherche/evaluation) |
| `docs/audit_gel_omega_alpha/classer.py` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `moteur_v2_6_10/core.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `docs/MOTEUR_EUROPE.md` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `calibration_europe.py` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `tests/test_integrite_du_depot.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `tests/test_moteur_sigma_europe.py` | 0.01 | 0.00 | 2 |  | tests et fixtures : référence de non-régression |
| `selector.html` | 0.01 | 0.00 | 7 |  | logiciel ou configuration (site/pages) |
| `alpha_serie/parametres.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_omega_v3/marches.py` | 0.01 | 0.00 | 1 |  | code d'un moteur : aucun changement de logique |
| `docs/AUDIT_COLLECTEUR_GEMINI.md` | 0.01 | 0.00 | 3 |  | logiciel ou configuration (documentation/textes) |
| `verif_regle_buts.py` | 0.01 | 0.00 | 4 |  | code d'Analyse Verdict : aucun changement de logique |
| `tests/test_moteur_v3_performance.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `verif_etude.py` | 0.01 | 0.00 | 2 |  | code d'Analyse Verdict : aucun changement de logique |
| `moteur_v/modele.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_collecte_europe.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `parse_betpawa_url.py` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `moteur_omega/donnees.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `docs/MOTEUR_V2_6_10.md` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `verif_juste_prix.py` | 0.01 | 0.00 | 1 |  | code d'Analyse Verdict : aucun changement de logique |
| `tests/test_corners_cartons.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `docs/HARMONISATION_PRONOSTICS.md` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `tests/test_sources_calendrier.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `p1_source_med.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `moteur_justification.py` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `tests/test_verif_juste_prix.py` | 0.01 | 0.00 | 1 |  | tests et fixtures : référence de non-régression |
| `tests/test_journal_rentabilite.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `etudes/selector_2026_12/calibration_marches.py` | 0.01 | 0.00 | 2 |  | logiciel ou configuration (recherche/etudes) |
| `source_livescore.py` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `tests/test_fotmob.py` | 0.01 | 0.00 | 3 |  | tests et fixtures : référence de non-régression |
| `docs/V2R_DECISIONS.md` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `tests/test_echantillon_minimal.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `tests/test_classement_descriptif.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `tests/test_evaluation_moteur.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `tests/test_barre_commune.py` | 0.00 | 0.00 | 1 |  | tests et fixtures : référence de non-régression |
| `renseignements/gemini.py` | 0.01 | 0.00 | 5 |  | logiciel ou configuration (logiciel/python) |
| `matrice_scenarios/football_data.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_dc/audit.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_controle_assemblage.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `docs/V3_PRIORITES_ET_JUSTIFICATION.md` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `archetype_model/statistics/peage_2.py` | 0.02 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `docs/REGLE_DOUBLE_CONTROLE.md` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `archetype_model/signals/deduplication.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `bilan_reel.py` | 0.01 | 0.00 | 1 |  | logiciel ou configuration (logiciel/python) |
| `archetype_model/audit/circuit_breaker.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `af-verif.css` | 0.00 | 0.00 | 4 |  | logiciel ou configuration (site/styles) |
| `moteur_v2r/modere.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `docs/ENQUETE_ASSEMBLAGE.md` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `moteur_europe_gamma/marches.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_inventaire_football_data.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `moteur_omega_v3/parametres_mixte.json` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `renseignements/sonde_transfermarkt.py` | 0.01 | 0.00 | 2 |  | logiciel ou configuration (logiciel/python) |
| `docs/ETUDE_EUROPE_QUASI_PARFAITE.md` | 0.01 | 0.00 | 3 |  | logiciel ou configuration (documentation/textes) |
| `archetype_selector/candidats.py` | 0.01 | 0.00 | 2 |  | code d'un moteur : aucun changement de logique |
| `journal/journal_runner.py` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `docs/RENSEIGNEMENTS_FOTMOB.md` | 0.01 | 0.00 | 2 |  | logiciel ou configuration (documentation/textes) |
| `renseignements/fotmob_ligues.py` | 0.01 | 0.00 | 1 |  | logiciel ou configuration (logiciel/python) |
| `moteur_v3/model.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `docs/CORNERS_CARTONS.md` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `tests/test_collecte_football_data.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `controle_assemblage.py` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `tests/test_harmonisation_pronostics.py` | 0.00 | 0.00 | 2 |  | tests et fixtures : référence de non-régression |
| `alpha_serie/calibration.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `archetype_selector/journal.py` | 0.01 | 0.00 | 4 |  | code d'un moteur : aucun changement de logique |
| `tests/test_archive_football_data.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `moteur_dc/rapport.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `resolution_betpawa.py` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `moteur_v2_6_10/lissage.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_dc/marches.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_archive_indices.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `tickets_note.js` | 0.01 | 0.00 | 2 |  | logiciel ou configuration (logiciel/javascript) |
| `moteur_v3/markets.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_v2_6_10/autotest.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_omega_simulation.py` | 0.00 | 0.00 | 1 |  | tests et fixtures : référence de non-régression |
| `tests/test_regles_selection.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `etudes/categories_2026_11/search.py` | 0.01 | 0.00 | 3 |  | logiciel ou configuration (recherche/etudes) |
| `moteur_selections/pronostics.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/fixtures/double_controle_26092026.json` | 0.01 | 0.00 | 0 |  | lu par des tests : à adapter avant tout déplacement |
| `docs/MOTEUR_EUROPE_GAMMA.md` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `tests/test_tickets_note.py` | 0.01 | 0.00 | 3 |  | tests et fixtures : référence de non-régression |
| `etudes/selector_2026_12/garde_fou_marches.py` | 0.01 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `compte.html` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (site/pages) |
| `matrice_scenarios/bloc_saisons.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `docs/AUDIT_PRONOSTICS_GELES_OMEGA_ALPHA.md` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `apprentissage_p1.py` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `.github/workflows/scores_rattrapage.yml` | 0.00 | 0.00 | 2 |  | workflow : aucune rupture de programmation |
| `config/inventaire_regles.json` | 0.01 | 0.00 | 0 |  | lu par des tests : à adapter avant tout déplacement |
| `tests/test_moteur_v3.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `renseignements/verification.py` | 0.01 | 0.00 | 1 |  | logiciel ou configuration (logiciel/python) |
| `moteur_europe/socle/model.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `contrat_moteur.py` | 0.01 | 0.00 | 0 |  | composant protégé (feuille de route §4) : passerelle unique des données moteur |
| `.github/workflows/selector.yml` | 0.01 | 0.00 | 2 |  | workflow : aucune rupture de programmation |
| `renseignements/fotmob.py` | 0.01 | 0.00 | 1 |  | logiciel ou configuration (logiciel/python) |
| `docs/CHARGEUR_IDENTITES.md` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `docs/AUDIT_TICKET_ACCORD.md` | 0.01 | 0.00 | 1 |  | logiciel ou configuration (documentation/textes) |
| `archetype_model/learning/resultats.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `docs/MEILLEURES_SELECTIONS.md` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `tests/test_lecture_saison_pages_reelles.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `af-p1.css` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (site/styles) |
| `docs/AUDIT_PRONOSTICS_GELES.md` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `tests/test_alpha_campagne.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `etudes/audit_2026_12/accord_wf.py` | 0.01 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `tests/donnees_du_jour_autorises.txt` | 0.00 | 0.00 | 5 |  | tests et fixtures : référence de non-régression |
| `moteur_europe/socle/markets.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_evaluation_omega_v3.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `tests/test_verif_matrice.py` | 0.01 | 0.00 | 3 |  | tests et fixtures : référence de non-régression |
| `moteur_v/execution.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `archetype_model/h2h/h2h_markets.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `docs/VERIFICATION_PAGES.md` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `archetype_model/learning/contrefactuel.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_poisson_omega_v3.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `archetype_selector/automatisation.py` | 0.01 | 0.00 | 1 |  | code d'un moteur : aucun changement de logique |
| `docs/TICKETS_NOTE.md` | 0.01 | 0.00 | 3 |  | logiciel ou configuration (documentation/textes) |
| `evaluation/moteur_v/analyses_conception/test_300.py` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (recherche/evaluation) |
| `evaluation/construit_snapshot_historique.py` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (recherche/evaluation) |
| `alpha_serie/calibrees.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `docs/ETUDE_REJEU_20_SAISONS.md` | 0.00 | 0.00 | 3 |  | logiciel ou configuration (documentation/textes) |
| `theme.css` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (site/styles) |
| `docs/AUDIT_MOTEUR_V2_6_10.md` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `archetype_sigma.js` | 0.02 | 0.00 | 4 |  | logiciel ou configuration (logiciel/javascript) |
| `moteur_elites/plus15.py` | 0.01 | 0.00 | 7 |  | code d'un moteur : aucun changement de logique |
| `cache_equipes.py` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `tests/fixtures/v3_matchs_reels_2709.json` | 0.01 | 0.00 | 0 |  | lu par des tests : à adapter avant tout déplacement |
| `etudes/categories_2026_11/build.py` | 0.01 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `evaluation/moteur_v/test_aveugle.py` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (recherche/evaluation) |
| `megapower/calibration.py` | 0.01 | 0.00 | 2 |  | code d'un moteur : aucun changement de logique |
| `tests/fixtures/livescore_2026-10-13.json` | 0.01 | 0.00 | 0 |  | lu par des tests : à adapter avant tout déplacement |
| `moteur_omega/ponderation.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_handicap_3_issues.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `archetype_selector/modele.py` | 0.01 | 0.00 | 1 |  | code d'un moteur : aucun changement de logique |
| `moteur_selections/etude_parametres.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `archetype_model/signals/rapport.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_omega/solidite.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_evaluation_scores.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `stats_saison_en_cours.py` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `meilleures_selections/donnees.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `evaluation/construit_snapshot.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (recherche/evaluation) |
| `archetype_selector/marches.py` | 0.01 | 0.00 | 1 |  | code d'un moteur : aucun changement de logique |
| `recomptage_independant.py` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `moteur_elites/cotes_estimees.py` | 0.00 | 0.00 | 4 |  | code d'un moteur : aucun changement de logique |
| `docs/SELECTION_ADAPTATIVE.md` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `archetype_model/learning/reglement.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_derniers_onglets.py` | 0.00 | 0.00 | 1 |  | tests et fixtures : référence de non-régression |
| `tests/test_stats_saison_en_cours.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `matrice_scenarios/validate.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_bibliotheque_justification.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `docs/MOTEUR_SIGMA.md` | 0.00 | 0.00 | 4 |  | logiciel ou configuration (documentation/textes) |
| `etudes/categories_2026_11/build3_plus15.py` | 0.01 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `matrice_scenarios/tuning.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `etudes/audit_2026_12/wf_sigma.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `tests/test_v2r_integration_systeme.py` | 0.00 | 0.00 | 1 |  | tests et fixtures : référence de non-régression |
| `tests/test_precalcul_main_fumee.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `evaluation/moteur_v/analyses_conception/test_aveugle_v2.py` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (recherche/evaluation) |
| `controle_football_data.py` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `tests/test_moteur_sigma.py` | 0.01 | 0.00 | 3 |  | tests et fixtures : référence de non-régression |
| `parse_betpawa_playwright.py` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `moteur_omega_v3/variantes.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `docs/MOTEUR_SIGMA_EUROPE.md` | 0.00 | 0.00 | 3 |  | logiciel ou configuration (documentation/textes) |
| `moteur_omega/modele.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_source_livescore.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `renseignements/faits.py` | 0.01 | 0.00 | 1 |  | logiciel ou configuration (logiciel/python) |
| `tests/test_libelles_clairs.py` | 0.00 | 0.00 | 1 |  | tests et fixtures : référence de non-régression |
| `sources_calendrier/mesure.py` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `moteur_omega/indice.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `alpha_serie/solidite.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_europe_gamma/definitions.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_omega_v3/definitions.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `alpha_serie/backtest.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `etudes/europe_2026_12/sigma_europe_historique_map.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `etudes/selector_2026_12/productivite.py` | 0.01 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `tests/test_apprentissage_p1.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `archetype_model/learning/extraction.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_dc/ajustements.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `docs/audit_gel/classer2.py` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `moteur_v/historique.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `docs/ETUDE_DOUBLE_DEFENSE.md` | 0.00 | 0.00 | 3 |  | logiciel ou configuration (documentation/textes) |
| `docs/ONGLET_MOINS_3_5_JUSTE_PRIX.md` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (documentation/textes) |
| `archetype_model/data/loader.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `.github/workflows/renseignements.yml` | 0.00 | 0.00 | 5 |  | workflow : aucune rupture de programmation |
| `moteur_v2r/execution.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `docs/MOTEUR_SELECTIONS.md` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `etudes/juste_prix_moins35_2026_12/calibrer.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `etudes/categories_2026_11/refreeze_plus15_f2.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `tests/test_moteur_v3_integration.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `tests/test_v2r_autonome.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `matrice_scenarios/croisements.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `docs/audit_gel/matchid.py` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `tests/test_verif_regles.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `tests/test_calibrage_externe.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `moteur_selections/verdict.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `af-journal.css` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (site/styles) |
| `drapeaux.js` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/javascript) |
| `moteur_v2r/pronostics.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `calibration_p1.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `archetype_model/audit/report.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_v2r/evaluation.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `evaluation_scores.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `meilleures_selections/suivi.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_filtre_championnat.py` | 0.01 | 0.00 | 1 |  | tests et fixtures : référence de non-régression |
| `journal/journal_observatoire.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `tests/test_chargeur_identites.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `moteur_europe/core.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `af-derniers-onglets.js` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/javascript) |
| `moteur_europe/model.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `docs/ARCHITECTURE_HISTORIQUE_FOOTBALL_DATA.md` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `archetype_model/config_loader.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `alpha_serie/parametres.json` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `archetype_model/learning/observations.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_v/pronostics.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `evaluation/moteur_v/analyses_conception/force.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (recherche/evaluation) |
| `moteur_v/carnet.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `cache_betpawa.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `docs/CONTRAT_MOTEUR.md` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `moteur_v2r/backtest.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_cote_de_la_page.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `archetype_selector/apprentissage.py` | 0.00 | 0.00 | 5 |  | code d'un moteur : aucun changement de logique |
| `docs/SOURCES_CALENDRIER.md` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `tests/fixtures/assemblage_serie_b_2026-11-01.json` | 0.02 | 0.00 | 0 |  | lu par des tests : à adapter avant tout déplacement |
| `ui_mappings.js` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (logiciel/javascript) |
| `etudes/categories_2026_11/cover.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `calibrer_p1_med.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `etudes/audit_2026_12/audit_accord.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `tests/test_parse_corners_cartons_betpawa.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `moteur_europe/socle/performance.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `parse_corners_cartons_betpawa.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `tests/test_fenetre_jours.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `inscription.html` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (site/pages) |
| `archetype_model/learning/validation.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `evaluation/backtest_journal_preuves.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (recherche/evaluation) |
| `af-date-navigation.css` | 0.01 | 0.00 | 0 |  | logiciel ou configuration (site/styles) |
| `moteur_selections/donnees.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_dc/contrat.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `journal_indice.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `etudes/juste_prix_moins35_2026_12/etude_archive.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `etudes/selector_2026_12/README.md` | 0.00 | 0.00 | 5 |  | logiciel ou configuration (recherche/etudes) |
| `tests/test_parse_combines_betpawa.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `moteur_sigma/parametres.json` | 0.01 | 0.00 | 3 |  | code d'un moteur : aucun changement de logique |
| `equipe_betpawa.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `test_scraping_betpawa.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `indice_corners_cartons.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `archetype_model/signals/statistiques_signal.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_selections/competitions.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_contrat_moteur.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `docs/CORRECTIF_MEMES_EQUIPES.md` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `moteur_europe_gamma/enjeu.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `docs/FILTRE_CHAMPIONNAT_MOINS_3_5.md` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (documentation/textes) |
| `tests/test_audit_circuit_breaker.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `.github/workflows/selector-ci.yml` | 0.00 | 0.00 | 1 |  | workflow : aucune rupture de programmation |
| `archetype_model/poisson/robustness.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `archetype_selector/evaluation.py` | 0.00 | 0.00 | 1 |  | code d'un moteur : aucun changement de logique |
| `tests/test_journal_equipes_par_jour.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `etudes/europe_2026_12/unifier.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `v2_indice.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `tests/test_integration_calibration.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `alpha_serie/palier2.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_sigma/regle.py` | 0.01 | 0.00 | 3 |  | code d'un moteur : aucun changement de logique |
| `audit_identites.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `evaluation/moteur_v/analyses_conception/audit.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (recherche/evaluation) |
| `config/tickets_note.json` | 0.00 | 0.00 | 2 |  | seuils, paramètres et calibrations : aucun ajustement pendant la migration |
| `data/inventaire/rapport_inventaire.md` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (football-data/inventaire) |
| `tests/test_handicap_3_parser.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `tests/test_alpha_bandes_1x2.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `.assetsignore` | 0.00 | 0.00 | 2 |  | logiciel ou configuration (configuration/projet) |
| `etudes/selector_2026_12/rapport_rejeu.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `docs/HEBERGEMENT_SECOURS.md` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (documentation/textes) |
| `evaluation/moteur_v/analyses_conception/valid.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (recherche/evaluation) |
| `comparateur_moteurs.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `moteur_v3/core.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `archetype_model/poisson/lambda_estimators.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `archetype_selector/best.py` | 0.00 | 0.00 | 1 |  | code d'un moteur : aucun changement de logique |
| `tests/test_sonde_transfermarkt.py` | 0.00 | 0.00 | 2 |  | tests et fixtures : référence de non-régression |
| `tests/test_equipe_betpawa.py` | 0.01 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `moteur_selections/noms.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `diagnostic_capture_pages.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `renseignements/registre.py` | 0.00 | 0.00 | 2 |  | logiciel ou configuration (logiciel/python) |
| `archetype_model/h2h/h2h_stats.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_journal_intelligence.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `cache_classement.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `moteur_v2_6_10/__main__.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_omega/simulation.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `docs/audit_gel_omega_alpha/variantes.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `etudes/v_total_buts/exp_v.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `moteur_europe/socle/core.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `etudes/selector_2026_12/construire_rejeu.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `evaluation/moteur_v/analyses_conception/rang.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (recherche/evaluation) |
| `evaluation/moteur_v/analyses_conception/etage2.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (recherche/evaluation) |
| `etudes/europe_2026_12/leviers.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `docs/audit_gel/rejeu_tout.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `moteur_v2r/super_favori.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `etudes/europe_2026_12/sigma_europe_historique_rejeu.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `.github/workflows/ci-migration-v2-6-10.yml` | 0.00 | 0.00 | 0 |  | workflow : aucune rupture de programmation |
| `journal_schema.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `evaluation/moteur_v/analyses_conception/diag.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (recherche/evaluation) |
| `pronostics_sigma.html` | 0.02 | 0.00 | 7 |  | logiciel ou configuration (site/pages) |
| `etudes/audit_2026_12/rejeu_verdict.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `config/fotmob.json` | 0.00 | 0.00 | 1 |  | seuils, paramètres et calibrations : aucun ajustement pendant la migration |
| `etudes/europe_2026_12/nations.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `moteur_europe/preuves.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `historique_mensuel.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (logiciel/python) |
| `moteur_omega/historique.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_enregistre_scores_historique.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `tests/test_bilan_reel.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `moteur_dc/parametres.json` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `evaluation/backtest_corners_cartons.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (recherche/evaluation) |
| `derniers_onglets.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `archetype_europe_gamma.js` | 0.03 | 0.00 | 0 |  | logiciel ou configuration (logiciel/javascript) |
| `archetype_model/data/validation.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_audit_identites.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `etudes/audit_2026_12/cotes.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `tests/test_bloc_saisons.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `docs/ETUDE_V_TOTAL_BUTS.md` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (documentation/textes) |
| `evaluation/moteur_v/analyses_conception/pts.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (recherche/evaluation) |
| `config/sources_noms.json` | 0.00 | 0.00 | 0 |  | seuils, paramètres et calibrations : aucun ajustement pendant la migration |
| `archetype_model/poisson/distribution.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `journal/journal_memoire.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `tests/test_bibliotheque_combine_deux_equipes.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `tests/test_betpawa_titre_et_date.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `journal/journal_n1.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `moteur_v2r/sensibilite.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_v2r/regles.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `.github/workflows/europe.yml` | 0.00 | 0.00 | 0 |  | workflow : aucune rupture de programmation |
| `renseignements/bilan.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (logiciel/python) |
| `p1_paris.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `etudes/europe_2026_12/elo.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `evaluation/moteur_v/analyses_conception/tune.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (recherche/evaluation) |
| `tests/test_audit_report.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `diagnostic_sources.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `docs/BACKTEST_JOURNAL_PREUVES.md` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `moteur_v3/risk.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `evaluation/moteur_v/analyses_conception/calib.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (recherche/evaluation) |
| `etudes/pat_selection/construire_base.py` | 0.00 | 0.00 | 2 |  | logiciel ou configuration (recherche/etudes) |
| `docs/audit_gel_omega_alpha/blocs.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `etudes/europe_2026_12/sigma_europe_moteur.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `.github/workflows/inventaire_football_data.yml` | 0.00 | 0.00 | 0 |  | workflow : aucune rupture de programmation |
| `etudes/selector_2026_12/evaluer_rejeu.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `tests/test_garde_donnees_du_jour.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `etudes/europe_2026_12/parse_of.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `notifie_constat_majeur.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `etudes/categories_2026_11/sim_mu5.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `tests/test_equivalence_noyau_v2_6_9.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `docs/audit_gel/audit_alias.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `archetype_model/statistics/team_stats.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `archetype_model/poisson/correlation.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_v3/decision.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `etudes/audit_2026_12/README.md` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `moteur_v3/value.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_sigma_europe/parametres.json` | 0.00 | 0.00 | 3 |  | code d'un moteur : aucun changement de logique |
| `docs/MENAGE_2026_12_07.md` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (documentation/textes) |
| `historique_permanent.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `etudes/categories_2026_11/freeze_final.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `evaluation/moteur_v/analyses_conception/search.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (recherche/evaluation) |
| `etudes/audit_2026_12/controle_cotes.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `.github/workflows/football_data_snapshot.yml` | 0.00 | 0.00 | 0 |  | workflow : aucune rupture de programmation |
| `af-derniers-onglets.css` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (site/styles) |
| `moteur_elites/parametres.json` | 0.00 | 0.00 | 11 |  | code d'un moteur : aucun changement de logique |
| `tests/test_journal_indice.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `tests/test_controle_saisons.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `etudes/moins35_2026_11/test_journal_reel.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `reglement_marches.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (logiciel/python) |
| `tests/test_v2r_backtest.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `moteur_v2r/integration.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `archetype_model/learning/constat_majeur.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `cache_h2h.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `af-repli-carte.js` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/javascript) |
| `tests/test_scraper_semaine_secours.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `docs/audit_gel/causes.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `evaluation/moteur_v/analyses_conception/LISEZMOI.md` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (recherche/evaluation) |
| `tests/test_v3_suivi_resultats.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `tests/test_drapeaux.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `archetype_model/edv/calculator.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `etudes/audit_2026_12/accord.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `sources_calendrier/sources/espn.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `moteur_v2r/modele.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `docs/audit_gel_omega_alpha/pilote.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `etudes/v_total_buts/build_v.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `archetype_model/learning/matrice.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `etudes/europe_2026_12/test_elo.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `tests/test_moteur_v2r.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `archetype_model/statistics/distributions.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_reglement_1x2.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `af-drapeaux-cartes.js` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/javascript) |
| `config/verif_regles.json` | 0.00 | 0.00 | 0 |  | seuils, paramètres et calibrations : aucun ajustement pendant la migration |
| `etudes/audit_2026_12/base.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `tests/test_v2_indice.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `tests/test_historique_permanent.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `moteur_v2_6_10/risque.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_v3/calibration.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `sources_calendrier/noms.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `moteur_v2_6_10/coherence.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_scraper_date_timezone.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `tests/test_controle_football_data.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `matrice_scenarios/cli.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_europe/socle/calibration.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `af-meilleures.css` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (site/styles) |
| `archetype_model/statistics/goals.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `evaluation/moteur_v/analyses_conception/robust.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (recherche/evaluation) |
| `etudes/categories_2026_11/fixture_tests.py` | 0.00 | 0.00 | 2 |  | logiciel ou configuration (recherche/etudes) |
| `evaluation/moteur_v/rejoue_niveaux.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (recherche/evaluation) |
| `journal/journal_sequences.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `af-marche-affichage.js` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/javascript) |
| `moteur_v2_6_10/__init__.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_v2r/echantillon.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_selections/cotes.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `sources_calendrier/__init__.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `journal/journal_regimes.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `calcule_matrice_archetype_model.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `sources_calendrier/sources/matchendirect.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `etudes/europe_2026_12/parse_fcsv.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `evaluation/moteur_v/analyses_conception/modele_seul.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (recherche/evaluation) |
| `moteur_europe/scraper_matchendirect.py` | 0.04 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_v2r/carnet.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `.github/workflows/renseignements_fotmob.yml` | 0.00 | 0.00 | 2 |  | workflow : aucune rupture de programmation |
| `tests/test_indice_corners_cartons.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `tests/test_historique_mensuel.py` | 0.00 | 0.00 | 1 |  | tests et fixtures : référence de non-régression |
| `tests/test_pas_de_dependance_v2_6_9.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `moteur_v2r/donnees.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_selections/collecte.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_p1_paris.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `tests/test_croisements.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `moteur_v/donnees.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `sources_calendrier/rapprochement.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `moteur_v/coeur.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/test_journal_schema.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `archetype_model/audit/__init__.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `evaluation/moteur_v/analyses_conception/replay_autres.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (recherche/evaluation) |
| `netlify.toml` | 0.00 | 0.00 | 1 |  | lu par des tests : à adapter avant tout déplacement |
| `etudes/moins35_2026_11/test_echantillons.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `tests/contrat_remap.js` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `moteur_europe/performance.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `data/historique_europe/README.md` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/historique-europe) |
| `evaluation/moteur_v/analyses_conception/seuil.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (recherche/evaluation) |
| `.github/workflows/diagnostic_sources.yml` | 0.00 | 0.00 | 0 |  | workflow : aucune rupture de programmation |
| `sources_calendrier/sources/openfootball.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `etudes/audit_2026_12/selections.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `journal/journal_anticipation.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `.github/workflows/sonde_transfermarkt.yml` | 0.00 | 0.00 | 1 |  | workflow : aucune rupture de programmation |
| `journal/journal_validation.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `archetype_model/__init__.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `etudes/audit_2026_12/rejeu_es.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `tests/test_integration_v2r.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `etudes/audit_2026_12/feats.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `tests/test_v2r_sensibilite.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `tests/outils/best_selection.js` | 0.00 | 0.00 | 1 |  | tests et fixtures : référence de non-régression |
| `tests/test_echantillon_v2r.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `tests/test_journal_completion.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `config/matrice_categories.json` | 0.00 | 0.00 | 2 |  | seuils, paramètres et calibrations : aucun ajustement pendant la migration |
| `.github/workflows/football_data_collecte.yml` | 0.00 | 0.00 | 0 |  | workflow : aucune rupture de programmation |
| `etudes/categories_2026_11/run_x1m45_70.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `config/renseignements.json` | 0.00 | 0.00 | 4 |  | seuils, paramètres et calibrations : aucun ajustement pendant la migration |
| `etudes/moins35_2026_11/compare_ancienne_nouvelle.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `moteur_v/marches.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_sigma/suivi.py` | 0.01 | 0.00 | 4 |  | code d'un moteur : aucun changement de logique |
| `moteur_v2r/calibration.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `sources_calendrier/modele.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `theme.js` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/javascript) |
| `etudes/audit_2026_12/temoin_audit1.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `config/adaptive_parameters.json` | 0.00 | 0.00 | 0 |  | seuils, paramètres et calibrations : aucun ajustement pendant la migration |
| `sources_calendrier/reseau.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `config/filtre_championnat.json` | 0.00 | 0.00 | 1 |  | seuils, paramètres et calibrations : aucun ajustement pendant la migration |
| `moteur_v2r/selection.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `data/inventaire/comparaison_v1.0.0_vs_recomptage.md` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (football-data/inventaire) |
| `megapower/actifs.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `etudes/europe_2026_12/README.md` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `config/journal_calibrage.json` | 0.00 | 0.00 | 0 |  | seuils, paramètres et calibrations : aucun ajustement pendant la migration |
| `config/moteurs_desactives.json` | 0.00 | 0.00 | 0 |  | seuils, paramètres et calibrations : aucun ajustement pendant la migration |
| `config/sources_calendrier.json` | 0.00 | 0.00 | 0 |  | seuils, paramètres et calibrations : aucun ajustement pendant la migration |
| `journal/journal_persistance.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `requirements.txt` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (configuration/projet) |
| `etudes/v_total_buts/exp2_v.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `etudes/categories_2026_11/refreeze_marque.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `etudes/categories_2026_11/refreeze_dc12.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `tests/test_comparateur_moteurs.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `data/eerste_divisie/LISEZMOI.md` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (donnees/production) |
| `config/verif_pronostic.json` | 0.00 | 0.00 | 0 |  | seuils, paramètres et calibrations : aucun ajustement pendant la migration |
| `moteur_europe/socle/risk.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `docs/audit_gel/LISEZMOI.md` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `renseignements/__init__.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (logiciel/python) |
| `.github/workflows/diagnostic_pages.yml` | 0.00 | 0.00 | 0 |  | workflow : aucune rupture de programmation |
| `alpha_serie/marches.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `journal/journal_cotes.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `.github/workflows/journal-ci.yml` | 0.00 | 0.00 | 0 |  | workflow : aucune rupture de programmation |
| `moteur_europe/__init__.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/fixtures/matrice_scenarios_sample.json` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `.github/workflows/test-v3.yml` | 0.00 | 0.00 | 0 |  | workflow : aucune rupture de programmation |
| `moteur_selections/__init__.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `tests/conftest.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `config/megapower.json` | 0.00 | 0.00 | 1 |  | seuils, paramètres et calibrations : aucun ajustement pendant la migration |
| `archetype_model/h2h/__init__.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `matrice_scenarios/__init__.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `.gitignore` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (configuration/projet) |
| `config/adaptive_state.json` | 0.00 | 0.00 | 0 |  | seuils, paramètres et calibrations : aucun ajustement pendant la migration |
| `_headers` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (configuration/projet) |
| `archetype_model/backtest/__init__.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `archetype_model/statistics/__init__.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `archetype_model/signals/__init__.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `etudes/categories_2026_11/refreeze_x1m45.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `archetype_model/poisson/__init__.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `alpha_serie/__init__.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `evaluation/moteur_v/analyses_conception/replay_modele.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (recherche/evaluation) |
| `moteur_v/__init__.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `etudes/categories_2026_11/refreeze_moins35.py` | 0.00 | 0.00 | 1 |  | logiciel ou configuration (recherche/etudes) |
| `tests/test_journal_sequences.py` | 0.00 | 0.00 | 0 |  | tests et fixtures : référence de non-régression |
| `archetype_model/edv/__init__.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_omega/__init__.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `wrangler.jsonc` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (configuration/projet) |
| `megapower/__init__.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_europe/socle/__init__.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_v3/__init__.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_europe/cotes_archive.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `archetype_model/data/__init__.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_elites/__init__.py` | 0.00 | 0.00 | 1 |  | code d'un moteur : aucun changement de logique |
| `docs/enquete_assemblage_chargeur.diff` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (documentation/textes) |
| `sources_calendrier/sources/__init__.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `config/selections.json` | 0.00 | 0.00 | 0 |  | seuils, paramètres et calibrations : aucun ajustement pendant la migration |
| `moteur_europe/socle/value.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `journal/__init__.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `moteur_v2r/__init__.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `archetype_model/learning/__init__.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `verifie_resultats_archetype_model.py` | 0.00 | 0.00 | 0 |  | logiciel ou configuration (logiciel/python) |
| `moteur_omega/marches.py` | 0.01 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_europe/socle/decision.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `archetype_selector/__init__.py` | 0.00 | 0.00 | 1 |  | code d'un moteur : aucun changement de logique |
| `meilleures_selections/__init__.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_dc/__init__.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_europe_gamma/__init__.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_omega_v3/__init__.py` | 0.00 | 0.00 | 0 |  | code d'un moteur : aucun changement de logique |
| `moteur_sigma/__init__.py` | 0.00 | 0.00 | 1 |  | code d'un moteur : aucun changement de logique |
| `moteur_sigma_europe/__init__.py` | 0.00 | 0.00 | 1 |  | code d'un moteur : aucun changement de logique |
| `pat_selection/__init__.py` | 0.00 | 0.00 | 1 |  | code d'un moteur : aucun changement de logique |

## Conserver dans Git

137 fichiers, 7.99 Mio dans l'arbre, 14.32 Mio dans l'historique (toutes versions).

| Fichier | Arbre (Mio) | Historique compressé (Mio) | Commits 30 j | Risque | Raison |
|---|---:|---:|---:|---|---|
| `data/assemblage/equipes.json` | 1.55 | 7.71 | 84 |  | fichier du contrat moteur v1 (docs/CONTRAT_MOTEUR.md) : emplacement imposé, lu par contrat_moteur.py |
| `matchs_du_jour_filtre.json` | 0.02 | 0.74 | 59 |  | petit (17710 o) et historique léger (779382 o) : aucun gain à le déplacer |
| `matchs_demain_filtre.json` | 0.02 | 0.59 | 48 |  | petit (25798 o) et historique léger (620209 o) : aucun gain à le déplacer |
| `data.json` | 0.00 | 0.42 | 0 |  | petit (182 o) et historique léger (439159 o) : aucun gain à le déplacer |
| `data/comparaison_moteurs.json` | 0.01 | 0.20 | 59 |  | petit (12940 o) et historique léger (205822 o) : aucun gain à le déplacer |
| `data/meilleures_selections/classement.json` | 0.01 | 0.19 | 59 |  | servi au navigateur par pronostics_v3.html : l'adresse publique doit rester identique |
| `data/verif_pronostics/matrice_categories.json` | 0.09 | 0.16 | 25 |  | petit (94572 o) et historique léger (170917 o) : aucun gain à le déplacer |
| `data/selector/classement.json` | 0.03 | 0.16 | 21 |  | servi au navigateur par selector.html : l'adresse publique doit rester identique |
| `data/selections/cotes.json` | 0.00 | 0.15 | 28 |  | petit (3556 o) et historique léger (152822 o) : aucun gain à le déplacer |
| `data/selector/classements/2026-12-12.json` | 0.09 | 0.12 | 6 |  | servi au navigateur par selector.html : l'adresse publique doit rester identique |
| `data/correspondances/equipes.json` | 0.07 | 0.12 | 84 |  | fichier du contrat moteur v1 (docs/CONTRAT_MOTEUR.md) : emplacement imposé, lu par contrat_moteur.py |
| `data/football_data/manifest.json` | 0.03 | 0.12 | 59 |  | petit (28383 o) et historique léger (121537 o) : aucun gain à le déplacer |
| `data/football_data/raw/2627/E1.csv` | 0.12 | 0.11 | 6 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/normalized/2627/USA.jsonl` | 0.18 | 0.11 | 6 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/raw/2627/E3.csv` | 0.11 | 0.10 | 7 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/raw/2627/E2.csv` | 0.10 | 0.10 | 7 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/selections/page_selections.json` | 0.00 | 0.09 | 59 |  | servi au navigateur par pronostics_selections.html : l'adresse publique doit rester identique |
| `data/football_data/raw/2627/EC.csv` | 0.12 | 0.08 | 6 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/normalized/2627/E1.jsonl` | 0.16 | 0.08 | 6 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/europe/pronostics_europe.json` | 0.05 | 0.08 | 28 |  | petit (54594 o) et historique léger (83390 o) : aucun gain à le déplacer |
| `data/football_data/raw/2627/SP2.csv` | 0.09 | 0.08 | 6 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/normalized/2627/E3.jsonl` | 0.14 | 0.08 | 7 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/normalized/2627/E2.jsonl` | 0.14 | 0.08 | 7 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/sources_calendrier/mesure.json` | 0.01 | 0.08 | 59 |  | petit (12019 o) et historique léger (79012 o) : aucun gain à le déplacer |
| `data/football_data/normalized/2627/SP2.jsonl` | 0.12 | 0.07 | 6 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/raw/2627/I2.csv` | 0.08 | 0.06 | 6 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/raw/2627/SP1.csv` | 0.07 | 0.06 | 6 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/normalized/2627/BRA.jsonl` | 0.13 | 0.06 | 6 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/raw/2627/E0.csv` | 0.07 | 0.06 | 6 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/normalized/2627/I2.jsonl` | 0.11 | 0.06 | 6 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/raw/2627/nouvelles_ligues/ARG.csv` | 0.07 | 0.05 | 5 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/raw/2627/I1.csv` | 0.07 | 0.05 | 4 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/raw/2627/nouvelles_ligues/USA.csv` | 0.07 | 0.05 | 6 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/raw/2627/N1.csv` | 0.06 | 0.05 | 4 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/normalized/2627/SP1.jsonl` | 0.10 | 0.05 | 6 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/raw/2627/T1.csv` | 0.06 | 0.05 | 4 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/normalized/2627/E0.jsonl` | 0.09 | 0.05 | 6 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/normalized/2627/I1.jsonl` | 0.09 | 0.05 | 4 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/raw/2627/SC0.csv` | 0.05 | 0.05 | 6 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/raw/2627/D2.csv` | 0.06 | 0.05 | 4 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/normalized/2627/N1.jsonl` | 0.09 | 0.05 | 4 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/raw/2627/F2.csv` | 0.06 | 0.05 | 3 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/raw/2627/P1.csv` | 0.06 | 0.05 | 3 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/raw/2627/F1.csv` | 0.06 | 0.04 | 4 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/selector/classements/2026-12-14.json` | 0.00 | 0.04 | 12 |  | servi au navigateur par selector.html : l'adresse publique doit rester identique |
| `data/football_data/normalized/2627/T1.jsonl` | 0.09 | 0.04 | 4 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/normalized/2627/D2.jsonl` | 0.09 | 0.04 | 4 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/accueil/scores.json` | 0.03 | 0.04 | 12 |  | lu par des tests : à adapter avant tout déplacement |
| `data/football_data/raw/2627/D1.csv` | 0.05 | 0.04 | 4 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/normalized/2627/B1.jsonl` | 0.08 | 0.04 | 3 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/normalized/2627/F2.jsonl` | 0.08 | 0.04 | 3 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/normalized/2627/F1.jsonl` | 0.08 | 0.04 | 4 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/normalized/2627/P1.jsonl` | 0.08 | 0.04 | 3 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/raw/2627/SC1.csv` | 0.04 | 0.04 | 5 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/raw/2627/G1.csv` | 0.04 | 0.04 | 4 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/normalized/2627/D1.jsonl` | 0.07 | 0.03 | 4 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/normalized/2627/SC0.jsonl` | 0.07 | 0.03 | 6 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/raw/2627/SC2.csv` | 0.04 | 0.03 | 4 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/normalized/2627/EC.jsonl` | 0.15 | 0.03 | 6 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/raw/2627/B1.csv` | 0.06 | 0.03 | 3 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `diagnostic_liste_betpawa.txt` | 0.01 | 0.03 | 0 |  | petit (13051 o) et historique léger (32655 o) : aucun gain à le déplacer |
| `data/football_data/normalized/2627/G1.jsonl` | 0.06 | 0.03 | 4 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/raw/2627/SC3.csv` | 0.04 | 0.03 | 4 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/normalized/2627/SC1.jsonl` | 0.05 | 0.03 | 5 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/normalized/2627/MEX.jsonl` | 0.06 | 0.03 | 8 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/selections/a_venir.json` | 0.00 | 0.03 | 33 |  | petit (3217 o) et historique léger (28464 o) : aucun gain à le déplacer |
| `data/megapower/modele.json` | 0.01 | 0.03 | 4 |  | moteur retiré du site le 07/12/2026 (Megapower) : données gelées conservées comme historique |
| `data/football_data/raw/2627/nouvelles_ligues/BRA.csv` | 0.05 | 0.03 | 6 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/normalized/2627/NOR.jsonl` | 0.08 | 0.03 | 4 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/normalized/2627/ARG.jsonl` | 0.18 | 0.02 | 5 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `controle_saisons.json` | 0.00 | 0.02 | 84 |  | servi au navigateur par systeme.html : l'adresse publique doit rester identique |
| `data/football_data/raw/2627/nouvelles_ligues/NOR.csv` | 0.03 | 0.02 | 4 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/normalized/2627/SC2.jsonl` | 0.05 | 0.02 | 4 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/normalized/2627/SWE.jsonl` | 0.08 | 0.02 | 2 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/selector/classements/2026-12-15.json` | 0.03 | 0.02 | 13 |  | servi au navigateur par selector.html : l'adresse publique doit rester identique |
| `data/football_data/normalized/2627/SC3.jsonl` | 0.05 | 0.02 | 4 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/normalized/2627/JPN.jsonl` | 0.06 | 0.02 | 4 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/selector/classements/2026-12-11.json` | 0.08 | 0.02 | 3 |  | servi au navigateur par selector.html : l'adresse publique doit rester identique |
| `data/selections/diagnostic_betpawa.txt` | 0.00 | 0.02 | 54 |  | petit (1352 o) et historique léger (20322 o) : aucun gain à le déplacer |
| `data/eerste_divisie/matchs.json` | 0.08 | 0.02 | 0 |  | petit (80437 o) et historique léger (19721 o) : aucun gain à le déplacer |
| `data/football_data/normalized/2627/ROU.jsonl` | 0.05 | 0.02 | 4 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/normalized/2627/IRL.jsonl` | 0.06 | 0.02 | 0 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/normalized/2627/CHN.jsonl` | 0.09 | 0.02 | 0 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/raw/2627/nouvelles_ligues/JPN.csv` | 0.02 | 0.02 | 4 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/calibrage_externe.json` | 0.00 | 0.02 | 28 |  | petit (543 o) et historique léger (18574 o) : aucun gain à le déplacer |
| `data/football_data/raw/2627/nouvelles_ligues/MEX.csv` | 0.02 | 0.02 | 8 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/normalized/2627/FIN.jsonl` | 0.06 | 0.02 | 0 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/normalized/2627/POL.jsonl` | 0.06 | 0.02 | 4 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/verif_pronostics/bilan.json` | 0.00 | 0.02 | 48 |  | servi au navigateur par selector.html : l'adresse publique doit rester identique |
| `data/football_data/raw/2627/nouvelles_ligues/POL.csv` | 0.02 | 0.02 | 4 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/selector/classements/2026-12-17.json` | 0.04 | 0.02 | 8 |  | servi au navigateur par selector.html : l'adresse publique doit rester identique |
| `data/football_data/raw/2627/nouvelles_ligues/ROU.csv` | 0.02 | 0.02 | 4 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/accueil/tickets_accueil.json` | 0.00 | 0.01 | 37 |  | servi au navigateur par index.html : l'adresse publique doit rester identique |
| `data/verif_pronostics/juste_prix_moins35.jsonl` | 0.06 | 0.01 | 1 |  | petit (61150 o) et historique léger (14887 o) : aucun gain à le déplacer |
| `data/selector/classements/2026-12-18.json` | 0.08 | 0.01 | 2 |  | servi au navigateur par selector.html : l'adresse publique doit rester identique |
| `data/selector/classements/2026-12-09.json` | 0.05 | 0.01 | 2 |  | servi au navigateur par selector.html : l'adresse publique doit rester identique |
| `panier.json` | 0.00 | 0.01 | 0 |  | petit (3643 o) et historique léger (13607 o) : aucun gain à le déplacer |
| `data/sources_calendrier/historique.json` | 0.04 | 0.01 | 59 |  | petit (44815 o) et historique léger (13214 o) : aucun gain à le déplacer |
| `data/controles/football_data.json` | 0.00 | 0.01 | 84 |  | servi au navigateur par systeme.html : l'adresse publique doit rester identique |
| `data/football_data/raw/2627/nouvelles_ligues/SWE.csv` | 0.03 | 0.01 | 2 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/normalized/2627/AUT.jsonl` | 0.03 | 0.01 | 4 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/normalized/2627/DNK.jsonl` | 0.03 | 0.01 | 3 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/raw/2627/nouvelles_ligues/AUT.csv` | 0.01 | 0.01 | 4 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/raw/2627/nouvelles_ligues/SWZ.csv` | 0.01 | 0.01 | 4 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/raw/2627/nouvelles_ligues/CHN.csv` | 0.03 | 0.01 | 0 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/alpha_serie/bilan.json` | 0.00 | 0.01 | 34 |  | moteur retiré du site le 07/12/2026 (alpha) : données gelées conservées comme historique |
| `data/selector/classements/2026-12-16.json` | 0.02 | 0.01 | 10 |  | servi au navigateur par selector.html : l'adresse publique doit rester identique |
| `data/football_data/raw/2627/nouvelles_ligues/IRL.csv` | 0.02 | 0.01 | 0 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/raw/2627/nouvelles_ligues/DNK.csv` | 0.01 | 0.01 | 3 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/verif_pronostics/resultats_manuels.json` | 0.03 | 0.01 | 0 |  | petit (27403 o) et historique léger (7683 o) : aucun gain à le déplacer |
| `data/football_data/raw/2627/nouvelles_ligues/FIN.csv` | 0.02 | 0.01 | 0 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/selector/modele.json` | 0.02 | 0.01 | 5 |  | servi au navigateur par selector.html : l'adresse publique doit rester identique |
| `data/selector/classements/2026-12-10.json` | 0.07 | 0.01 | 3 |  | servi au navigateur par selector.html : l'adresse publique doit rester identique |
| `data/audit_telemetry.json` | 0.08 | 0.01 | 0 |  | servi au navigateur par admin.html : l'adresse publique doit rester identique |
| `data/football_data/normalized/2627/SWZ.jsonl` | 0.04 | 0.00 | 4 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/verif_pronostics/categories_zones.json` | 0.01 | 0.00 | 6 |  | petit (12991 o) et historique léger (4128 o) : aucun gain à le déplacer |
| `bilan_archetype_model.json` | 0.01 | 0.00 | 0 |  | petit (6309 o) et historique léger (3954 o) : aucun gain à le déplacer |
| `data/meilleures_selections/historique_calibrations.json` | 0.01 | 0.00 | 4 |  | petit (5361 o) et historique léger (3817 o) : aucun gain à le déplacer |
| `data/tickets_note/page.json` | 0.03 | 0.00 | 2 |  | servi au navigateur par tickets.html : l'adresse publique doit rester identique |
| `data/pat_selection/parametres.json` | 0.00 | 0.00 | 12 |  | petit (2605 o) et historique léger (2140 o) : aucun gain à le déplacer |
| `data/europe/alias_livescore.json` | 0.00 | 0.00 | 0 |  | petit (2749 o) et historique léger (1765 o) : aucun gain à le déplacer |
| `data/verif_pronostics/regle_plus25.json` | 0.00 | 0.00 | 1 |  | petit (1415 o) et historique léger (1740 o) : aucun gain à le déplacer |
| `data/renseignements/fotmob/bilan.json` | 0.00 | 0.00 | 11 |  | servi au navigateur par selector.html : l'adresse publique doit rester identique |
| `betpawa_urls.txt` | 0.00 | 0.00 | 0 |  | petit (588 o) et historique léger (952 o) : aucun gain à le déplacer |
| `data/verif_pronostics/juste_prix_moins35.json` | 0.00 | 0.00 | 1 |  | petit (2522 o) et historique léger (948 o) : aucun gain à le déplacer |
| `data/audit_status.json` | 0.00 | 0.00 | 0 |  | servi au navigateur par admin.html : l'adresse publique doit rester identique |
| `data/verif_pronostics/regle_buts.json` | 0.00 | 0.00 | 4 |  | petit (1581 o) et historique léger (890 o) : aucun gain à le déplacer |
| `data/verif_pronostics/etude_regles.json` | 0.00 | 0.00 | 1 |  | petit (4400 o) et historique léger (853 o) : aucun gain à le déplacer |
| `data/selections/etude_parametres.json` | 0.00 | 0.00 | 0 |  | petit (4517 o) et historique léger (700 o) : aucun gain à le déplacer |
| `data/football_data/normalized/2627/RUS.jsonl` | 0.01 | 0.00 | 0 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/football_data/raw/2627/nouvelles_ligues/RUS.csv` | 0.00 | 0.00 | 0 |  | Football-Data saison en cours : réécrit chaque nuit, petit, lu par le contrat moteur et l'assemblage |
| `data/europe/liens_equipes.json` | 0.00 | 0.00 | 0 |  | petit (769 o) et historique léger (533 o) : aucun gain à le déplacer |
| `data/football_data/demande_snapshot.txt` | 0.00 | 0.00 | 0 |  | petit (175 o) et historique léger (415 o) : aucun gain à le déplacer |
| `data/renseignements/bilan.json` | 0.00 | 0.00 | 2 |  | servi au navigateur par selector.html : l'adresse publique doit rester identique |
| `data/demande_rattrapage_scores.txt` | 0.00 | 0.00 | 0 |  | petit (133 o) et historique léger (164 o) : aucun gain à le déplacer |
| `data/filtre_championnat/bilan.json` | 0.00 | 0.00 | 1 |  | servi au navigateur par selector.html : l'adresse publique doit rester identique |
| `data/football_data/demande_collecte.txt` | 0.00 | 0.00 | 0 |  | petit (107 o) et historique léger (103 o) : aucun gain à le déplacer |

## Externaliser — lot 1 : Études, recherches, aperçus et diagnostics terminés

138 fichiers, 26.10 Mio dans l'arbre, 28.99 Mio dans l'historique (toutes versions).

| Fichier | Arbre (Mio) | Historique compressé (Mio) | Commits 30 j | Risque | Raison |
|---|---:|---:|---:|---|---|
| `data/calibration_p1/captures/p1_bureau.png` | 0.46 | 11.73 | 32 | faible | famille diagnostic/captures-ecran |
| `data/calibration_p1/captures/p1_mobile.png` | 0.29 | 6.03 | 32 | faible | famille diagnostic/captures-ecran |
| `docs/apercus/harmonisation/v3_carte_detaillee_avant_apres.jpg` | 1.48 | 1.35 | 0 | faible | famille documentation/apercus |
| `docs/apercus/accueil-prototype/iphone-nuit.png` | 1.36 | 1.31 | 0 | faible | famille documentation/apercus |
| `docs/apercus/accueil-prototype/iphone-clair.png` | 1.29 | 1.25 | 0 | faible | famille documentation/apercus |
| `evaluation/snapshot_historique_moteur_v2_6_9.json` | 4.73 | 0.82 | 0 | élevé | famille recherche/evaluation |
| `docs/apercus/accueil-prototype/ordinateur.png` | 0.67 | 0.64 | 0 | faible | famille documentation/apercus |
| `docs/apercus/harmonisation/v2_carte_detaillee_avant_apres.jpg` | 0.57 | 0.49 | 0 | faible | famille documentation/apercus |
| `diagnostic/betpawa_combines.json` | 0.06 | 0.42 | 59 | élevé | famille diagnostic/captures |
| `docs/apercus/pages/journal-apres-iphone-nuit.png` | 0.25 | 0.25 | 0 | faible | famille documentation/apercus |
| `docs/apercus/pages/journal-avant-iphone.png` | 0.25 | 0.24 | 0 | faible | famille documentation/apercus |
| `docs/apercus/pages/journal-apres-iphone.png` | 0.25 | 0.24 | 0 | faible | famille documentation/apercus |
| `docs/audit_gel_omega_alpha/resultats/rejeu_alpha_detail.json.gz` | 0.22 | 0.22 | 0 | faible | famille documentation/resultats-etudes |
| `docs/apercus/pages/pronostics_v3-apres-iphone-nuit.png` | 0.22 | 0.21 | 0 | faible | famille documentation/apercus |
| `docs/apercus/pages/pronostics_v3-apres-iphone.png` | 0.22 | 0.21 | 0 | faible | famille documentation/apercus |
| `docs/apercus/pages/pronostics_v3-avant-iphone.png` | 0.22 | 0.21 | 0 | faible | famille documentation/apercus |
| `docs/apercus/pages/archetype-apres-iphone-nuit.png` | 0.22 | 0.21 | 0 | faible | famille documentation/apercus |
| `docs/apercus/pages/archetype-apres-iphone.png` | 0.21 | 0.20 | 0 | faible | famille documentation/apercus |
| `docs/apercus/pages/archetype-avant-iphone.png` | 0.21 | 0.20 | 0 | faible | famille documentation/apercus |
| `docs/regles_gelees_matrice_2026-10-16.json` | 1.64 | 0.19 | 0 | faible | famille documentation/resultats-etudes |
| `docs/apercus/pages/accueil-prototype-iphone.png` | 0.19 | 0.19 | 0 | faible | famille documentation/apercus |
| `docs/apercus/harmonisation/v2_iphone_avant_apres.jpg` | 0.20 | 0.18 | 0 | faible | famille documentation/apercus |
| `docs/apercus/harmonisation/v3_iphone_avant_apres.jpg` | 0.21 | 0.18 | 0 | faible | famille documentation/apercus |
| `fixture_rejeu_10092026.json` | 1.33 | 0.16 | 0 | faible | fichier à la racine non réécrit (moins de 10 commits en 30 jours) : artefact d'étude ou de rejeu |
| `diagnostic/sources/www_football_data_co_uk_new_arg_csv.csv` | 0.83 | 0.16 | 0 | faible | famille diagnostic/captures |
| `evaluation/snapshot_moteur_v2_6_9_2026-09-20.json` | 0.73 | 0.13 | 0 | moyen | famille recherche/evaluation |
| `docs/alpha_campagne.json` | 0.68 | 0.12 | 0 | faible | famille documentation/resultats-etudes |
| `diagnostic/sources/www_football_data_co_uk_new_jpn_csv.csv` | 0.55 | 0.11 | 0 | faible | famille diagnostic/captures |
| `docs/apercus/accueil-prototype/ticket-iphone-detail.png` | 0.11 | 0.10 | 0 | faible | famille documentation/apercus |
| `docs/apercus/pages/panier-apres-iphone-nuit.png` | 0.10 | 0.09 | 0 | faible | famille documentation/apercus |
| `docs/apercus/pages/panier-apres-iphone.png` | 0.09 | 0.08 | 0 | faible | famille documentation/apercus |
| `docs/apercus/pages/panier-avant-iphone.png` | 0.08 | 0.07 | 0 | faible | famille documentation/apercus |
| `docs/audit_gel_omega_alpha/resultats/rejeu_omega_detail.json.gz` | 0.07 | 0.07 | 0 | faible | famille documentation/resultats-etudes |
| `diagnostic/sources/www_football_data_co_uk_new_irl_csv.csv` | 0.33 | 0.07 | 0 | faible | famille diagnostic/captures |
| `docs/apercus/harmonisation/v2_ordinateur_avant_apres.jpg` | 0.07 | 0.06 | 0 | faible | famille documentation/apercus |
| `docs/apercus/harmonisation/v3_ordinateur_avant_apres.jpg` | 0.08 | 0.06 | 0 | faible | famille documentation/apercus |
| `diagnostic/pages/barnsley.html` | 0.33 | 0.05 | 0 | faible | lu par des tests : à adapter avant tout déplacement |
| `docs/alpha_robustesse_validation.json` | 0.23 | 0.05 | 0 | faible | famille documentation/resultats-etudes |
| `docs/omega_solidite.json` | 0.01 | 0.05 | 23 | élevé | famille documentation/resultats-etudes |
| `diagnostic/sources/www_football_data_co_uk_mmz4281_2526_n1_csv.csv` | 0.15 | 0.04 | 0 | faible | famille diagnostic/captures |
| `docs/omega_validation.json` | 0.23 | 0.04 | 0 | élevé | famille documentation/resultats-etudes |
| `docs/alpha_solidite.json` | 0.01 | 0.04 | 23 | élevé | famille documentation/resultats-etudes |
| `evaluation/scores_historique_moteur_v2_6_9.json` | 0.12 | 0.04 | 0 | élevé | famille recherche/evaluation |
| `docs/etude_affichage_v2_v3_paris.csv` | 0.11 | 0.02 | 0 | faible | famille documentation/resultats-etudes |
| `diagnostic/sources/www_foot_direct_com_equipe_the_new_saints_fc.html` | 0.20 | 0.02 | 0 | faible | famille diagnostic/captures |
| `diagnostic/sources/prod_public_api_livescore_com_v1_api_app_date_soccer_20261013_1_mcc_int_countrycode_cm.html` | 0.13 | 0.02 | 0 | faible | famille diagnostic/captures |
| `docs/validation_matrice_2026-10-18.json` | 0.13 | 0.02 | 0 | faible | famille documentation/resultats-etudes |
| `diagnostic/sources/www_football_data_co_uk_fixtures_csv.csv` | 0.05 | 0.01 | 0 | faible | famille diagnostic/captures |
| `etudes/selector_2026_12/resultats_reel.json` | 0.04 | 0.01 | 5 | faible | famille recherche/etudes |
| `docs/audit_pronostics_geles.json` | 0.13 | 0.01 | 0 | faible | famille documentation/resultats-etudes |
| `etudes/audit_2026_12/prix_betpawa.json` | 0.05 | 0.01 | 1 | faible | famille recherche/etudes |
| `docs/omega_v3_audit.json` | 0.10 | 0.01 | 0 | faible | famille documentation/resultats-etudes |
| `diagnostic/sources/www_football_data_co_uk_mmz4281_2627_e1_csv.csv` | 0.04 | 0.01 | 0 | faible | famille diagnostic/captures |
| `docs/audit_matrice_scenarios_2026-10-18.json` | 0.05 | 0.01 | 0 | faible | famille documentation/resultats-etudes |
| `docs/dc_validation.json` | 0.09 | 0.01 | 0 | élevé | famille documentation/resultats-etudes |
| `etudes/selector_2026_12/resultats_rejeu.json` | 0.08 | 0.01 | 1 | faible | famille recherche/etudes |
| `docs/omega_v3_marches_A_B_C.csv` | 0.06 | 0.01 | 0 | élevé | famille documentation/resultats-etudes |
| `diagnostic/sources/www_foot_direct_com_equipe_the_new_saints_fc_resultats.html` | 0.06 | 0.01 | 0 | faible | famille diagnostic/captures |
| `diagnostic/sources/www_livescore_com_fr_football_ligue_des_champions_.html` | 0.03 | 0.01 | 0 | faible | famille diagnostic/captures |
| `diagnostic/sources/www_livescore_com_fr_football_team_manchester_city_.html` | 0.03 | 0.01 | 0 | faible | famille diagnostic/captures |
| `diagnostic/sources/www_football_data_co_uk_mmz4281_2627_n1_csv.csv` | 0.03 | 0.01 | 0 | faible | famille diagnostic/captures |
| `diagnostic/sources/www_football_data_co_uk_downloadm_php.html` | 0.10 | 0.01 | 0 | faible | famille diagnostic/captures |
| `evaluation/rapport_historique_2026-09-21_390matchs.txt` | 0.03 | 0.01 | 0 | faible | famille recherche/evaluation |
| `diagnostic/pages/bradford.html` | 0.34 | 0.01 | 0 | faible | lu par des tests : à adapter avant tout déplacement |
| `docs/elites_etude.json` | 0.01 | 0.01 | 11 | élevé | famille documentation/resultats-etudes |
| `evaluation/moteur_v/jeu_reglage_ids.json` | 0.01 | 0.01 | 0 | élevé | famille recherche/evaluation |
| `docs/omega_v3_validation.json` | 0.03 | 0.01 | 0 | faible | famille documentation/resultats-etudes |
| `diagnostic/sources/www_football_data_co_uk_englandm_php.html` | 0.06 | 0.01 | 0 | faible | famille diagnostic/captures |
| `docs/omega_historique.json` | 0.00 | 0.01 | 22 | élevé | famille documentation/resultats-etudes |
| `diagnostic/pages/pineto.html` | 0.31 | 0.01 | 0 | faible | lu par des tests : à adapter avant tout déplacement |
| `docs/recalage_familles.json` | 0.02 | 0.01 | 0 | faible | famille documentation/resultats-etudes |
| `diagnostic/pages/cosenza.html` | 0.31 | 0.01 | 0 | faible | lu par des tests : à adapter avant tout déplacement |
| `docs/omega_v3_marches_exemple.csv` | 0.05 | 0.01 | 0 | élevé | famille documentation/resultats-etudes |
| `diagnostic/pages/the_new_saints.html` | 0.30 | 0.01 | 0 | faible | lu par des tests : à adapter avant tout déplacement |
| `diagnostic/pages/salernitana.html` | 0.31 | 0.01 | 0 | faible | lu par des tests : à adapter avant tout déplacement |
| `docs/omega_ponderation.json` | 0.00 | 0.01 | 26 | élevé | famille documentation/resultats-etudes |
| `etudes/audit_2026_12/portefeuilles_geles.json` | 0.06 | 0.01 | 1 | faible | famille recherche/etudes |
| `diagnostic/pages/aston_villa.html` | 0.29 | 0.01 | 0 | faible | lu par des tests : à adapter avant tout déplacement |
| `diagnostic/pages/colwyn_bay.html` | 0.29 | 0.01 | 0 | faible | lu par des tests : à adapter avant tout déplacement |
| `diagnostic/sources/www_football_data_co_uk_new_league_fixtures_csv.csv` | 0.01 | 0.00 | 0 | faible | famille diagnostic/captures |
| `ci_rapport/rapport.txt` | 0.00 | 0.00 | 0 | faible | famille diagnostic/ci |
| `diagnostic/sources/www_football_data_co_uk_data_php.html` | 0.04 | 0.00 | 0 | faible | famille diagnostic/captures |
| `docs/enquete_assemblage_matchs.json` | 0.03 | 0.00 | 0 | faible | famille documentation/resultats-etudes |
| `etudes/selector_2026_12/resultats_calibration_marches.json` | 0.02 | 0.00 | 2 | faible | famille recherche/etudes |
| `diagnostic/sources/www_forebet_com_robots_txt.txt` | 0.01 | 0.00 | 0 | faible | famille diagnostic/captures |
| `docs/sigma_europe_etude.json` | 0.01 | 0.00 | 3 | élevé | famille documentation/resultats-etudes |
| `diagnostic/pages/antigua.html` | 0.24 | 0.00 | 0 | faible | lu par des tests : à adapter avant tout déplacement |
| `docs/dc_audit_resultats.json` | 0.01 | 0.00 | 0 | faible | famille documentation/resultats-etudes |
| `diagnostic/resultat_sources.json` | 0.00 | 0.00 | 0 | faible | famille diagnostic/captures |
| `etudes/selector_2026_12/resultats_garde_fou_marches.json` | 0.02 | 0.00 | 1 | faible | famille recherche/etudes |
| `diagnostic/sources/www_football_data_co_uk_notes_txt.txt` | 0.01 | 0.00 | 0 | faible | famille diagnostic/captures |
| `docs/calibration_croisements.json` | 0.01 | 0.00 | 0 | faible | famille documentation/resultats-etudes |
| `docs/omega_v3_evaluation.json` | 0.01 | 0.00 | 0 | faible | famille documentation/resultats-etudes |
| `docs/juges_backtest.json` | 0.01 | 0.00 | 0 | faible | famille documentation/resultats-etudes |
| `etudes/audit_2026_12/resultats_accord_wf.txt` | 0.01 | 0.00 | 1 | faible | famille recherche/etudes |
| `diagnostic/sources/www_forebet_com_fr_football_matches_silkeborg_viborg_ff_2469541.html` | 0.01 | 0.00 | 0 | faible | famille diagnostic/captures |
| `diagnostic/sources/www_forebet_com_fr_teams_silkeborg_if.html` | 0.01 | 0.00 | 0 | faible | famille diagnostic/captures |
| `diagnostic/sources/www_forebet_com_fr_termsofuse.html` | 0.01 | 0.00 | 0 | faible | famille diagnostic/captures |
| `etudes/audit_2026_12/controle_cotes.csv` | 0.01 | 0.00 | 1 | faible | famille recherche/etudes |
| `evaluation/scores_moteur_v2_6_9_2026-09-20.json` | 0.01 | 0.00 | 0 | faible | famille recherche/evaluation |
| `diagnostic/resultat_capture.json` | 0.01 | 0.00 | 0 | faible | famille diagnostic/captures |
| `docs/sigma_etude.json` | 0.00 | 0.00 | 3 | élevé | famille documentation/resultats-etudes |
| `docs/chargeur_identites_comparaison.json` | 0.01 | 0.00 | 0 | faible | famille documentation/resultats-etudes |
| `docs/reglage_rentabilite_2026-10-18.json` | 0.01 | 0.00 | 0 | faible | famille documentation/resultats-etudes |
| `diagnostic/sources_a_tester.txt` | 0.00 | 0.00 | 0 | moyen | famille diagnostic/captures |
| `etudes/selector_2026_12/resultats_productivite.json` | 0.01 | 0.00 | 1 | faible | famille recherche/etudes |
| `docs/alpha_serie_backtest.json` | 0.01 | 0.00 | 0 | faible | famille documentation/resultats-etudes |
| `docs/omega_v3_poisson.json` | 0.01 | 0.00 | 0 | faible | famille documentation/resultats-etudes |
| `evaluation/matchs_a_renseigner_2026-09-20.txt` | 0.00 | 0.00 | 0 | faible | famille recherche/evaluation |
| `docs/croisements_2026-10-18.json` | 0.01 | 0.00 | 0 | faible | famille documentation/resultats-etudes |
| `docs/parametres_comportement.json` | 0.00 | 0.00 | 0 | faible | famille documentation/resultats-etudes |
| `docs/audit_gel_omega_alpha/resultats/rejeu_synthese.json` | 0.00 | 0.00 | 0 | faible | famille documentation/resultats-etudes |
| `evaluation/rapport_historique_2026-09-21.txt` | 0.03 | 0.00 | 0 | faible | famille recherche/evaluation |
| `evaluation/moteur_v/ids_cotes_apres_ko.json` | 0.00 | 0.00 | 0 | faible | lu par des tests : à adapter avant tout déplacement |
| `docs/omega_v3_audit_par_marche.csv` | 0.00 | 0.00 | 0 | faible | famille documentation/resultats-etudes |
| `diagnostic/sources/www_football_data_co_uk_all_new_data_php.html` | 0.03 | 0.00 | 0 | faible | famille diagnostic/captures |
| `docs/parametres_comportement_fenetre_complete.json` | 0.00 | 0.00 | 0 | faible | famille documentation/resultats-etudes |
| `diagnostic/pages_a_capturer.txt` | 0.00 | 0.00 | 0 | moyen | famille diagnostic/captures |
| `etudes/audit_2026_12/resultats_wf_sigma.txt` | 0.00 | 0.00 | 1 | faible | famille recherche/etudes |
| `etudes/selector_2026_12/resultats_rejeu_saisons.txt` | 0.00 | 0.00 | 1 | faible | famille recherche/etudes |
| `docs/run_reglage_rentabilite.py.txt` | 0.00 | 0.00 | 0 | faible | famille documentation/resultats-etudes |
| `evaluation/moteur_v/essai_ids_10_10.json` | 0.01 | 0.00 | 0 | faible | lu par des tests : à adapter avant tout déplacement |
| `diagnostic/sources/www_football_data_co_uk_robots_txt.txt` | 0.00 | 0.00 | 0 | faible | famille diagnostic/captures |
| `etudes/audit_2026_12/marches_fiables.json` | 0.00 | 0.00 | 1 | faible | famille recherche/etudes |
| `etudes/audit_2026_12/marches_sigma.json` | 0.00 | 0.00 | 1 | faible | famille recherche/etudes |
| `diagnostic/sources/www_foot_direct_com_robots_txt.txt` | 0.00 | 0.00 | 0 | faible | famille diagnostic/captures |
| `docs/juges_parametres.json` | 0.00 | 0.00 | 0 | faible | famille documentation/resultats-etudes |
| `evaluation/snapshot_moteur_v2_6_9_2026-09-20.json.sha256` | 0.00 | 0.00 | 0 | faible | famille recherche/evaluation |
| `evaluation/scores_historique_moteur_v2_6_9.json.sha256` | 0.00 | 0.00 | 0 | faible | famille recherche/evaluation |
| `evaluation/snapshot_historique_moteur_v2_6_9.json.sha256` | 0.00 | 0.00 | 0 | faible | lu par des tests : à adapter avant tout déplacement |
| `etudes/europe_2026_12/elo_params.json` | 0.00 | 0.00 | 1 | faible | famille recherche/etudes |
| `diagnostic/sources/api_sofascore_com_api_v1_search_all_q_manchester_20city.html` | 0.00 | 0.00 | 0 | faible | famille diagnostic/captures |
| `diagnostic/sources/api_sofascore_com_api_v1_team_17_events_last_0.html` | 0.00 | 0.00 | 0 | faible | famille diagnostic/captures |
| `diagnostic/sources/www_sofascore_com_football_team_manchester_city_17.html` | 0.00 | 0.00 | 0 | faible | famille diagnostic/captures |
| `etudes/audit_2026_12/.gitignore` | 0.00 | 0.00 | 1 | faible | famille recherche/etudes |
| `diagnostic/sources/fr_besoccer_com_equipe_matchs_the_new_saints_fc.html` | 0.00 | 0.00 | 0 | faible | famille diagnostic/captures |
| `diagnostic/sources/fr_besoccer_com_equipe_matchs_manchester_city.html` | 0.00 | 0.00 | 0 | faible | famille diagnostic/captures |
| `diagnostic/sources/fr_besoccer_com_robots_txt.txt` | 0.00 | 0.00 | 0 | faible | famille diagnostic/captures |

## Externaliser — lot 2 : Archives européennes et internationales

201 fichiers, 14.23 Mio dans l'arbre, 1.67 Mio dans l'historique (toutes versions).

| Fichier | Arbre (Mio) | Historique compressé (Mio) | Commits 30 j | Risque | Raison |
|---|---:|---:|---:|---|---|
| `data/europe/livescore/2026-10-24.json` | 0.13 | 0.02 | 0 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/coupes/2024-25.json` | 0.32 | 0.02 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-10-17.json` | 0.13 | 0.02 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-09-12.json` | 0.13 | 0.02 | 0 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/2019.json` | 0.23 | 0.02 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-10-10.json` | 0.12 | 0.02 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-09-05.json` | 0.12 | 0.02 | 0 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/2024.json` | 0.25 | 0.02 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-08-29.json` | 0.11 | 0.02 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-09-19.json` | 0.12 | 0.02 | 0 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/2011.json` | 0.22 | 0.02 | 1 | faible | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/2023.json` | 0.21 | 0.02 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-10-31.json` | 0.13 | 0.02 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-11-07.json` | 0.11 | 0.02 | 0 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/2008.json` | 0.22 | 0.02 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-10-18.json` | 0.10 | 0.02 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-11-21.json` | 0.10 | 0.02 | 1 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/2012.json` | 0.20 | 0.02 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-08-22.json` | 0.10 | 0.02 | 0 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/2015.json` | 0.21 | 0.02 | 1 | faible | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/2021.json` | 0.22 | 0.02 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-09-06.json` | 0.10 | 0.02 | 0 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/coupes/2025-26.json` | 0.21 | 0.02 | 1 | faible | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/2004.json` | 0.21 | 0.02 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-08-15.json` | 0.10 | 0.02 | 0 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/2026.json` | 0.19 | 0.02 | 1 | faible | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/2000.json` | 0.21 | 0.02 | 1 | faible | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/2001.json` | 0.21 | 0.02 | 1 | faible | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/2025.json` | 0.20 | 0.02 | 1 | faible | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/2007.json` | 0.19 | 0.02 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-11-28.json` | 0.10 | 0.02 | 1 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/2003.json` | 0.19 | 0.02 | 1 | faible | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/2016.json` | 0.18 | 0.02 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-09-20.json` | 0.10 | 0.02 | 0 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/2013.json` | 0.19 | 0.02 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-09-13.json` | 0.09 | 0.02 | 0 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/2017.json` | 0.18 | 0.02 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-10-03.json` | 0.09 | 0.02 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-10-25.json` | 0.10 | 0.02 | 0 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/2018.json` | 0.18 | 0.02 | 1 | faible | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/2009.json` | 0.18 | 0.02 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-10-11.json` | 0.09 | 0.02 | 0 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/2022.json` | 0.19 | 0.02 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-08-08.json` | 0.10 | 0.02 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-11-01.json` | 0.09 | 0.02 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-12-05.json` | 0.09 | 0.01 | 1 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/2014.json` | 0.17 | 0.01 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-11-08.json` | 0.09 | 0.01 | 0 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/1997.json` | 0.18 | 0.01 | 1 | faible | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/2010.json` | 0.17 | 0.01 | 1 | faible | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/1999.json` | 0.15 | 0.01 | 1 | faible | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/2006.json` | 0.16 | 0.01 | 1 | faible | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/1996.json` | 0.17 | 0.01 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-09-26.json` | 0.09 | 0.01 | 0 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/2002.json` | 0.15 | 0.01 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-08-30.json` | 0.08 | 0.01 | 0 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/2005.json` | 0.16 | 0.01 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-12-12.json` | 0.07 | 0.01 | 1 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/1993.json` | 0.16 | 0.01 | 1 | faible | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/1998.json` | 0.15 | 0.01 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-11-14.json` | 0.08 | 0.01 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-11-29.json` | 0.07 | 0.01 | 1 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-08-16.json` | 0.06 | 0.01 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-08-23.json` | 0.06 | 0.01 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-12-06.json` | 0.06 | 0.01 | 1 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/1995.json` | 0.13 | 0.01 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-09-27.json` | 0.06 | 0.01 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-11-22.json` | 0.07 | 0.01 | 1 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-08-01.json` | 0.06 | 0.01 | 0 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/coupes/2022-23.json` | 0.14 | 0.01 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-10-04.json` | 0.06 | 0.01 | 0 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/1992.json` | 0.12 | 0.01 | 1 | faible | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/1994.json` | 0.12 | 0.01 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-12-13.json` | 0.06 | 0.01 | 1 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-08-09.json` | 0.05 | 0.01 | 0 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/coupes/2023-24.json` | 0.14 | 0.01 | 1 | faible | historique des matchs européens et internationaux |
| `data/historique_europe/coupes/2021-22.json` | 0.13 | 0.01 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-11-15.json` | 0.06 | 0.01 | 1 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/1991.json` | 0.10 | 0.01 | 1 | faible | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/1990.json` | 0.09 | 0.01 | 1 | faible | historique des matchs européens et internationaux |
| `data/historique_europe/coupes/2020-21.json` | 0.11 | 0.01 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-08-02.json` | 0.05 | 0.01 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-08-28.json` | 0.04 | 0.01 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-09-11.json` | 0.03 | 0.01 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-09-16.json` | 0.04 | 0.01 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-10-23.json` | 0.03 | 0.01 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-10-09.json` | 0.03 | 0.01 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-08-31.json` | 0.04 | 0.01 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-09-18.json` | 0.03 | 0.01 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-09-04.json` | 0.03 | 0.01 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-08-21.json` | 0.03 | 0.01 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-08-14.json` | 0.03 | 0.01 | 0 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/internationaux/2020.json` | 0.07 | 0.01 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-10-27.json` | 0.03 | 0.01 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-10-28.json` | 0.03 | 0.01 | 0 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/coupes/2008-09.json` | 0.07 | 0.01 | 1 | faible | historique des matchs européens et internationaux |
| `data/historique_europe/coupes/2006-07.json` | 0.07 | 0.01 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-10-16.json` | 0.03 | 0.01 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-11-06.json` | 0.03 | 0.01 | 0 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/coupes/2003-04.json` | 0.07 | 0.01 | 1 | faible | historique des matchs européens et internationaux |
| `data/historique_europe/coupes/1999-00.json` | 0.08 | 0.01 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-10-13.json` | 0.03 | 0.01 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-10-30.json` | 0.03 | 0.01 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-11-20.json` | 0.03 | 0.01 | 1 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/coupes/2010-11.json` | 0.07 | 0.01 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-08-07.json` | 0.03 | 0.01 | 0 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/coupes/2002-03.json` | 0.08 | 0.01 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-09-15.json` | 0.03 | 0.01 | 0 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/coupes/2009-10.json` | 0.07 | 0.01 | 1 | faible | historique des matchs européens et internationaux |
| `data/historique_europe/coupes/2001-02.json` | 0.08 | 0.01 | 1 | faible | historique des matchs européens et internationaux |
| `data/historique_europe/coupes/2000-01.json` | 0.08 | 0.01 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-07-31.json` | 0.02 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-11-27.json` | 0.02 | 0.00 | 1 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-12-04.json` | 0.02 | 0.00 | 1 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/coupes/2007-08.json` | 0.07 | 0.00 | 1 | faible | historique des matchs européens et internationaux |
| `data/historique_europe/coupes/2005-06.json` | 0.07 | 0.00 | 1 | faible | historique des matchs européens et internationaux |
| `data/historique_europe/coupes/2004-05.json` | 0.07 | 0.00 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-09-08.json` | 0.02 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-10-20.json` | 0.02 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-10-12.json` | 0.02 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-11-03.json` | 0.02 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-09-02.json` | 0.02 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-08-26.json` | 0.02 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-10-02.json` | 0.02 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-12-11.json` | 0.02 | 0.00 | 1 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-11-02.json` | 0.02 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-09-29.json` | 0.02 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-08-18.json` | 0.02 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-12-02.json` | 0.02 | 0.00 | 1 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-12-01.json` | 0.02 | 0.00 | 1 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-09-09.json` | 0.02 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-11-24.json` | 0.02 | 0.00 | 1 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-09-25.json` | 0.02 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-10-29.json` | 0.02 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-10-19.json` | 0.02 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-10-21.json` | 0.02 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-09-14.json` | 0.02 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/coupes/2014-15.json` | 0.04 | 0.00 | 1 | faible | historique des matchs européens et internationaux |
| `data/historique_europe/coupes/2013-14.json` | 0.04 | 0.00 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-09-07.json` | 0.02 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-10-14.json` | 0.02 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-08-25.json` | 0.02 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-09-10.json` | 0.02 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/coupes/2012-13.json` | 0.04 | 0.00 | 1 | faible | historique des matchs européens et internationaux |
| `data/historique_europe/coupes/2011-12.json` | 0.04 | 0.00 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-10-26.json` | 0.02 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-08-19.json` | 0.02 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/coupes/2018-19.json` | 0.04 | 0.00 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-09-17.json` | 0.01 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-09-01.json` | 0.02 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/coupes/2016-17.json` | 0.04 | 0.00 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-08-11.json` | 0.02 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-10-06.json` | 0.02 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-11-25.json` | 0.02 | 0.00 | 1 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-12-03.json` | 0.02 | 0.00 | 1 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/coupes/2015-16.json` | 0.04 | 0.00 | 1 | faible | historique des matchs européens et internationaux |
| `data/historique_europe/coupes/2017-18.json` | 0.04 | 0.00 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-08-20.json` | 0.02 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-08-17.json` | 0.01 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-11-13.json` | 0.02 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-12-08.json` | 0.02 | 0.00 | 1 | moyen | historique des matchs européens et internationaux |
| `data/historique_europe/coupes/2019-20.json` | 0.04 | 0.00 | 1 | faible | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-08-24.json` | 0.01 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-11-17.json` | 0.02 | 0.00 | 1 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-09-22.json` | 0.02 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-12-09.json` | 0.01 | 0.00 | 1 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-11-30.json` | 0.01 | 0.00 | 1 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-12-07.json` | 0.01 | 0.00 | 1 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-10-15.json` | 0.01 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-09-21.json` | 0.01 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-11-23.json` | 0.01 | 0.00 | 1 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-11-04.json` | 0.01 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-08-03.json` | 0.01 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-08-04.json` | 0.01 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-08-05.json` | 0.01 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-08-06.json` | 0.01 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-07-30.json` | 0.01 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-08-27.json` | 0.01 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-08-12.json` | 0.01 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-11-26.json` | 0.01 | 0.00 | 1 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-11-05.json` | 0.01 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-09-30.json` | 0.01 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-09-03.json` | 0.01 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-08-10.json` | 0.01 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-09-28.json` | 0.01 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-10-22.json` | 0.01 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-08-13.json` | 0.01 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-11-11.json` | 0.01 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-11-10.json` | 0.01 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-11-18.json` | 0.01 | 0.00 | 1 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-10-07.json` | 0.01 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-12-10.json` | 0.01 | 0.00 | 1 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-10-05.json` | 0.01 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-10-01.json` | 0.01 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-11-09.json` | 0.01 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-11-16.json` | 0.01 | 0.00 | 1 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-09-23.json` | 0.01 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-09-24.json` | 0.01 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-10-08.json` | 0.01 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-11-12.json` | 0.01 | 0.00 | 0 | moyen | historique des matchs européens et internationaux |
| `data/europe/livescore/2026-11-19.json` | 0.01 | 0.00 | 1 | moyen | historique des matchs européens et internationaux |

## Externaliser — lot 3 : Snapshots bruts et inventaire Football-Data

228 fichiers, 29.05 Mio dans l'arbre, 5.88 Mio dans l'historique (toutes versions).

| Fichier | Arbre (Mio) | Historique compressé (Mio) | Commits 30 j | Risque | Raison |
|---|---:|---:|---:|---|---|
| `data/inventaire/manifest_global.json` | 4.86 | 0.25 | 0 | faible | famille football-data/inventaire |
| `data/football_data/snapshots/2425/raw/E2.csv` | 0.27 | 0.08 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/raw/E1.csv` | 0.27 | 0.08 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/raw/E3.csv` | 0.27 | 0.08 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/raw/E1.csv` | 0.28 | 0.07 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/raw/EC.csv` | 0.26 | 0.07 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/raw/E2.csv` | 0.28 | 0.07 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/raw/E3.csv` | 0.28 | 0.07 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/raw/E2.csv` | 0.24 | 0.07 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/raw/EC.csv` | 0.26 | 0.07 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/raw/E2.csv` | 0.24 | 0.07 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/raw/E1.csv` | 0.24 | 0.07 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/raw/E3.csv` | 0.24 | 0.07 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/raw/E1.csv` | 0.24 | 0.07 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/raw/E1.csv` | 0.24 | 0.06 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/raw/E3.csv` | 0.24 | 0.06 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/raw/E2.csv` | 0.24 | 0.06 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/raw/E3.csv` | 0.24 | 0.06 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/raw/SP2.csv` | 0.22 | 0.06 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/raw/EC.csv` | 0.23 | 0.06 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/raw/SP2.csv` | 0.23 | 0.06 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/raw/EC.csv` | 0.23 | 0.06 | 0 | élevé | famille football-data/snapshots |
| `data/inventaire/recomptage_independant.json` | 2.39 | 0.06 | 0 | faible | famille football-data/inventaire |
| `data/football_data/snapshots/2122/raw/EC.csv` | 0.21 | 0.06 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/raw/SP2.csv` | 0.20 | 0.05 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/raw/E0.csv` | 0.19 | 0.05 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/raw/SP1.csv` | 0.18 | 0.05 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/raw/SP2.csv` | 0.19 | 0.05 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/raw/I1.csv` | 0.18 | 0.05 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/raw/SP2.csv` | 0.19 | 0.05 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/raw/E0.csv` | 0.19 | 0.05 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/raw/I2.csv` | 0.18 | 0.05 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/raw/SP1.csv` | 0.19 | 0.05 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/raw/I1.csv` | 0.19 | 0.05 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/raw/T1.csv` | 0.17 | 0.05 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/raw/E0.csv` | 0.17 | 0.05 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/raw/I2.csv` | 0.18 | 0.05 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/raw/E0.csv` | 0.16 | 0.05 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/raw/E0.csv` | 0.17 | 0.05 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/raw/SP1.csv` | 0.16 | 0.05 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/raw/I1.csv` | 0.16 | 0.05 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/raw/SP1.csv` | 0.16 | 0.05 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/raw/F1.csv` | 0.16 | 0.05 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/raw/F1.csv` | 0.16 | 0.05 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/raw/I1.csv` | 0.16 | 0.05 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/raw/SP1.csv` | 0.16 | 0.05 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/raw/I1.csv` | 0.16 | 0.05 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/raw/F2.csv` | 0.16 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/raw/T1.csv` | 0.17 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/raw/T1.csv` | 0.16 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/raw/I2.csv` | 0.16 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/raw/F2.csv` | 0.16 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/raw/N1.csv` | 0.15 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/raw/P1.csv` | 0.15 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/raw/F2.csv` | 0.16 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/raw/B1.csv` | 0.15 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/raw/D1.csv` | 0.15 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/raw/I2.csv` | 0.16 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/raw/I2.csv` | 0.16 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/raw/F1.csv` | 0.15 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/raw/P1.csv` | 0.15 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/raw/D2.csv` | 0.15 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/raw/F2.csv` | 0.15 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/raw/T1.csv` | 0.15 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/raw/N1.csv` | 0.15 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/raw/F1.csv` | 0.15 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/raw/D1.csv` | 0.15 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/raw/B1.csv` | 0.15 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/raw/F2.csv` | 0.15 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/raw/D2.csv` | 0.15 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/raw/N1.csv` | 0.13 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/raw/T1.csv` | 0.14 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/raw/P1.csv` | 0.13 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/raw/N1.csv` | 0.13 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/raw/D1.csv` | 0.13 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/raw/N1.csv` | 0.13 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/raw/P1.csv` | 0.13 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/raw/B1.csv` | 0.13 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/raw/D1.csv` | 0.13 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/raw/P1.csv` | 0.13 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/raw/D1.csv` | 0.13 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/raw/F1.csv` | 0.13 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/raw/B1.csv` | 0.13 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/raw/B1.csv` | 0.13 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/raw/D2.csv` | 0.13 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/raw/D2.csv` | 0.13 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/raw/D2.csv` | 0.13 | 0.04 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/raw/G1.csv` | 0.11 | 0.03 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/raw/SC0.csv` | 0.11 | 0.03 | 0 | élevé | famille football-data/snapshots |
| `data/inventaire/verifications_completude.json` | 0.00 | 0.03 | 0 | faible | famille football-data/inventaire |
| `data/football_data/snapshots/2526/raw/G1.csv` | 0.11 | 0.03 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/raw/SC0.csv` | 0.11 | 0.03 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/raw/G1.csv` | 0.10 | 0.03 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/raw/G1.csv` | 0.10 | 0.03 | 0 | élevé | famille football-data/snapshots |
| `data/inventaire/profils_capacite.json` | 0.67 | 0.03 | 0 | faible | famille football-data/inventaire |
| `data/football_data/snapshots/2324/raw/G1.csv` | 0.10 | 0.03 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/raw/SC0.csv` | 0.10 | 0.03 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/raw/SC0.csv` | 0.10 | 0.03 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/raw/SC0.csv` | 0.10 | 0.03 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/raw/SC1.csv` | 0.09 | 0.03 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/raw/SC3.csv` | 0.09 | 0.03 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/raw/SC2.csv` | 0.09 | 0.02 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/raw/SC1.csv` | 0.09 | 0.02 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/raw/SC3.csv` | 0.09 | 0.02 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/raw/SC2.csv` | 0.09 | 0.02 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/raw/SC2.csv` | 0.08 | 0.02 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/raw/SC2.csv` | 0.08 | 0.02 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/raw/SC1.csv` | 0.08 | 0.02 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/raw/SC2.csv` | 0.08 | 0.02 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/raw/SC3.csv` | 0.08 | 0.02 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/raw/SC1.csv` | 0.08 | 0.02 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/raw/SC3.csv` | 0.08 | 0.02 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/raw/SC1.csv` | 0.08 | 0.02 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/raw/SC3.csv` | 0.08 | 0.02 | 0 | élevé | famille football-data/snapshots |
| `data/inventaire/anomalies.json` | 0.36 | 0.02 | 0 | faible | famille football-data/inventaire |
| `data/inventaire/classement_descriptif.json` | 0.10 | 0.02 | 0 | élevé | famille football-data/inventaire |
| `data/football_data/snapshots/2425/nouvelles_ligues/raw/ARG.csv` | 0.08 | 0.02 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/nouvelles_ligues/raw/USA.csv` | 0.07 | 0.02 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/nouvelles_ligues/raw/ARG.csv` | 0.08 | 0.02 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/nouvelles_ligues/raw/ARG.csv` | 0.08 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/nouvelles_ligues/raw/USA.csv` | 0.06 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/nouvelles_ligues/raw/ARG.csv` | 0.07 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/nouvelles_ligues/raw/USA.csv` | 0.06 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/nouvelles_ligues/raw/USA.csv` | 0.06 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/nouvelles_ligues/raw/USA.csv` | 0.06 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/nouvelles_ligues/raw/BRA.csv` | 0.05 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/nouvelles_ligues/raw/BRA.csv` | 0.05 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/nouvelles_ligues/raw/JPN.csv` | 0.05 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/nouvelles_ligues/raw/MEX.csv` | 0.04 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/nouvelles_ligues/raw/JPN.csv` | 0.05 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/nouvelles_ligues/raw/MEX.csv` | 0.04 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/nouvelles_ligues/raw/BRA.csv` | 0.04 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/nouvelles_ligues/raw/BRA.csv` | 0.04 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/nouvelles_ligues/raw/ROU.csv` | 0.04 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/nouvelles_ligues/raw/BRA.csv` | 0.04 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/nouvelles_ligues/raw/ROU.csv` | 0.04 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/nouvelles_ligues/raw/POL.csv` | 0.04 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/nouvelles_ligues/raw/POL.csv` | 0.04 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/nouvelles_ligues/raw/MEX.csv` | 0.04 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/nouvelles_ligues/raw/MEX.csv` | 0.04 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/nouvelles_ligues/raw/MEX.csv` | 0.04 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/nouvelles_ligues/raw/ROU.csv` | 0.04 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/nouvelles_ligues/raw/ROU.csv` | 0.04 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/nouvelles_ligues/raw/ROU.csv` | 0.04 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/nouvelles_ligues/raw/CHN.csv` | 0.04 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/nouvelles_ligues/raw/POL.csv` | 0.04 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/nouvelles_ligues/raw/POL.csv` | 0.04 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/nouvelles_ligues/raw/POL.csv` | 0.04 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/nouvelles_ligues/raw/JPN.csv` | 0.04 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/nouvelles_ligues/raw/JPN.csv` | 0.04 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/nouvelles_ligues/raw/CHN.csv` | 0.03 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/nouvelles_ligues/raw/NOR.csv` | 0.03 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/nouvelles_ligues/raw/SWE.csv` | 0.03 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/nouvelles_ligues/raw/CHN.csv` | 0.03 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/nouvelles_ligues/raw/NOR.csv` | 0.03 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/nouvelles_ligues/raw/SWE.csv` | 0.03 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/nouvelles_ligues/raw/SWZ.csv` | 0.03 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/nouvelles_ligues/raw/CHN.csv` | 0.03 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/nouvelles_ligues/raw/RUS.csv` | 0.03 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/nouvelles_ligues/raw/RUS.csv` | 0.03 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/nouvelles_ligues/raw/RUS.csv` | 0.03 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/nouvelles_ligues/raw/RUS.csv` | 0.03 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/nouvelles_ligues/raw/SWZ.csv` | 0.03 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/nouvelles_ligues/raw/NOR.csv` | 0.03 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/nouvelles_ligues/raw/SWE.csv` | 0.03 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/nouvelles_ligues/raw/SWE.csv` | 0.03 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/nouvelles_ligues/raw/NOR.csv` | 0.03 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/nouvelles_ligues/raw/SWE.csv` | 0.03 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/nouvelles_ligues/raw/NOR.csv` | 0.03 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/nouvelles_ligues/raw/SWZ.csv` | 0.03 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/nouvelles_ligues/raw/DNK.csv` | 0.03 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/nouvelles_ligues/raw/AUT.csv` | 0.03 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/nouvelles_ligues/raw/DNK.csv` | 0.02 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/nouvelles_ligues/raw/AUT.csv` | 0.02 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/nouvelles_ligues/raw/FIN.csv` | 0.02 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/nouvelles_ligues/raw/CHN.csv` | 0.02 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/nouvelles_ligues/raw/AUT.csv` | 0.02 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/nouvelles_ligues/raw/AUT.csv` | 0.02 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/nouvelles_ligues/raw/AUT.csv` | 0.02 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/nouvelles_ligues/raw/DNK.csv` | 0.02 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/nouvelles_ligues/raw/DNK.csv` | 0.02 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/nouvelles_ligues/raw/DNK.csv` | 0.02 | 0.01 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/nouvelles_ligues/raw/IRL.csv` | 0.02 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/nouvelles_ligues/raw/IRL.csv` | 0.02 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/nouvelles_ligues/raw/IRL.csv` | 0.02 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/nouvelles_ligues/raw/SWZ.csv` | 0.02 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/nouvelles_ligues/raw/FIN.csv` | 0.02 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/nouvelles_ligues/raw/SWZ.csv` | 0.02 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/nouvelles_ligues/raw/IRL.csv` | 0.02 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/nouvelles_ligues/raw/FIN.csv` | 0.02 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/nouvelles_ligues/raw/FIN.csv` | 0.02 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/nouvelles_ligues/raw/RUS.csv` | 0.02 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/nouvelles_ligues/raw/FIN.csv` | 0.02 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/nouvelles_ligues/raw/ARG.csv` | 0.07 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/nouvelles_ligues/raw/JPN.csv` | 0.05 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/nouvelles_ligues/manifest.json` | 0.01 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/inventaire/dernier_run.json` | 0.00 | 0.00 | 0 | faible | famille football-data/inventaire |
| `data/football_data/snapshots/2122/nouvelles_ligues/manifest.json` | 0.01 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/manifest.json` | 0.01 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/manifest.json` | 0.01 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/manifest.json` | 0.01 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/manifest.json` | 0.01 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/manifest.json` | 0.01 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/nouvelles_ligues/raw/IRL.csv` | 0.02 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/nouvelles_ligues/manifest.json` | 0.01 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/nouvelles_ligues/manifest.json` | 0.01 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/nouvelles_ligues/manifest.json` | 0.01 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/nouvelles_ligues/catalogue.json` | 0.00 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/nouvelles_ligues/_SNAPSHOT_COMPLETE.json` | 0.00 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/catalogue.json` | 0.01 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/catalogue.json` | 0.01 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/catalogue.json` | 0.01 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/catalogue.json` | 0.01 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/catalogue.json` | 0.01 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/nouvelles_ligues/catalogue.json` | 0.00 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/nouvelles_ligues/catalogue.json` | 0.00 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/nouvelles_ligues/catalogue.json` | 0.00 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/nouvelles_ligues/catalogue.json` | 0.00 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/nouvelles_ligues/_SNAPSHOT_COMPLETE.json` | 0.00 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/_SNAPSHOT_COMPLETE.json` | 0.00 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/_SNAPSHOT_COMPLETE.json` | 0.00 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2425/_SNAPSHOT_COMPLETE.json` | 0.00 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2122/_SNAPSHOT_COMPLETE.json` | 0.00 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2526/_SNAPSHOT_COMPLETE.json` | 0.00 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/inventaire/complements_manuels.json` | 0.00 | 0.00 | 0 | faible | famille football-data/inventaire |
| `data/football_data/snapshots/2425/nouvelles_ligues/_SNAPSHOT_COMPLETE.json` | 0.00 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2324/nouvelles_ligues/_SNAPSHOT_COMPLETE.json` | 0.00 | 0.00 | 0 | élevé | famille football-data/snapshots |
| `data/football_data/snapshots/2223/nouvelles_ligues/_SNAPSHOT_COMPLETE.json` | 0.00 | 0.00 | 0 | élevé | famille football-data/snapshots |

## Externaliser — lot 4 : Blocs de saisons, bases historiques et calibrations

22 fichiers, 22.96 Mio dans l'arbre, 19.19 Mio dans l'historique (toutes versions).

| Fichier | Arbre (Mio) | Historique compressé (Mio) | Commits 30 j | Risque | Raison |
|---|---:|---:|---:|---|---|
| `data/calibration_p1/page_p1.json` | 13.52 | 8.65 | 54 | faible | lu par des tests : à adapter avant tout déplacement |
| `data/calibration_p1/parallele/journal.jsonl` | 4.69 | 5.08 | 45 | élevé | famille modeles/calibrations |
| `data/pat_selection/base_historique.csv.gz` | 2.06 | 3.84 | 2 | élevé | famille pat-selection/historique |
| `data/bloc_saisons/bloc_2526_2627.json.gz` | 1.42 | 1.42 | 0 | élevé | famille modeles/bloc-saisons |
| `data/calibration_p1/config_calibration.json` | 0.72 | 0.08 | 0 | élevé | famille modeles/calibrations |
| `data/calibration_p1/apprentissage/etat.json` | 0.00 | 0.02 | 45 | élevé | famille modeles/calibrations |
| `data/calibration_p1/parallele/dernier_rapport.json` | 0.00 | 0.02 | 54 | élevé | famille modeles/calibrations |
| `data/historique_med/DE3.json` | 0.07 | 0.01 | 0 | élevé | famille modeles/calibrations |
| `data/historique_med/PT2.json` | 0.05 | 0.01 | 0 | élevé | famille modeles/calibrations |
| `data/historique_med/RS1.json` | 0.06 | 0.01 | 0 | élevé | famille modeles/calibrations |
| `data/historique_med/KE1.json` | 0.06 | 0.01 | 0 | élevé | famille modeles/calibrations |
| `data/historique_med/CZ1.json` | 0.05 | 0.01 | 0 | élevé | famille modeles/calibrations |
| `data/historique_med/BG1.json` | 0.04 | 0.01 | 0 | élevé | famille modeles/calibrations |
| `data/historique_med/HU1.json` | 0.04 | 0.01 | 0 | élevé | famille modeles/calibrations |
| `data/historique_med/AU1.json` | 0.04 | 0.01 | 0 | élevé | famille modeles/calibrations |
| `data/calibration_p1/config_med.json` | 0.02 | 0.01 | 22 | élevé | famille modeles/calibrations |
| `data/historique_med/HR1.json` | 0.04 | 0.01 | 0 | élevé | famille modeles/calibrations |
| `data/historique_med/UA1.json` | 0.03 | 0.00 | 0 | élevé | famille modeles/calibrations |
| `data/historique_med/CH2.json` | 0.02 | 0.00 | 0 | élevé | famille modeles/calibrations |
| `data/calibration_p1/preuve_page_p1.json` | 0.00 | 0.00 | 0 | faible | famille modeles/calibrations |
| `data/calibration_p1/parallele/verification_38.json` | 0.01 | 0.00 | 0 | élevé | famille modeles/calibrations |
| `data/calibration_p1/integration.json` | 0.00 | 0.00 | 0 | élevé | famille modeles/calibrations |

## Externaliser — lot 5 : Archive de test (pré-match), indices et versions retirées

166 fichiers, 21.69 Mio dans l'arbre, 147.79 Mio dans l'historique (toutes versions).

| Fichier | Arbre (Mio) | Historique compressé (Mio) | Commits 30 j | Risque | Raison |
|---|---:|---:|---:|---|---|
| `data/archive_test/2026-10-24.json.gz` | 0.56 | 8.06 | 2 | élevé | famille archives/archive-test |
| `data/archive_test/2026-10-10.json.gz` | 0.47 | 7.28 | 1 | élevé | famille archives/archive-test |
| `data/archive_test/2026-11-28.json.gz` | 0.59 | 6.26 | 12 | élevé | famille archives/archive-test |
| `data/archive_test/2026-11-21.json.gz` | 0.57 | 6.13 | 11 | élevé | famille archives/archive-test |
| `data/archive_test/2026-11-07.json.gz` | 0.53 | 4.86 | 2 | élevé | famille archives/archive-test |
| `data/archive_test/2026-11-22.json.gz` | 0.42 | 4.85 | 12 | élevé | famille archives/archive-test |
| `data/archive_test/2026-12-05.json.gz` | 0.49 | 4.78 | 11 | élevé | famille archives/archive-test |
| `data/archive_test/2026-10-25.json.gz` | 0.44 | 4.77 | 1 | élevé | famille archives/archive-test |
| `data/archive_test/2026-12-13.json.gz` | 0.41 | 4.54 | 12 | élevé | famille archives/archive-test |
| `data/archive_test/2026-10-11.json.gz` | 0.37 | 4.48 | 1 | élevé | famille archives/archive-test |
| `data/archive_test/2026-10-31.json.gz` | 0.51 | 4.47 | 1 | élevé | famille archives/archive-test |
| `data/archive_test/2026-12-12.json.gz` | 0.51 | 4.36 | 9 | élevé | famille archives/archive-test |
| `data/archive_test/2026-10-17.json.gz` | 0.45 | 3.97 | 1 | élevé | famille archives/archive-test |
| `data/archive_test/2026-11-29.json.gz` | 0.43 | 3.82 | 10 | élevé | famille archives/archive-test |
| `data/archive_test/2026-11-08.json.gz` | 0.48 | 3.71 | 2 | élevé | famille archives/archive-test |
| `data/historique_permanent/equipes.json` | 5.23 | 3.50 | 50 | élevé | famille archives/historique-permanent |
| `data/archive_test/2026-12-06.json.gz` | 0.42 | 3.26 | 9 | élevé | famille archives/archive-test |
| `data/archive_test/2026-11-01.json.gz` | 0.46 | 3.06 | 1 | élevé | famille archives/archive-test |
| `data/archive_test/2026-10-18.json.gz` | 0.42 | 2.47 | 1 | élevé | famille archives/archive-test |
| `data/archive_test/2026-10-23.json.gz` | 0.20 | 2.37 | 1 | élevé | famille archives/archive-test |
| `data/archive_test/2026-10-09.json.gz` | 0.17 | 2.37 | 1 | élevé | famille archives/archive-test |
| `data/archive_test/2026-11-14.json.gz` | 0.21 | 2.20 | 2 | élevé | famille archives/archive-test |
| `data/archive_test/2026-12-14.json.gz` | 0.10 | 1.86 | 19 | élevé | famille archives/archive-test |
| `data/archive_test/2026-10-30.json.gz` | 0.20 | 1.82 | 1 | élevé | famille archives/archive-test |
| `data/archive_test/2026-11-06.json.gz` | 0.19 | 1.80 | 2 | élevé | famille archives/archive-test |
| `data/archive_test/2026-12-04.json.gz` | 0.18 | 1.79 | 11 | élevé | famille archives/archive-test |
| `data/archive_test/2026-11-27.json.gz` | 0.17 | 1.75 | 11 | élevé | famille archives/archive-test |
| `data/archive_test/2026-11-20.json.gz` | 0.21 | 1.70 | 8 | élevé | famille archives/archive-test |
| `data/archive_test/2026-11-02.json.gz` | 0.16 | 1.34 | 1 | élevé | famille archives/archive-test |
| `data/archive_test/2026-10-28.json.gz` | 0.12 | 1.32 | 1 | élevé | famille archives/archive-test |
| `data/archive_test/2026-10-29.json.gz` | 0.11 | 1.23 | 1 | élevé | famille archives/archive-test |
| `data/archive_test/2026-11-24.json.gz` | 0.14 | 1.22 | 10 | élevé | famille archives/archive-test |
| `data/archive_test/2026-11-23.json.gz` | 0.11 | 1.15 | 10 | élevé | famille archives/archive-test |
| `data/archive_test/2026-10-16.json.gz` | 0.16 | 1.04 | 1 | élevé | famille archives/archive-test |
| `data/controles/archive_dedoublonnage_20261204.json.gz` | 1.03 | 1.02 | 1 | faible | famille archives/archive-test-versions-retirees |
| `data/archive_test/2026-10-19.json.gz` | 0.11 | 1.02 | 1 | élevé | famille archives/archive-test |
| `data/archive_test/2026-11-15.json.gz` | 0.11 | 1.02 | 3 | élevé | famille archives/archive-test |
| `data/archive_test/2026-12-03.json.gz` | 0.11 | 0.96 | 10 | élevé | famille archives/archive-test |
| `data/archive_test/2026-10-26.json.gz` | 0.11 | 0.96 | 1 | élevé | famille archives/archive-test |
| `data/archive_test/2026-12-11.json.gz` | 0.16 | 0.95 | 7 | élevé | famille archives/archive-test |
| `data/archive_test/2026-10-12.json.gz` | 0.09 | 0.94 | 1 | élevé | famille archives/archive-test |
| `data/archive_test/2026-11-25.json.gz` | 0.09 | 0.94 | 10 | élevé | famille archives/archive-test |
| `data/archive_test/2026-10-14.json.gz` | 0.07 | 0.94 | 1 | élevé | famille archives/archive-test |
| `data/archive_test/2026-10-27.json.gz` | 0.09 | 0.92 | 1 | élevé | famille archives/archive-test |
| `data/archive_test/2026-11-05.json.gz` | 0.09 | 0.84 | 1 | élevé | famille archives/archive-test |
| `data/archive_test/2026-12-02.json.gz` | 0.09 | 0.83 | 9 | élevé | famille archives/archive-test |
| `data/archive_test/2026-12-01.json.gz` | 0.11 | 0.83 | 9 | élevé | famille archives/archive-test |
| `data/archive_test/2026-10-20.json.gz` | 0.09 | 0.78 | 1 | élevé | famille archives/archive-test |
| `data/archive_test/2026-11-03.json.gz` | 0.09 | 0.76 | 1 | élevé | famille archives/archive-test |
| `data/archive_test/2026-10-03.json.gz` | 0.12 | 0.76 | 1 | élevé | famille archives/archive-test |
| `data/archive_test/2026-10-22.json.gz` | 0.07 | 0.73 | 1 | élevé | famille archives/archive-test |
| `data/archive_test/2026-12-07.json.gz` | 0.11 | 0.72 | 8 | élevé | famille archives/archive-test |
| `data/archive_test/2026-12-08.json.gz` | 0.12 | 0.72 | 7 | élevé | famille archives/archive-test |
| `data/archive_test/2026-12-15.json.gz` | 0.05 | 0.69 | 19 | élevé | famille archives/archive-test |
| `data/archive_test/2026-10-15.json.gz` | 0.09 | 0.63 | 2 | élevé | famille archives/archive-test |
| `data/archive_test/2026-11-26.json.gz` | 0.09 | 0.62 | 9 | élevé | famille archives/archive-test |
| `data/archive_test/2026-11-30.json.gz` | 0.09 | 0.62 | 8 | élevé | famille archives/archive-test |
| `data/archive_test/2026-11-04.json.gz` | 0.06 | 0.59 | 1 | élevé | famille archives/archive-test |
| `data/archive_test/2026-10-04.json.gz` | 0.09 | 0.57 | 1 | élevé | famille archives/archive-test |
| `data/archive_test/2026-12-09.json.gz` | 0.11 | 0.54 | 6 | élevé | famille archives/archive-test |
| `data/archive_test/2026-12-17.json.gz` | 0.05 | 0.49 | 11 | élevé | famille archives/archive-test |
| `data/archive_test/2026-12-10.json.gz` | 0.09 | 0.49 | 6 | élevé | famille archives/archive-test |
| `data/indices/2026-10-24.json.gz` | 0.05 | 0.47 | 0 | moyen | famille archives/indices |
| `data/archive_test/2026-11-19.json.gz` | 0.06 | 0.46 | 8 | élevé | famille archives/archive-test |
| `data/archive_test/2026-10-08.json.gz` | 0.05 | 0.43 | 1 | élevé | famille archives/archive-test |
| `data/archive_test/2026-10-21.json.gz` | 0.05 | 0.41 | 1 | élevé | famille archives/archive-test |
| `data/archive_test/2026-10-13.json.gz` | 0.05 | 0.41 | 1 | élevé | famille archives/archive-test |
| `data/archive_test/2026-12-16.json.gz` | 0.03 | 0.40 | 16 | élevé | famille archives/archive-test |
| `data/archive_test/2026-11-09.json.gz` | 0.05 | 0.37 | 1 | élevé | famille archives/archive-test |
| `data/archive_test/2026-12-18.json.gz` | 0.14 | 0.36 | 3 | élevé | famille archives/archive-test |
| `data/indices/2026-11-28.json.gz` | 0.05 | 0.34 | 9 | moyen | famille archives/indices |
| `data/indices/2026-10-25.json.gz` | 0.04 | 0.34 | 0 | moyen | famille archives/indices |
| `data/archive_test/2026-11-13.json.gz` | 0.04 | 0.33 | 1 | élevé | famille archives/archive-test |
| `data/indices/2026-11-21.json.gz` | 0.05 | 0.33 | 8 | moyen | famille archives/indices |
| `data/indices/2026-12-13.json.gz` | 0.04 | 0.32 | 12 | moyen | famille archives/indices |
| `data/indices/2026-12-12.json.gz` | 0.05 | 0.30 | 8 | moyen | famille archives/indices |
| `data/indices/2026-12-05.json.gz` | 0.04 | 0.30 | 10 | moyen | famille archives/indices |
| `data/archive_test/2026-10-07.json.gz` | 0.04 | 0.30 | 1 | élevé | famille archives/archive-test |
| `data/indices/2026-11-22.json.gz` | 0.04 | 0.27 | 9 | moyen | famille archives/indices |
| `data/indices/2026-10-31.json.gz` | 0.04 | 0.24 | 0 | moyen | famille archives/indices |
| `data/indices/2026-10-17.json.gz` | 0.04 | 0.24 | 0 | moyen | famille archives/indices |
| `data/indices/2026-11-29.json.gz` | 0.03 | 0.22 | 8 | moyen | famille archives/indices |
| `data/indices/2026-11-07.json.gz` | 0.04 | 0.22 | 0 | moyen | famille archives/indices |
| `data/archive_test/2026-10-05.json.gz` | 0.03 | 0.20 | 1 | élevé | famille archives/archive-test |
| `data/indices/2026-12-06.json.gz` | 0.03 | 0.20 | 8 | moyen | famille archives/indices |
| `data/indices/2026-11-01.json.gz` | 0.03 | 0.18 | 0 | moyen | famille archives/indices |
| `data/indices/2026-11-08.json.gz` | 0.03 | 0.17 | 0 | moyen | famille archives/indices |
| `data/archive_test/2026-11-18.json.gz` | 0.02 | 0.16 | 6 | élevé | famille archives/archive-test |
| `data/indices/2026-12-14.json.gz` | 0.01 | 0.16 | 19 | moyen | famille archives/indices |
| `data/indices/2026-11-14.json.gz` | 0.02 | 0.15 | 1 | moyen | famille archives/indices |
| `data/indices/2026-10-23.json.gz` | 0.02 | 0.15 | 0 | moyen | famille archives/indices |
| `data/archive_test/2026-09-29.json.gz` | 0.02 | 0.14 | 1 | élevé | famille archives/archive-test |
| `data/indices/2026-10-18.json.gz` | 0.03 | 0.14 | 0 | moyen | famille archives/indices |
| `data/indices/2026-12-04.json.gz` | 0.02 | 0.13 | 10 | moyen | famille archives/indices |
| `data/indices/2026-11-27.json.gz` | 0.02 | 0.13 | 9 | moyen | famille archives/indices |
| `data/indices/2026-11-20.json.gz` | 0.02 | 0.12 | 7 | moyen | famille archives/indices |
| `data/archive_test/2026-11-16.json.gz` | 0.01 | 0.11 | 4 | élevé | famille archives/archive-test |
| `data/indices/2026-11-06.json.gz` | 0.02 | 0.11 | 0 | moyen | famille archives/indices |
| `data/indices/2026-10-30.json.gz` | 0.02 | 0.11 | 0 | moyen | famille archives/indices |
| `data/archive_test/2026-11-12.json.gz` | 0.01 | 0.11 | 2 | élevé | famille archives/archive-test |
| `data/archive_test/2026-09-28.json.gz` | 0.02 | 0.10 | 1 | élevé | famille archives/archive-test |
| `data/indices/2026-10-28.json.gz` | 0.01 | 0.09 | 0 | moyen | famille archives/indices |
| `data/indices/2026-11-02.json.gz` | 0.02 | 0.09 | 0 | moyen | famille archives/indices |
| `data/indices/2026-11-24.json.gz` | 0.01 | 0.09 | 9 | moyen | famille archives/indices |
| `data/indices/2026-10-11.json.gz` | 0.02 | 0.09 | 0 | moyen | famille archives/indices |
| `data/archive_test/2026-10-06.json.gz` | 0.01 | 0.08 | 1 | élevé | famille archives/archive-test |
| `data/indices/2026-11-23.json.gz` | 0.01 | 0.08 | 9 | moyen | famille archives/indices |
| `data/archive_test/2026-09-30.json.gz` | 0.02 | 0.08 | 0 | élevé | famille archives/archive-test |
| `data/indices/2026-12-11.json.gz` | 0.02 | 0.08 | 7 | moyen | famille archives/indices |
| `data/indices/2026-10-19.json.gz` | 0.01 | 0.08 | 0 | moyen | famille archives/indices |
| `data/indices/2026-10-29.json.gz` | 0.01 | 0.07 | 0 | moyen | famille archives/indices |
| `data/indices/2026-10-16.json.gz` | 0.01 | 0.07 | 0 | moyen | famille archives/indices |
| `data/archive_test/2026-11-10.json.gz` | 0.01 | 0.07 | 1 | élevé | famille archives/archive-test |
| `data/indices/2026-12-03.json.gz` | 0.01 | 0.07 | 9 | moyen | famille archives/indices |
| `data/indices/2026-10-27.json.gz` | 0.01 | 0.07 | 0 | moyen | famille archives/indices |
| `data/indices/2026-12-02.json.gz` | 0.01 | 0.07 | 8 | moyen | famille archives/indices |
| `data/indices/2026-11-15.json.gz` | 0.01 | 0.07 | 1 | moyen | famille archives/indices |
| `data/indices/2026-10-26.json.gz` | 0.01 | 0.06 | 0 | moyen | famille archives/indices |
| `data/indices/2026-10-14.json.gz` | 0.01 | 0.06 | 0 | moyen | famille archives/indices |
| `data/indices/2026-10-20.json.gz` | 0.01 | 0.06 | 0 | moyen | famille archives/indices |
| `data/indices/2026-12-15.json.gz` | 0.01 | 0.06 | 19 | moyen | famille archives/indices |
| `data/indices/2026-10-10.json.gz` | 0.03 | 0.06 | 0 | moyen | famille archives/indices |
| `data/indices/2026-11-25.json.gz` | 0.01 | 0.06 | 8 | moyen | famille archives/indices |
| `data/indices/2026-12-01.json.gz` | 0.01 | 0.05 | 8 | moyen | famille archives/indices |
| `data/indices/2026-11-03.json.gz` | 0.01 | 0.05 | 0 | moyen | famille archives/indices |
| `data/indices/2026-12-08.json.gz` | 0.01 | 0.05 | 7 | moyen | famille archives/indices |
| `data/archive_test/2026-10-02.json.gz` | 0.02 | 0.05 | 0 | élevé | famille archives/archive-test |
| `data/indices/2026-11-05.json.gz` | 0.01 | 0.05 | 0 | moyen | famille archives/indices |
| `data/indices/2026-10-22.json.gz` | 0.01 | 0.05 | 0 | moyen | famille archives/indices |
| `data/indices/2026-11-04.json.gz` | 0.01 | 0.04 | 0 | moyen | famille archives/indices |
| `data/indices/2026-12-10.json.gz` | 0.01 | 0.04 | 6 | moyen | famille archives/indices |
| `data/archive_test/2026-10-01.json.gz` | 0.01 | 0.04 | 0 | élevé | famille archives/archive-test |
| `data/indices/2026-12-07.json.gz` | 0.01 | 0.04 | 6 | moyen | famille archives/indices |
| `data/indices/2026-12-09.json.gz` | 0.01 | 0.04 | 6 | moyen | famille archives/indices |
| `data/archive_test/2026-11-11.json.gz` | 0.00 | 0.04 | 1 | élevé | famille archives/archive-test |
| `data/indices/2026-10-15.json.gz` | 0.01 | 0.04 | 1 | moyen | famille archives/indices |
| `data/indices/2026-12-16.json.gz` | 0.00 | 0.04 | 16 | moyen | famille archives/indices |
| `data/indices/2026-11-26.json.gz` | 0.01 | 0.04 | 8 | moyen | famille archives/indices |
| `data/indices/2026-11-13.json.gz` | 0.01 | 0.04 | 0 | moyen | famille archives/indices |
| `data/indices/2026-12-17.json.gz` | 0.00 | 0.04 | 11 | moyen | famille archives/indices |
| `data/indices/2026-11-19.json.gz` | 0.01 | 0.03 | 7 | moyen | famille archives/indices |
| `data/indices/2026-10-13.json.gz` | 0.01 | 0.03 | 0 | moyen | famille archives/indices |
| `data/indices/2026-11-30.json.gz` | 0.01 | 0.03 | 7 | moyen | famille archives/indices |
| `data/indices/2026-10-21.json.gz` | 0.00 | 0.03 | 0 | moyen | famille archives/indices |
| `data/indices/2026-11-09.json.gz` | 0.01 | 0.03 | 0 | moyen | famille archives/indices |
| `data/archive_test/2026-11-17.json.gz` | 0.01 | 0.03 | 4 | élevé | famille archives/archive-test |
| `data/indices/2026-10-12.json.gz` | 0.01 | 0.03 | 0 | moyen | famille archives/indices |
| `data/indices/2026-12-18.json.gz` | 0.01 | 0.03 | 3 | moyen | famille archives/indices |
| `data/indices/2026-10-09.json.gz` | 0.01 | 0.02 | 0 | moyen | famille archives/indices |
| `data/indices/2026-11-18.json.gz` | 0.00 | 0.02 | 5 | moyen | famille archives/indices |
| `data/indices/2026-10-03.json.gz` | 0.01 | 0.01 | 0 | moyen | famille archives/indices |
| `data/indices/2026-11-12.json.gz` | 0.00 | 0.01 | 0 | moyen | famille archives/indices |
| `data/indices/2026-11-10.json.gz` | 0.00 | 0.01 | 0 | moyen | famille archives/indices |
| `data/indices/2026-11-16.json.gz` | 0.00 | 0.01 | 2 | moyen | famille archives/indices |
| `data/indices/2026-11-11.json.gz` | 0.00 | 0.01 | 0 | moyen | famille archives/indices |
| `data/indices/2026-10-04.json.gz` | 0.00 | 0.00 | 0 | moyen | famille archives/indices |
| `data/indices/2026-10-08.json.gz` | 0.00 | 0.00 | 0 | moyen | famille archives/indices |
| `data/indices/2026-09-29.json.gz` | 0.00 | 0.00 | 0 | moyen | famille archives/indices |
| `data/indices/2026-11-17.json.gz` | 0.00 | 0.00 | 2 | moyen | famille archives/indices |
| `data/indices/2026-10-07.json.gz` | 0.00 | 0.00 | 0 | moyen | famille archives/indices |
| `data/indices/2026-10-05.json.gz` | 0.00 | 0.00 | 0 | moyen | famille archives/indices |
| `data/indices/2026-09-30.json.gz` | 0.00 | 0.00 | 0 | moyen | famille archives/indices |
| `data/indices/2026-10-02.json.gz` | 0.00 | 0.00 | 0 | moyen | famille archives/indices |
| `data/indices/2026-09-28.json.gz` | 0.00 | 0.00 | 0 | moyen | famille archives/indices |
| `data/indices/2026-10-06.json.gz` | 0.00 | 0.00 | 0 | moyen | famille archives/indices |
| `data/indices/2026-10-01.json.gz` | 0.00 | 0.00 | 0 | moyen | famille archives/indices |

## Externaliser — lot 6 : Journaux gelés, historiques de pronostics et sorties des moteurs

181 fichiers, 472.09 Mio dans l'arbre, 280.91 Mio dans l'historique (toutes versions).

| Fichier | Arbre (Mio) | Historique compressé (Mio) | Commits 30 j | Risque | Raison |
|---|---:|---:|---:|---|---|
| `data/gamma/journal.jsonl.gz` | 20.38 | 39.74 | 19 | élevé | moteur retiré du site le 07/12/2026 (Gamma / Omega V3 / mixte) : données gelées conservées comme historique |
| `data/gamma/pronostics.json` | 15.44 | 23.39 | 34 | élevé | moteur retiré du site le 07/12/2026 (Gamma / Omega V3 / mixte) : données gelées conservées comme historique |
| `data/omega/journal.jsonl` | 20.74 | 21.08 | 34 | élevé | moteur retiré du site le 07/12/2026 (Omega) : données gelées conservées comme historique |
| `data/selection_intelligence.json` | 1.21 | 20.21 | 143 | moyen | réécrit 143 fois en 30 jours : chaque version s'ajoute à l'historique Git |
| `data/europe_gamma/journal.jsonl` | 17.74 | 11.11 | 31 | élevé | famille journaux/moteurs |
| `data/alpha_serie/pronostics.json` | 2.66 | 10.87 | 34 | élevé | moteur retiré du site le 07/12/2026 (alpha) : données gelées conservées comme historique |
| `data/megapower/journal_v2.jsonl` | 5.92 | 7.51 | 36 | élevé | moteur retiré du site le 07/12/2026 (Megapower) : données gelées conservées comme historique |
| `archive/2026-10.json` | 21.96 | 6.73 | 0 | élevé | famille archives/archetype-model |
| `data/journal_memoire.json` | 20.80 | 6.68 | 84 | faible | réécrit 84 fois en 30 jours : chaque version s'ajoute à l'historique Git |
| `archive/2026-11.json` | 20.57 | 6.64 | 31 | élevé | famille archives/archetype-model |
| `data/v/carnet.json` | 13.73 | 6.56 | 0 | faible | moteur retiré du site le 07/12/2026 (V) : données gelées conservées comme historique |
| `data/alpha_serie/journal.jsonl` | 14.90 | 5.45 | 34 | élevé | moteur retiré du site le 07/12/2026 (alpha) : données gelées conservées comme historique |
| `data/verif_pronostics/journal.jsonl` | 3.85 | 4.42 | 48 | élevé | famille journaux/moteurs |
| `data/gamma/journal_mixte.jsonl` | 11.87 | 4.13 | 0 | élevé | moteur retiré du site le 07/12/2026 (Gamma / Omega V3 / mixte) : données gelées conservées comme historique |
| `data/v2r/pronostics_v2r.json` | 1.94 | 4.07 | 0 | faible | moteur retiré du site le 07/12/2026 (V2R) : données gelées conservées comme historique |
| `data/europe/entrees_europe.json` | 8.23 | 3.92 | 28 | élevé | réécrit 28 fois en 30 jours : chaque version s'ajoute à l'historique Git |
| `data/megapower/pronostics.json` | 1.00 | 3.79 | 40 | élevé | moteur retiré du site le 07/12/2026 (Megapower) : données gelées conservées comme historique |
| `data/omega/pronostics.json` | 1.24 | 3.65 | 34 | élevé | moteur retiré du site le 07/12/2026 (Omega) : données gelées conservées comme historique |
| `data/v2r/carnet.json` | 5.66 | 3.52 | 0 | faible | moteur retiré du site le 07/12/2026 (V2R) : données gelées conservées comme historique |
| `archive/2026-12.json` | 11.60 | 3.32 | 30 | élevé | famille archives/archetype-model |
| `data/pat_selection/points/journal.jsonl` | 4.61 | 3.28 | 13 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-10-11.json` | 3.86 | 3.26 | 0 | élevé | famille journaux/moteurs |
| `data/corners_cartons_archive.json` | 6.73 | 3.12 | 58 | élevé | réécrit 58 fois en 30 jours : chaque version s'ajoute à l'historique Git |
| `data/v3/journal/2026-10-10.json` | 5.06 | 3.00 | 0 | élevé | famille journaux/moteurs |
| `data/sigma/journal.jsonl` | 4.22 | 2.84 | 28 | élevé | famille journaux/moteurs |
| `data/dc/journal.jsonl` | 10.31 | 2.77 | 0 | élevé | moteur retiré du site le 07/12/2026 (DC) : données gelées conservées comme historique |
| `data/verif_pronostics/journal_selections.jsonl` | 3.62 | 2.60 | 51 | élevé | famille journaux/moteurs |
| `data/v/historique/versions/2026-10.jsonl` | 2.63 | 2.42 | 0 | faible | moteur retiré du site le 07/12/2026 (V) : données gelées conservées comme historique |
| `data/v3/journal/2026-10-24.json` | 5.26 | 2.11 | 0 | élevé | famille journaux/moteurs |
| `historique_pronostics/2026-12.json` | 9.22 | 1.86 | 3 | élevé | famille archives/historique-pronostics |
| `data/v/pronostics_v.json` | 0.57 | 1.85 | 0 | faible | moteur retiré du site le 07/12/2026 (V) : données gelées conservées comme historique |
| `historique_pronostics/2026-11.json` | 17.88 | 1.80 | 1 | élevé | famille archives/historique-pronostics |
| `historique_pronostics/2026-10.json` | 17.36 | 1.77 | 1 | élevé | famille archives/historique-pronostics |
| `data/v3/journal/2026-11-28.json` | 4.53 | 1.73 | 7 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-11-21.json` | 4.63 | 1.72 | 6 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-12-05.json` | 3.78 | 1.67 | 8 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-10-25.json` | 4.00 | 1.60 | 0 | élevé | famille journaux/moteurs |
| `data/v/historique/reglements/2026-10.jsonl` | 6.13 | 1.47 | 0 | faible | moteur retiré du site le 07/12/2026 (V) : données gelées conservées comme historique |
| `data/v3/journal/2026-12-12.json` | 3.53 | 1.44 | 7 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-10-31.json` | 3.75 | 1.40 | 0 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-12-13.json` | 2.90 | 1.36 | 11 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-11-22.json` | 3.36 | 1.26 | 7 | élevé | famille journaux/moteurs |
| `data/pat_selection/buts/journal.jsonl` | 5.63 | 1.26 | 13 | faible | lu par des tests : à adapter avant tout déplacement |
| `data/v3/journal/2026-10-17.json` | 4.75 | 1.24 | 0 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-11-29.json` | 3.09 | 1.24 | 6 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-11-07.json` | 4.59 | 1.17 | 0 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-11-01.json` | 4.00 | 1.15 | 0 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-12-06.json` | 3.08 | 1.12 | 7 | élevé | famille journaux/moteurs |
| `data/v2r/modere1/carnet.json` | 2.84 | 1.10 | 0 | faible | moteur retiré du site le 07/12/2026 (V2R) : données gelées conservées comme historique |
| `archive/2026-09.json` | 1.99 | 0.98 | 0 | élevé | famille archives/archetype-model |
| `data/pat_selection/robustes/journal.jsonl` | 1.50 | 0.95 | 12 | faible | famille journaux/moteurs |
| `data/v3/journal/2026-11-08.json` | 3.58 | 0.93 | 0 | élevé | famille journaux/moteurs |
| `data/europe/cache_clubs.json` | 1.69 | 0.89 | 28 | moyen | réécrit 28 fois en 30 jours : chaque version s'ajoute à l'historique Git |
| `historique_pronostics/2026-09.json` | 8.18 | 0.84 | 1 | élevé | famille archives/historique-pronostics |
| `data/v3/journal/2026-10-18.json` | 3.74 | 0.80 | 0 | élevé | famille journaux/moteurs |
| `data/dc/pronostics.json` | 0.11 | 0.79 | 0 | élevé | moteur retiré du site le 07/12/2026 (DC) : données gelées conservées comme historique |
| `data/v3/journal/2026-10-23.json` | 1.98 | 0.78 | 0 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-10-09.json` | 1.67 | 0.73 | 0 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-11-27.json` | 1.30 | 0.68 | 7 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-11-14.json` | 1.63 | 0.67 | 0 | élevé | famille journaux/moteurs |
| `data/v/historique/reglements/2026-11.jsonl` | 3.87 | 0.64 | 0 | faible | moteur retiré du site le 07/12/2026 (V) : données gelées conservées comme historique |
| `data/alpha_serie/selection_provisoire_journal.jsonl` | 3.85 | 0.63 | 34 | élevé | moteur retiré du site le 07/12/2026 (alpha) : données gelées conservées comme historique |
| `data/alpha_serie/selection_provisoire_page.json` | 0.20 | 0.60 | 34 | faible | lu par des tests : à adapter avant tout déplacement |
| `data/v3/journal/2026-12-14.json` | 0.73 | 0.59 | 18 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-10-30.json` | 1.76 | 0.57 | 0 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-12-04.json` | 1.47 | 0.55 | 8 | élevé | famille journaux/moteurs |
| `data/v2r/modere2/carnet.json` | 1.90 | 0.53 | 0 | faible | moteur retiré du site le 07/12/2026 (V2R) : données gelées conservées comme historique |
| `data/v/historique/versions/2026-11.jsonl` | 0.94 | 0.52 | 0 | faible | moteur retiré du site le 07/12/2026 (V) : données gelées conservées comme historique |
| `data/v3/journal/2026-11-20.json` | 1.74 | 0.47 | 5 | élevé | famille journaux/moteurs |
| `data/v3/historique_selection.json` | 0.72 | 0.47 | 55 | élevé | réécrit 55 fois en 30 jours : chaque version s'ajoute à l'historique Git |
| `data/v3/journal/2026-10-12.json` | 0.94 | 0.46 | 0 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-11-06.json` | 1.75 | 0.46 | 0 | élevé | famille journaux/moteurs |
| `data/verif_pronostics/categories_criteres.jsonl` | 0.95 | 0.43 | 22 | élevé | réécrit 22 fois en 30 jours : chaque version s'ajoute à l'historique Git |
| `data/v3/journal/2026-12-11.json` | 1.27 | 0.43 | 6 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-10-16.json` | 1.47 | 0.42 | 0 | élevé | famille journaux/moteurs |
| `historique_pronostics/2026-08.json` | 2.44 | 0.41 | 1 | élevé | famille archives/historique-pronostics |
| `data/pat_selection/journal.jsonl` | 4.05 | 0.40 | 4 | faible | lu par des tests : à adapter avant tout déplacement |
| `data/v3/journal/2026-10-20.json` | 0.93 | 0.38 | 0 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-10-28.json` | 0.92 | 0.38 | 0 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-11-15.json` | 0.95 | 0.36 | 0 | élevé | famille journaux/moteurs |
| `data/gamma/mixte.json` | 0.01 | 0.36 | 0 | faible | moteur retiré du site le 07/12/2026 (Gamma / Omega V3 / mixte) : données gelées conservées comme historique |
| `data/v3/journal/2026-12-08.json` | 0.90 | 0.36 | 6 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-10-22.json` | 0.81 | 0.36 | 0 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-11-05.json` | 1.02 | 0.35 | 0 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-11-02.json` | 1.18 | 0.35 | 0 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-10-27.json` | 0.82 | 0.34 | 0 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-11-24.json` | 1.05 | 0.34 | 6 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-10-19.json` | 1.05 | 0.32 | 0 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-12-01.json` | 0.80 | 0.32 | 6 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-11-23.json` | 0.81 | 0.30 | 6 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-12-10.json` | 1.11 | 0.30 | 5 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-11-26.json` | 0.96 | 0.30 | 6 | élevé | famille journaux/moteurs |
| `data/europe/signaux_europe.json` | 0.13 | 0.28 | 28 | faible | réécrit 28 fois en 30 jours : chaque version s'ajoute à l'historique Git |
| `data/v3/journal/2026-12-07.json` | 0.84 | 0.28 | 5 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-11-25.json` | 0.90 | 0.28 | 7 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-10-29.json` | 0.68 | 0.28 | 0 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-10-26.json` | 0.74 | 0.27 | 0 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-11-03.json` | 0.63 | 0.24 | 0 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-12-02.json` | 0.69 | 0.23 | 6 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-12-17.json` | 0.47 | 0.23 | 11 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-12-15.json` | 0.30 | 0.23 | 19 | élevé | famille journaux/moteurs |
| `data/elites/journal.jsonl` | 0.66 | 0.23 | 29 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-11-30.json` | 0.67 | 0.22 | 6 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-10-03.json` | 1.71 | 0.22 | 0 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-12-09.json` | 0.90 | 0.21 | 5 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-10-14.json` | 0.60 | 0.20 | 0 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-12-03.json` | 0.57 | 0.19 | 8 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-11-04.json` | 0.60 | 0.19 | 0 | élevé | famille journaux/moteurs |
| `data/journal_validation.json` | 0.59 | 0.19 | 84 | faible | réécrit 84 fois en 30 jours : chaque version s'ajoute à l'historique Git |
| `data/v3/journal/2026-10-13.json` | 0.59 | 0.18 | 0 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-10-21.json` | 0.48 | 0.18 | 0 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-10-15.json` | 0.55 | 0.16 | 0 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-10-04.json` | 1.08 | 0.14 | 0 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-12-18.json` | 0.97 | 0.14 | 3 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-11-13.json` | 0.32 | 0.14 | 0 | élevé | famille journaux/moteurs |
| `data/audit_odds_snapshots.json` | 1.14 | 0.13 | 0 | élevé | sortie de moteur ou donnée générée (donnees/production) ; 1193197 o dans l'arbre, 132904 o dans l'historique |
| `data/v3/journal/2026-12-16.json` | 0.24 | 0.12 | 16 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-11-09.json` | 0.32 | 0.11 | 0 | élevé | famille journaux/moteurs |
| `data/sigma_europe/journal.jsonl` | 0.19 | 0.10 | 9 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-11-19.json` | 0.35 | 0.09 | 5 | élevé | famille journaux/moteurs |
| `data/alpha_serie/tickets_journal.jsonl` | 0.32 | 0.09 | 22 | élevé | moteur retiré du site le 07/12/2026 (alpha) : données gelées conservées comme historique |
| `data/v3/journal/2026-10-08.json` | 0.30 | 0.09 | 0 | élevé | famille journaux/moteurs |
| `data/renseignements/fotmob/2026-12-12.jsonl` | 0.21 | 0.08 | 4 | élevé | famille journaux/renseignements |
| `data/pat_selection/points/journal_2026-12.jsonl` | 0.28 | 0.07 | 6 | faible | famille journaux/moteurs |
| `data/echantillon_betpawa_501.json` | 0.44 | 0.07 | 0 | élevé | sortie de moteur ou donnée générée (donnees/production) ; 458014 o dans l'arbre, 70764 o dans l'historique |
| `data/alpha_serie/robustesse_matchs.json.gz` | 0.03 | 0.06 | 0 | faible | moteur retiré du site le 07/12/2026 (alpha) : données gelées conservées comme historique |
| `data/alpha_serie/robustesse_table.json` | 0.59 | 0.06 | 0 | faible | moteur retiré du site le 07/12/2026 (alpha) : données gelées conservées comme historique |
| `data/verif_pronostics/ancien_journal_methode_calibree.jsonl` | 0.28 | 0.06 | 0 | faible | famille journaux/moteurs |
| `data/alpha_serie/tickets_accueil.json` | 0.01 | 0.06 | 34 | faible | moteur retiré du site le 07/12/2026 (alpha) : données gelées conservées comme historique |
| `data/pat_selection/buts/journal_2026-12.jsonl` | 0.31 | 0.06 | 6 | faible | famille journaux/moteurs |
| `data/v3/journal/2026-10-07.json` | 0.18 | 0.05 | 0 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-10-05.json` | 0.22 | 0.05 | 0 | élevé | famille journaux/moteurs |
| `data/selections/pronostics.json` | 0.85 | 0.04 | 0 | élevé | sortie de moteur ou donnée générée (donnees/production) ; 892200 o dans l'arbre, 45832 o dans l'historique |
| `data/verif_pronostics/ancien_journal_minimum_3_matchs.jsonl` | 0.23 | 0.04 | 0 | faible | famille journaux/moteurs |
| `data/v3/journal/2026-11-16.json` | 0.07 | 0.03 | 1 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-11-18.json` | 0.19 | 0.03 | 3 | élevé | famille journaux/moteurs |
| `data/alpha_serie/indice_alpha.json` | 0.01 | 0.03 | 34 | faible | moteur retiré du site le 07/12/2026 (alpha) : données gelées conservées comme historique |
| `data/megapower/modele_v2.json` | 0.00 | 0.03 | 36 | faible | moteur retiré du site le 07/12/2026 (Megapower) : données gelées conservées comme historique |
| `data/v3/journal/2026-10-06.json` | 0.06 | 0.03 | 0 | élevé | famille journaux/moteurs |
| `data/alpha_serie/validation_bandes_1x2.json` | 0.00 | 0.02 | 33 | faible | moteur retiré du site le 07/12/2026 (alpha) : données gelées conservées comme historique |
| `data/v3/journal/2026-09-29.json` | 0.25 | 0.02 | 0 | élevé | famille journaux/moteurs |
| `data/renseignements/fotmob/2026-12-13.jsonl` | 0.08 | 0.02 | 2 | élevé | famille journaux/renseignements |
| `data/v3/journal/2026-11-12.json` | 0.11 | 0.02 | 0 | élevé | famille journaux/moteurs |
| `data/dc/rapport_2026-10-30_17h.json` | 0.06 | 0.02 | 0 | faible | moteur retiré du site le 07/12/2026 (DC) : données gelées conservées comme historique |
| `data/v3/journal/2026-09-30.json` | 0.13 | 0.01 | 0 | élevé | famille journaux/moteurs |
| `data/pat_selection/robustes/journal_2026-12.jsonl` | 0.06 | 0.01 | 4 | faible | famille journaux/moteurs |
| `data/renseignements/fotmob/2026-12-14.jsonl` | 0.04 | 0.01 | 3 | élevé | famille journaux/renseignements |
| `data/filtre_championnat/journal.jsonl` | 0.06 | 0.01 | 3 | élevé | famille journaux/moteurs |
| `data/v/historique/bilans.jsonl` | 0.05 | 0.01 | 0 | faible | moteur retiré du site le 07/12/2026 (V) : données gelées conservées comme historique |
| `data/v3/journal/2026-10-02.json` | 0.12 | 0.01 | 0 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-11-10.json` | 0.06 | 0.01 | 0 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-09-28.json` | 0.09 | 0.01 | 0 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-11-11.json` | 0.02 | 0.01 | 0 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-10-01.json` | 0.04 | 0.01 | 0 | élevé | famille journaux/moteurs |
| `data/v3/journal/2026-11-17.json` | 0.03 | 0.01 | 2 | élevé | famille journaux/moteurs |
| `data/alpha_serie/campagne_regles.json` | 0.03 | 0.01 | 0 | élevé | moteur retiré du site le 07/12/2026 (alpha) : données gelées conservées comme historique |
| `data/megapower/journal.jsonl` | 0.03 | 0.01 | 3 | faible | moteur retiré du site le 07/12/2026 (Megapower) : données gelées conservées comme historique |
| `data/v2r/regles/regles_2026-11-09.json` | 0.02 | 0.00 | 0 | faible | moteur retiré du site le 07/12/2026 (V2R) : données gelées conservées comme historique |
| `data/v2r/regles/regles_2026-10-26.json` | 0.02 | 0.00 | 0 | faible | moteur retiré du site le 07/12/2026 (V2R) : données gelées conservées comme historique |
| `data/alpha_serie/robustesse_intervalles.json` | 0.00 | 0.00 | 0 | faible | moteur retiré du site le 07/12/2026 (alpha) : données gelées conservées comme historique |
| `data/v2r/regles/regles_2026-11-02.json` | 0.02 | 0.00 | 0 | faible | moteur retiré du site le 07/12/2026 (V2R) : données gelées conservées comme historique |
| `data/renseignements/fotmob/2026-12-15.jsonl` | 0.01 | 0.00 | 1 | élevé | famille journaux/renseignements |
| `data/alpha_serie/plus15_chances_max.json` | 0.00 | 0.00 | 0 | élevé | moteur retiré du site le 07/12/2026 (alpha) : données gelées conservées comme historique |
| `data/alpha_serie/indices_registre.json` | 0.00 | 0.00 | 0 | élevé | moteur retiré du site le 07/12/2026 (alpha) : données gelées conservées comme historique |
| `data/v2r/regles/regles_2026-10-14.json` | 0.01 | 0.00 | 0 | faible | moteur retiré du site le 07/12/2026 (V2R) : données gelées conservées comme historique |
| `data/accueil/historique/2026-12-14.json` | 0.00 | 0.00 | 12 | élevé | famille journaux/moteurs |
| `data/renseignements/fotmob/2026-12-16.jsonl` | 0.01 | 0.00 | 1 | élevé | famille journaux/renseignements |
| `data/accueil/historique/2026-12-13.json` | 0.00 | 0.00 | 6 | élevé | famille journaux/moteurs |
| `data/tickets_note/journal.jsonl` | 0.02 | 0.00 | 2 | élevé | famille journaux/moteurs |
| `data/alpha_serie/selection_provisoire.json` | 0.01 | 0.00 | 0 | élevé | moteur retiré du site le 07/12/2026 (alpha) : données gelées conservées comme historique |
| `data/v2r/simulation_2026-10-13.json` | 0.00 | 0.00 | 0 | faible | moteur retiré du site le 07/12/2026 (V2R) : données gelées conservées comme historique |
| `data/accueil/historique/2026-12-15.json` | 0.00 | 0.00 | 5 | élevé | famille journaux/moteurs |
| `data/accueil/historique/2026-12-10.json` | 0.00 | 0.00 | 1 | élevé | famille journaux/moteurs |
| `data/accueil/historique/2026-12-08.json` | 0.01 | 0.00 | 3 | élevé | famille journaux/moteurs |
| `data/megapower/tri_moteurs.json` | 0.00 | 0.00 | 0 | faible | moteur retiré du site le 07/12/2026 (Megapower) : données gelées conservées comme historique |
| `data/renseignements/2026-12-12.jsonl` | 0.00 | 0.00 | 2 | élevé | famille journaux/renseignements |
| `data/renseignements/quota.json` | 0.00 | 0.00 | 6 | élevé | famille journaux/renseignements |
| `data/accueil/historique/2026-12-11.json` | 0.00 | 0.00 | 3 | élevé | famille journaux/moteurs |
| `data/alpha_serie/bandes_1x2.json` | 0.00 | 0.00 | 0 | élevé | moteur retiré du site le 07/12/2026 (alpha) : données gelées conservées comme historique |
| `data/accueil/historique/2026-12-12.json` | 0.00 | 0.00 | 2 | élevé | famille journaux/moteurs |
| `data/accueil/historique/2026-12-09.json` | 0.01 | 0.00 | 1 | élevé | famille journaux/moteurs |

## Externaliser — lot 7 : Données consommées par le site et artefacts du pipeline à la racine

29 fichiers, 78.20 Mio dans l'arbre, 380.09 Mio dans l'historique (toutes versions).

| Fichier | Arbre (Mio) | Historique compressé (Mio) | Commits 30 j | Risque | Raison |
|---|---:|---:|---:|---|---|
| `precalcul.json` | 6.34 | 180.92 | 59 | élevé | artefact du pipeline à la racine (réécrit à chaque passage) |
| `precalcul_leger.json` | 1.97 | 54.34 | 59 | élevé | servi au navigateur par panier.html : l'adresse publique doit rester identique |
| `data/journal_intelligence.json` | 42.41 | 27.47 | 84 | élevé | servi au navigateur par journal.html : l'adresse publique doit rester identique |
| `cache_equipes.json` | 3.07 | 22.12 | 57 | élevé | artefact du pipeline à la racine (réécrit à chaque passage) |
| `journal.json` | 4.45 | 17.32 | 84 | élevé | servi au navigateur par journal.html : l'adresse publique doit rester identique |
| `data/v3/pronostics_v3.json` | 0.64 | 11.67 | 59 | élevé | servi au navigateur par pronostics_v3.html : l'adresse publique doit rester identique |
| `etat_systeme.json` | 1.30 | 11.59 | 143 | élevé | servi au navigateur par systeme.html : l'adresse publique doit rester identique |
| `data/verif_pronostics/page_verif.json` | 4.53 | 10.70 | 64 | élevé | servi au navigateur par pronostics_verif.html : l'adresse publique doit rester identique |
| `cache_equipes_saison.json` | 1.17 | 8.84 | 57 | élevé | artefact du pipeline à la racine (réécrit à chaque passage) |
| `cache_h2h.json` | 0.29 | 5.89 | 56 | élevé | artefact du pipeline à la racine (réécrit à chaque passage) |
| `matchs_semaine.json` | 0.14 | 4.67 | 56 | élevé | artefact du pipeline à la racine (réécrit à chaque passage) |
| `matchs_du_jour.json` | 0.05 | 3.47 | 59 | élevé | artefact du pipeline à la racine (réécrit à chaque passage) |
| `data/europe_gamma/pronostics.json` | 1.63 | 3.36 | 87 | élevé | servi au navigateur par pronostics_europe.html : l'adresse publique doit rester identique |
| `matchs_demain.json` | 0.07 | 3.32 | 53 | élevé | artefact du pipeline à la racine (réécrit à chaque passage) |
| `data/selector/journal.jsonl` | 4.57 | 2.78 | 20 | élevé | servi au navigateur par selector.html : l'adresse publique doit rester identique |
| `data/sigma/pronostics.json` | 1.09 | 2.04 | 28 | élevé | servi au navigateur par pronostics_sigma.html : l'adresse publique doit rester identique |
| `cache_classement.json` | 0.17 | 1.44 | 56 | élevé | artefact du pipeline à la racine (réécrit à chaque passage) |
| `data/corners_cartons.json` | 0.06 | 1.37 | 59 | élevé | servi au navigateur par corners_cartons.html : l'adresse publique doit rester identique |
| `diagnostic_precalcul_betpawa.txt` | 0.03 | 1.34 | 59 | faible | artefact du pipeline à la racine (réécrit à chaque passage) |
| `data/pat_selection/buts/pronostics.json` | 1.16 | 1.22 | 20 | élevé | servi au navigateur par pronostics_pat.html : l'adresse publique doit rester identique |
| `cache_betpawa.json` | 0.06 | 1.14 | 59 | élevé | artefact du pipeline à la racine (réécrit à chaque passage) |
| `data/pat_selection/points/pronostics.json` | 1.28 | 0.85 | 20 | élevé | servi au navigateur par pronostics_pat.html : l'adresse publique doit rester identique |
| `data/derniers_onglets.json` | 0.27 | 0.76 | 54 | élevé | servi au navigateur par pronostics_v3.html, selector.html : l'adresse publique doit rester identique |
| `data/pat_selection/robustes/pronostics.json` | 0.45 | 0.63 | 19 | élevé | servi au navigateur par pronostics_pat.html : l'adresse publique doit rester identique |
| `data/sigma_europe/pronostics.json` | 0.13 | 0.32 | 26 | élevé | servi au navigateur par pronostics_europe.html : l'adresse publique doit rester identique |
| `data/selector/bilan.json` | 0.28 | 0.18 | 18 | élevé | servi au navigateur par selector.html : l'adresse publique doit rester identique |
| `data/elites/pronostics.json` | 0.17 | 0.16 | 40 | élevé | servi au navigateur par pronostics_elites.html : l'adresse publique doit rester identique |
| `data/selector/classements/2026-12-13.json` | 0.26 | 0.10 | 7 | élevé | servi au navigateur par selector.html : l'adresse publique doit rester identique |
| `data/renseignements/fotmob/page.json` | 0.16 | 0.09 | 8 | élevé | servi au navigateur par pronostics_verif.html : l'adresse publique doit rester identique |
