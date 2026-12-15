# Croissance Git — fichiers régénérés, publication ciblée, verrous (mission 2)

Mesuré le 15/12/2026 sur `main` = `2df05d70`. Lecture seule sur les données : aucun fichier de données, moteur, seuil ni
calibration n'est modifié par ce dossier.

Reproduire : `python croissance_git/classer_fichiers_regeneres.py --dependances <AUDIT_DEPENDANCES_DONNEES.json> --site <rapport de publication_site>`
(le JSON complet, un enregistrement par fichier, est régénérable ; il n'est pas commité pour ne pas ajouter lui-même à la croissance).

## 1. Ce qui fait grossir le dépôt

Croissance réelle (bundles incrémentaux, mesure fiable) : **15,9 Mio par jour** depuis le 08/12 (14,7 depuis le 15/11).
Le tableau ci-dessous répartit cette croissance par fichier : « ajouté au pack » = taille compressée des nouvelles versions de
chaque fichier commitées par les robots. C'est une attribution indicative (Git garde la dernière version entière et les
anciennes en différences), juste pour comparer les fichiers entre eux.

Catégories :
- **SITE** : chargé par une page (94 fichiers publiés, voir `publication_site/`). Doit rester publié.
- **JOURNAL_GELE** : journal en ajout seul, archive de test, historique mensuel. Règle du projet : aucune ligne perdue.
- **ETAT_ENTRE_PASSAGES** : relu par le code d'un passage suivant (précalcul, caches, mémoire du journal, assemblage).
- **SANS_LECTEUR** : aucun lecteur trouvé hors de son écrivain (vérifié à la main, voir §2).

| Catégorie | Fichiers (dont encore actifs) | Commits depuis le 15/11 | Ajouté au pack depuis le 15/11 | Depuis le 08/12 (8 jours) |
|---|---|---|---|---|
| JOURNAL_GELE | 149 (95) | 1348 | 174.6 Mio (39.9 %) | 57.3 Mio (39.8 %) |
| ETAT_ENTRE_PASSAGES | 168 (106) | 3065 | 164.9 Mio (37.7 %) | 46.7 Mio (32.4 %) |
| SITE | 33 (33) | 1257 | 80.1 Mio (18.3 %) | 33.4 Mio (23.2 %) |
| SANS_LECTEUR | 6 (3) | 241 | 17.4 Mio (4.0 %) | 6.7 Mio (4.6 %) |

Les 25 fichiers qui grossissent le plus depuis le 08/12 :

| Fichier | Catégorie | Workflow(s) | Commits depuis le 08/12 | Ajouté depuis le 08/12 | Taille actuelle |
|---|---|---|---|---|---|
| `precalcul.json` | ETAT_ENTRE_PASSAGES | pipeline.yml | 25 | 17.2 Mio | 6.3 Mio |
| `data/journal_intelligence.json` | SITE | journal.yml | 30 | 9.9 Mio | 42.4 Mio |
| `data/europe_gamma/journal.jsonl` | JOURNAL_GELE | pipeline.yml, europe.yml | 12 | 7.2 Mio | 17.7 Mio |
| `data/calibration_p1/page_p1.json` | SANS_LECTEUR | calibration_parallele.yml | 20 | 6.6 Mio | 13.5 Mio |
| `precalcul_leger.json` | SITE | pipeline.yml | 25 | 5.5 Mio | 2.0 Mio |
| `data/archive_test/2026-12-13.json.gz` | JOURNAL_GELE | pipeline.yml | 12 | 4.5 Mio | 0.4 Mio |
| `data/journal_memoire.json` | ETAT_ENTRE_PASSAGES | journal.yml | 30 | 4.4 Mio | 20.8 Mio |
| `data/archive_test/2026-12-12.json.gz` | JOURNAL_GELE | pipeline.yml | 9 | 4.4 Mio | 0.5 Mio |
| `data/verif_pronostics/journal.jsonl` | JOURNAL_GELE | calibration_parallele.yml | 18 | 4.4 Mio | 3.9 Mio |
| `journal.json` | SITE | journal.yml | 30 | 4.3 Mio | 4.5 Mio |
| `data/selector/journal.jsonl` | JOURNAL_GELE | selector.yml | 17 | 3.6 Mio | 4.7 Mio |
| `data/historique_permanent/equipes.json` | ETAT_ENTRE_PASSAGES | journal.yml | 18 | 3.4 Mio | 5.2 Mio |
| `data/verif_pronostics/page_verif.json` | SITE | calibration_parallele.yml | 20 | 3.2 Mio | 4.6 Mio |
| `data/pat_selection/points/journal.jsonl` | JOURNAL_GELE | pipeline.yml | 12 | 3.1 Mio | 4.6 Mio |
| `data/calibration_p1/parallele/journal.jsonl` | JOURNAL_GELE | calibration_parallele.yml | 14 | 3.1 Mio | 4.7 Mio |
| `data/selection_intelligence.json` | ETAT_ENTRE_PASSAGES | journal.yml, pipeline.yml | 55 | 3.0 Mio | 1.2 Mio |
| `data/sigma/journal.jsonl` | JOURNAL_GELE | pipeline.yml | 25 | 2.8 Mio | 4.2 Mio |
| `cache_equipes.json` | ETAT_ENTRE_PASSAGES | pipeline.yml | 23 | 2.5 Mio | 3.1 Mio |
| `data/europe/entrees_europe.json` | ETAT_ENTRE_PASSAGES | europe.yml | 7 | 2.4 Mio | 8.2 Mio |
| `archive/2026-12.json` | JOURNAL_GELE | pipeline.yml | 14 | 2.3 Mio | 11.6 Mio |
| `data/verif_pronostics/journal_selections.jsonl` | JOURNAL_GELE | calibration_parallele.yml | 18 | 2.1 Mio | 3.6 Mio |
| `data/sigma/pronostics.json` | SITE | pipeline.yml | 25 | 2.0 Mio | 1.1 Mio |
| `data/corners_cartons_archive.json` | ETAT_ENTRE_PASSAGES | pipeline.yml | 25 | 1.9 Mio | 6.7 Mio |
| `etat_systeme.json` | SITE | journal.yml, pipeline.yml | 55 | 1.9 Mio | 1.3 Mio |
| `historique_pronostics/2026-12.json` | JOURNAL_GELE | pipeline.yml | 3 | 1.9 Mio | 9.2 Mio |

Par famille, depuis le 08/12 : `precalcul.json` 17,2 Mio ; `data/archive_test/*.json.gz` 16,1 Mio (l'archive d'un jour est
réécrite à chaque passage pendant 4 à 5 jours, contenu réellement différent à chaque fois, et un `.gz` ne se compresse pas
en différences) ; `data/journal_intelligence.json` 9,9 Mio ; journaux gelés des moteurs actifs 25 Mio environ.

Par workflow, depuis le 08/12 : pipeline 60 %, journal 18 %, calibration_parallele 14 %, europe 5 %, selector 3 %, FotMob < 1 %.

## 2. Fichiers qui peuvent cesser d'être commités

| Fichier | Dernier commit robot | Commits depuis le 08/12 | Ajouté depuis le 08/12 | Taille | Constat |
|---|---|---|---|---|---|
| `data/calibration_p1/page_p1.json` | 2026-12-15 | 20 | 6.63 Mio | 13851 Kio | page P1 retirée du site le 07/12 (docs/MENAGE_2026_12_07.md) ; p1_page_donnees.py l'ÉCRIT seulement (json.dump) ; seul lecteur : tests/test_page_p1.py::test_journal_reel_intact_et_page_coherente_avec_le_journal (lancé par calibration_parallele.yml) : à adapter avant d'arrêter le commit |
| `data/calibration_p1/captures/p1_bureau.png` | 2026-12-07 | 0 | 0.00 Mio | 470 Kio | aucun lecteur trouvé (code, pages, workflows, tests) |
| `data/calibration_p1/captures/p1_mobile.png` | 2026-12-07 | 0 | 0.00 Mio | 301 Kio | aucun lecteur trouvé (code, pages, workflows, tests) |
| `data/sources_calendrier/mesure.json` | 2026-12-15 | 25 | 0.02 Mio | 12 Kio | rapport de mesure du dernier passage, lu par un humain (docs/SOURCES_CALENDRIER.md) ; aucun code ne le relit |
| `data/megapower/modele.json` | 2026-11-19 | 0 | 0.00 Mio | 7 Kio | aucun lecteur trouvé (code, pages, workflows, tests) |
| `data/calibration_p1/parallele/dernier_rapport.json` | 2026-12-15 | 20 | 0.00 Mio | 1 Kio | rapport du dernier passage d'integration_calibration.py ; aucun code ne le relit |

Vérifications à la main (la recherche automatique par chemin se trompe dans les deux sens) :
- `data/football_data/manifest.json`, d'abord classé « sans lecteur », est **relu** par `collecte_football_data.collect`
  (chemin construit `root / "manifest.json"` : validateurs ETag et Last-Modified). Reclassé ETAT_ENTRE_PASSAGES : on le garde.
- `data/calibration_p1/page_p1.json`, d'abord classé « état », n'a **plus de lecteur** depuis le retrait de la page P1 le 07/12 :
  `p1_page_donnees.py` l'écrit seulement. Son seul lecteur est un test de cohérence
  (`tests/test_page_p1.py::test_journal_reel_intact_et_page_coherente_avec_le_journal`, lancé par `calibration_parallele.yml`).
- Les deux captures PNG et `data/megapower/modele.json` ne sont plus écrits depuis le 07/12 (et le 19/11) : ils ne grossissent plus.

**Conclusion honnête : le seul gain sans lecteur qui compte est `page_p1.json`, soit 6,6 Mio en 8 jours (environ 0,8 Mio par
jour, 5 % de la croissance).** Tout le reste (95 %) est lu par le site, par les moteurs, ou est un journal gelé. Pour le réduire, il
faudra un autre stockage avec matérialisation aux chemins actuels (préparation dans `stockage_r2/`). Supprimer des `git add`
ne le permet pas.

Arrêter `page_p1.json` (proposé, NON fait, décision de Patrick) :
1. adapter le test de cohérence (le faire porter sur une page construite dans le test, ou le passer si le fichier est absent) ;
2. retirer `data/calibration_p1/page_p1.json` de l'ajout de `calibration_parallele.yml` ;
3. `git rm --cached` + `.gitignore` (le fichier reste sur le disque du runner ; l'historique garde toutes les versions).
Retour arrière : annuler le commit.

## 3. Données des moteurs et données du site

- Fichiers lus par le site et écrits par les robots : 33 (dont `data/renseignements/fotmob/page.json`, lu par
  `archetype_verif.js` d'abord sur raw.githubusercontent.com : il doit rester dans Git, même si Netlify publie autrement).
- Fichiers internes aux moteurs (ETAT_ENTRE_PASSAGES et JOURNAL_GELE) : 317. Aucun n'est servi par Netlify une fois la publication
  limitée en place (`publication_site/`) ; ils restent dans Git tant que le stockage externe n'a pas prouvé ses lecteurs.
- Plusieurs fichiers sont les deux à la fois (`precalcul_leger.json`, `data/verif_pronostics/page_verif.json`, `etat_systeme.json`) :
  classés SITE, la contrainte la plus forte.

## 4. Remplacement progressif de `git add -A` : mode observation

- `config/publication_git.json` : pour `pipeline` et `journal`, l'ajout d'aujourd'hui (`ajout_actuel`) et la liste des chemins que ce
  workflow a réellement publiés depuis le 15/10 et qui existent encore (171 motifs couvrant 436 fichiers pour le pipeline, 12 pour le
  journal ; parties datées remplacées par `*`). Généré par `croissance_git/generer_publication_git.py`.
- `.github/scripts/ajout_cible.py` : en mode **observation** (le seul activé), il fait **exactement** l'ajout d'aujourd'hui, puis signale
  dans le résumé du run et en annotation `::warning::` chaque fichier indexé hors liste. Rien n'est retiré.
- `pipeline.yml` (2 endroits) et `journal.yml` (1 endroit) appellent le helper avec un filet :
  `python3 .github/scripts/ajout_cible.py pipeline || git add -A`. Si le helper ou ses réglages échouent, l'ajout d'origine est fait.
- Mesure du risque (rejeu) : liste construite avec les seuls commits antérieurs au 08/12, puis rejeu des vrais commits du 08/12 au
  15/12. **Journal : 30 commits, 458 fichiers, 0 hors liste. Pipeline : 25 commits, 1 734 fichiers, 246 hors liste (28 fichiers
  distincts)**, dont `data/sigma/journal.jsonl`, `data/sigma/pronostics.json`, `data/pat_selection/*/journal.jsonl` et
  `data/accueil/tickets_accueil.json`. Ce sont des moteurs créés entre le 07/12 et le 12/12. En mode ciblé, ces nouveaux journaux
  gelés n'auraient pas été publiés. En mode observation, ils l'ont été, avec un signalement.
  Conclusion : le journal peut passer en mode ciblé sans risque mesuré. Le pipeline ne le doit pas tant que chaque nouvelle
  sortie n'est pas déclarée dans `config/publication_git.json` au moment où on l'ajoute. Le signalement du mode observation sert
  justement de rappel.
- Passage en mode **ciblee** (plus tard, décision de Patrick) : seulement après plusieurs jours sans signalement. Pour le pipeline,
  il faut aussi mettre de côté les restes non indexés avant le rebase (`git stash push -u`, comme `journal.yml`).
- Le reste de la logique de publication du pipeline est inchangé : garde des 99 000 000 octets, `rebase -X theirs`, 5 essais,
  `remet_artefacts_du_run`.

## 5. Verrous de concurrence

Constat : du 15/11 au 15/12, **24 passages** du groupe `pipeline-archetype-foot` ont été annulés sans avoir démarré (13 Calibration P1,
10 Journal, 1 pipeline), sur 669 passages au total. Cause : la règle par défaut de GitHub (`queue: single`) ne garde qu'un passage
en attente par groupe. Quand Journal et Calibration P1 partent ensemble à la fin du pipeline, l'un attend, et il est remplacé si un
autre passage arrive. Ces données n'étaient alors pas mises à jour avant le passage suivant.

Changement : `queue: max` sur les 8 workflows du groupe (file FIFO, jusqu'à 100 passages en attente, aucun remplacement).
`football_data_snapshot.yml` (annuel, sans groupe jusque-là) rejoint le groupe. `cancel-in-progress` reste `false` : avec `queue: max`,
`true` serait une erreur de validation.
Sources : documentation GitHub (`data/reusables/actions/actions-group-concurrency.md` et `content/actions/reference/limits.md`
du dépôt github/docs).

Preuve sur GitHub (branche jetable `essai/queue-max`, groupe isolé `essai-queue-max`, aucun lien avec la production) : 3 poussées
en 12 secondes, une tâche de 45 s chacune. Résultat : syntaxe acceptée, les trois passages ont réussi, leurs tâches l'une après
l'autre (17:44:42 → 17:45:30, 17:45:34 → 17:46:23, 17:46:26 → 17:47:13 UTC ; passages 49606190744, 49606209865, 49606229567).
Avec l'ancienne règle, le deuxième, en attente quand le troisième est arrivé, aurait été annulé. Branche jetable à supprimer à la main (la suppression est refusée depuis la session) : elle ne fait rien, son workflow ne se lance que sur une poussée vers elle-même.

Effet attendu : les passages autrefois annulés auront lieu. Il y aura un peu plus de commits Journal et Calibration (environ
0,8 par jour en moyenne sur le dernier mois), et une attente possible derrière un pipeline de 1 à 2 h.

Groupes séparés gardés exprès, parce que ces passages sont courts et pressés (avant-match) et qu'attendre un pipeline de 1 à 2 h les rendrait inutiles :
`renseignements-fotmob`, `renseignements-gemini`, `archetype-selector`, `diagnostic-sources`. Condition vérifiée par test : aucun fichier
qu'ils publient n'est publié par le groupe commun. Seul le dossier `diagnostic/` est partagé, sans fichier commun : le pipeline n'écrit que
`betpawa_combines.json`, le diagnostic n'écrit que `resultat_sources.json` et `sources/*`.

## 6. Tests et retour arrière

`python -m pytest croissance_git` : helper dans de vrais dépôts jetables (observation = `git add -A` à l'identique, mode ciblé, ajout
limité du journal, réglages illisibles, deux publications concurrentes avec rebase), réglages, workflows, verrous.
Ces tests sont rangés hors de `tests/` pour ne pas pouvoir bloquer le pipeline de la nuit.

Retour arrière : annuler le commit. Les workflows retrouvent alors `git add -A` et `queue: single`, et aucune donnée n'est touchée.
