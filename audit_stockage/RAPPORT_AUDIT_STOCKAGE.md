# Mission 1 : audit physique du stockage et cartographie des dépendances

**Dépôt :** `Patzaza81/archetype-foot` (public) · **État audité :** `main` = `cc65bafe06052ac28badac0450df8cfca7f5907b` (15/12/2026, 16:10 UTC, « Calibration P1: journal parallèle et données de la page »)
**Branche de travail :** `audit/mission1-stockage`, créée depuis ce SHA exact · **Nature :** rapport seul, en lecture seule.

> Unités : 1 Mio = 2²⁰ octets (1 048 576). « Pack » = taille réellement occupée dans l'historique Git compressé (deltas compris).
> « Brut » = somme des tailles non compressées de toutes les versions.

---

## 0. Ce que cette mission n'a pas fait (règles respectées)

| Règle | Respect |
|---|---|
| Ne pas modifier `main` | Aucun commit ni push sur `main`. La seule branche poussée est `audit/mission1-stockage`. |
| Ne pas toucher aux moteurs et aux données | Seul ajout : le dossier `audit_stockage/` (script et livrables). Aucun autre fichier n'est modifié (vérifié par `git status`). |
| Ne rien supprimer, déplacer, compresser ni renommer | Respecté. |
| Ne pas réécrire l'historique | Respecté. `git filter-repo --analyze` a tourné sur une **copie miroir jetable**, et cette commande ne fait qu'analyser. |
| Aucun déploiement, aucune publication externe | Respecté. Rien n'a été envoyé vers R2 ni ailleurs. |
| Tests exécutés sans modifier les données | Ils ont tourné dans un *worktree* séparé. `git status` est vide après les tests (`journaux/git_status_apres_tests.txt`). |

---

## 1. Synthèse en dix constats

1. **Le dépôt pèse 988,5 Mio compressés** (pack `.git`), et le checkout de `main` 680,9 Mio (1 887 fichiers suivis). Décompressées, toutes les versions de tous les fichiers représentent **37,3 Gio**.
2. **Le poids ne vient pas d'abord des archives historiques.** Il vient des **fichiers régénérés et recommités à chaque passage**. 96 fichiers ont été modifiés au moins 20 fois en 30 jours. Ils pèsent 273 Mio dans l'arbre mais **572 Mio dans l'historique**. À lui seul, `precalcul.json` (6,3 Mio aujourd'hui, 188 versions) occupe **182,8 Mio** du pack.
3. **La croissance est forte et s'accélère :** 515 Mio ajoutés au pack en 30 jours, soit **17,2 Mio par jour**, avec 15,1 commits par jour sur `main`. Par mois : septembre 80 Mio, octobre 256, novembre 351, puis 296 Mio pour les seules deux premières semaines de décembre. À ce rythme, le pack dépasserait 5 Gio vers l'été 2027.
4. **Les fichiers `.gz` réécrits coûtent très cher :** 40,6 Mio dans l'arbre, mais **189,6 Mio dans l'historique** (4,7 fois plus). Git ne sait pas calculer de delta entre deux versions d'un fichier gzip, donc chaque réécriture ajoute le fichier entier. Exemples : `data/gamma/journal.jsonl.gz` (20,4 Mio, 19 versions, 39,7 Mio d'historique) et `data/archive_test/*.json.gz` (14,2 Mio dans l'arbre, **135,7 Mio** d'historique, car chaque jour est réécrit environ 10 à 15 fois au fil des scores).
5. **Les branches ne pèsent presque rien.** `main` seule représente 950,8 Mio des 987,6 Mio atteignables, et les 276 autres branches ajoutent 36,7 Mio. 176 d'entre elles sont entièrement fusionnées. Les supprimer ne ferait rien gagner.
6. **Les chemins déjà supprimés de l'arbre pèsent 100,9 Mio** dans l'historique (693 chemins). Les principaux : `historique_pronostics.json` (16 Mio), l'ancien `data/gamma/journal.jsonl` (12,6 Mio, avec une version de **102 412 158 octets**, voir l'erratum ci-dessous) et `experiences_megapower/sorties/*.npz` (22,7 Mio).
7. **`contrat_moteur.py` n'est pas aujourd'hui la porte d'entrée des archives.** Il ne couvre que `data/assemblage/equipes.json` et `data/correspondances/equipes.json`. Les blocs de saisons, l'archive de test, la base Pat sélection et les journaux sont lus **directement** par les moteurs (voir §5). La couche d'accès de la phase 3 doit en tenir compte (voir §8).
8. **L'hébergement principal est Netlify, pas Cloudflare.** `netlify.toml` publie `publish = "."`, c'est-à-dire **tout le dépôt, données comprises (681 Mio)**, et Netlify n'a pas d'équivalent de `.assetsignore`. Cloudflare (`wrangler.jsonc`) est le site de secours : il sert 405,5 Mio et exclut 303 fichiers (275,4 Mio).
9. **Publication concurrente sur `main` :** 12 workflows poussent sur `main`. `pipeline.yml` fait un `git add -A` de **tout le dépôt** puis `git rebase -X theirs` avec 5 tentatives. Les workflows `renseignements*` (cron toutes les heures) et `selector` utilisent d'autres groupes de concurrence que le pipeline, donc leurs pushes peuvent se croiser.
10. **Les tests existants passent :** 4 282 réussis et 2 ignorés (suite hors `donnees_du_jour`), 3 sur 3 réussis (`donnees_du_jour`).

---

## 2. État de référence (phase 0)

| Élément | Valeur |
|---|---|
| SHA `main` | `cc65bafe06052ac28badac0450df8cfca7f5907b` |
| Commits (toutes refs) / sur `main` | 3 454 / 2 659 |
| Branches distantes | 276 (plus `HEAD`), aucun tag |
| PR ouvertes | 18, dont **#235** `commercialisation/fiabilisation-2026-12`. Elle modifie `.assetsignore`, c'est-à-dire le même fichier que la phase 7. **Ne pas mélanger** (voir §9). |
| Objets Git | 35 707 (21 427 blobs, 10 800 arbres, 3 454 commits) |
| Pack local | 988,5 Mio (1 012 231 Kio). GitHub annonce 993 020 Kio pour le dépôt : c'est cohérent. |
| Plus gros blob | **102 412 158 octets** = 102,4 Mo décimaux = 97,67 Mio (`data/gamma/journal.jsonl`, blob `cbd4d278`, branche `correctif-journal-gamma-gz`). Voir l'erratum. |
| Version de Git / outils | git 2.43.0, git-sizer 1.5.0, git-filter-repo 2.47.0 (analyse seule) |

La sauvegarde complète hors du dépôt (phase 0) **n'est pas faite par cette mission**, car aucune publication externe n'était permise. Un `git clone --mirror` complet suffit et prend environ 2 minutes (1 Gio). À faire avant la phase 2.

---

## 3. Arbre actuel (checkout de `main`)

### 3.1 Par nature

| Nature | Fichiers | Taille |
|---|---:|---:|
| Données | 1 054 | 659,9 Mio |
| Assets du site (css, images) | 38 | 9,4 Mio |
| Code (py, js, html) | 509 | 7,7 Mio |
| Tests | 152 | 2,7 Mio |
| Documentation | 83 | 0,8 Mio |
| Configuration | 33 | 0,2 Mio |
| Workflows | 18 | 0,1 Mio |

Le logiciel (code, tests, docs, configuration, workflows) pèse **moins de 12 Mio**. Le reste, soit **97 % du checkout**, est fait de données.

### 3.2 Données selon leur comportement réel (mesuré sur l'historique)

| Statut | Taille | Définition |
|---|---:|---|
| `journal_ou_historique_genere` | 187,9 Mio | Journaux et historiques réécrits en entier (`journal_intelligence.json`, `data/v3/journal/*.json`…) |
| `journal_ajout_seul` | 163,2 Mio | Journaux gelés `.jsonl` / `.jsonl.gz` |
| `historique_fige_de_fait` | 131,8 Mio | Non modifiés depuis plus de 7 jours |
| `production_regeneree` | 111,5 Mio | Au moins 20 commits en 30 jours |
| `production_ou_recente` | 65,5 Mio | Récents, peu modifiés |
| `temporaire_reconstructible` | 12,0 Mio | `cache_*`, `diagnostic/`, `ci_rapport/` |

### 3.3 Les 15 plus gros fichiers

| Fichier | Arbre (Mio) | Historique pack (Mio) | Versions | Commits en 30 j | Statut |
|---|---:|---:|---:|---:|---|
| `data/journal_intelligence.json` | 42,4 | 27,5 | 212 | 84 | réécrit en entier ; > 25 Mio donc exclu de Cloudflare (page Journal cassée sur le secours) |
| `archive/2026-10.json` | 22,0 | 5,0 | 57 | 0 | figé |
| `data/journal_memoire.json` | 20,8 | 6,7 | 212 | 84 | réécrit |
| `data/omega/journal.jsonl` | 20,7 | 21,1 | 63 | 34 | ajout seul |
| `archive/2026-11.json` | 20,6 | 6,6 | 57 | 31 | mois clos |
| `data/gamma/journal.jsonl.gz` | 20,4 | **39,7** | 19 | 19 | gzip réécrit |
| `historique_pronostics/2026-11.json` | 17,9 | 1,8 | 1 | 1 | mois clos |
| `data/europe_gamma/journal.jsonl` | 17,7 | 11,1 | 41 | 31 | ajout seul |
| `historique_pronostics/2026-10.json` | 17,4 | 1,8 | 1 | 1 | mois clos |
| `data/gamma/pronostics.json` | 15,4 | 23,6 | 56 | 34 | régénéré, lu par `pronostics_europe.html` |
| `data/alpha_serie/journal.jsonl` | 14,9 | 5,1 | 73 | 34 | ajout seul |
| `data/v/carnet.json` | 13,7 | 6,6 | 45 | 0 | figé |
| `data/calibration_p1/page_p1.json` | 13,5 | 8,6 | 83 | 55 | régénéré |
| `data/gamma/journal_mixte.jsonl` | 11,9 | 4,1 | 11 | 0 | figé |
| `archive/2026-12.json` | 11,6 | 3,3 | 30 | 30 | mois en cours |

Le plus gros dossier est `data/v3/`, avec 121 Mio (un journal V3 de 4 à 5 Mio par jour dans `data/v3/journal/`).

### 3.4 Règles d'exclusion

- **`.gitignore`** : seulement `__pycache__/`, `*.py[cod]` et `.pytest_cache/`. Aucune donnée générée n'est exclue de Git.
- **`.assetsignore`** (Cloudflare seulement) : exclut `.git`, `.github`, `tests`, `diagnostic`, `netlify`, `precalcul.json`, `historique_pronostics/`, `data/journal_intelligence.json`, `*.jsonl` et `*.jsonl.gz`. Résultat : 303 fichiers (275,4 Mio) non servis, 405,5 Mio servis. `data/v3/journal/*.json` (121 Mio), `archive/*.json` (56 Mio) et `data/archive_test/*.json.gz` **sont servis** alors qu'aucune page ne les charge.
- **`wrangler.jsonc`** : `"assets": {"directory": "."}`, donc la racine du dépôt entière.
- **`netlify.toml`** : `publish = "."`, sans build. **Tout le dépôt est publié sur Netlify**, archives comprises. Avec environ 15 commits par jour, chaque déploiement doit traiter un site de 681 Mio.

### 3.5 Doublons dans l'arbre

21 groupes, soit seulement 1,4 Mio redondants. Il s'agit surtout des captures `diagnostic/pages/*.html` en double de `tests/fixtures/pages_equipes/*.html`. Ce n'est pas un enjeu.

---

## 4. Historique Git

### 4.1 Où se trouvent les 988 Mio du pack (par famille)

| Famille | Arbre (Mio) | Historique pack (Mio) | Brut (Mio) |
|---|---:|---:|---:|
| État du pipeline (`precalcul*`, `cache_*`, `etat_systeme`, `data.json`…) | 14,8 | **305,1** | 6 047 |
| Journaux | 332,9 | 232,1 | 16 881 |
| Archive de test / pré-match (`archive_test`, `indices`, `archive/`…) | 84,5 | 166,8 | 2 435 |
| Données diverses (`pronostics.json` des moteurs, assemblage…) | 37,7 | 154,8 | 6 364 |
| Assets du site (dont des captures PNG) | 9,4 | 34,1 | 56 |
| Historique des pronostics | 55,1 | 22,7 | 4 329 |
| Europe et international | 44,9 | 22,1 | 918 |
| Modèles et calibrations | 20,9 | 15,4 | 722 |
| Journaux Pat sélection | 19,3 | 8,9 | 190 |
| Football-Data | 25,9 | 8,5 | 75 |
| Études | 21,8 | 4,9 | 54 |
| Base historique Pat sélection | 2,1 | 3,8 | 4 |
| **Logiciel** (code, docs, tests, configuration, workflows) | 11,5 | **5,4** | 78 |

Le logiciel représente **0,5 %** de l'historique.

### 4.2 Les chemins les plus lourds de l'historique

| Chemin | Pack (Mio) | Versions | Jours modifiés | Présent |
|---|---:|---:|---:|---|
| `precalcul.json` | 182,8 | 188 | 105 | oui |
| `precalcul_leger.json` | 54,1 | 184 | 102 | oui |
| `data/gamma/journal.jsonl.gz` | 39,7 | 19 | 11 | oui |
| `data/journal_intelligence.json` | 27,5 | 212 | 73 | oui |
| `data/gamma/pronostics.json` | 23,6 | 56 | 36 | oui |
| `cache_equipes.json` | 21,1 | 180 | 104 | oui |
| `data/omega/journal.jsonl` | 21,1 | 63 | 42 | oui |
| `data/selection_intelligence.json` | 20,2 | 319 | 69 | oui |
| `journal.json` | 17,7 | 244 | 82 | oui |
| `historique_pronostics.json` | 16,0 | 193 | 109 | supprimé le 14/12 |
| `data/gamma/journal.jsonl` | 12,6 | 38 | 26 | supprimé le 27/11 |
| `etat_systeme.json` | 11,7 | 355 | 92 | oui |
| `data/v3/pronostics_v3.json` | 11,6 | 146 | 77 | oui |
| `experiences_megapower/sorties/table2_bloc_tous.npz` | 11,6 | 1 | — | branche seulement |
| `data/calibration_p1/captures/p1_bureau.png` | 11,7 | 50 | 29 | oui |

La liste complète (400 chemins, avec le contrôle croisé de `git filter-repo --analyze` : 390 identiques à l'octet près, voir §10) est dans `AUDIT_OBJETS_GIT.json` → `chemins_par_poids_pack`.

### 4.3 Ce qui fait grossir le dépôt aujourd'hui (30 derniers jours)

| Chemin | Ajouté au pack en 30 j |
|---|---:|
| `precalcul.json` | 61,1 Mio |
| `data/gamma/journal.jsonl.gz` | 39,7 Mio |
| `precalcul_leger.json` | 19,0 Mio |
| `data/gamma/pronostics.json` | 18,9 Mio |
| `data/journal_intelligence.json` | 18,3 Mio |
| `historique_pronostics.json` (avant le découpage par mois) | 13,1 Mio |
| `data/europe_gamma/journal.jsonl`, `data/omega/journal.jsonl`, `journal.json`, `data/selection_intelligence.json` | environ 10 Mio chacun |

**Conclusion pour la feuille de route :** si l'on arrête de commiter les artefacts régénérés à chaque passage (phase 5), la croissance s'arrête **sans réécrire l'historique**. Externaliser les archives figées allège le checkout, mais pas la croissance.

### 4.4 Poids par référence

| Branche | Octets uniques hors `main` | Commits en avance / en retard |
|---|---:|---|
| `megapower-audit` | 22,8 Mio | 8 / 440 |
| `moteur-dc-elo` | 5,9 Mio | 15 / 705 |
| `base-implementation` | 2,5 Mio | 70 / 1 176 |
| `classement-descriptif-fd` | 2,5 Mio | 62 / 613 |
| les 272 autres | < 2 Mio chacune | 176 fusionnées (0 en avance) |

---

## 5. Cartographie des dépendances

La méthode est détaillée dans `AUDIT_DEPENDANCES_DONNEES.json` → `methode`. En résumé :

- Les fichiers datés sont regroupés en **303 groupes**, par exemple `data/archive_test/{date}.json.gz` ou `data/football_data/snapshots/{saison}/raw/*.csv`.
- Le script recherche chaque nom de fichier ou dossier dans tous les `.py`, `.js`, `.html` et `.yml`, et attribue un niveau de confiance à chaque référence. Les références ambiguës sont listées mais **ne comptent pas** comme lecteur.
- Un graphe d'import Python (statique, aucune exécution) trouve les lecteurs indirects sur deux niveaux.
- Le lien vers les workflows se fait par les scripts qu'ils lancent ; le lien vers les pages, par les `<script src>`.
- Chaque référence est donnée avec son fichier, sa ligne et un extrait.

### 5.1 Les exemples demandés

| Donnée | Lecteurs directs (extrait) | Moteurs touchés (directs et indirects) | Workflows | Qui la commite |
|---|---|---|---|---|
| `data/bloc_saisons/bloc_2526_2627.json.gz` | `moteur_dc/donnees.py`, `moteur_omega/donnees.py`, `moteur_omega_v3/donnees.py`, `alpha_serie/robustesse.py`, `verif_etude.py`, `verif_regle_buts.py`, `verif_regle_plus25.py` | DC, Omega, Gamma (omega_v3), alpha ; par import : Megapower, Élites, Sigma, Sigma Europe, Pat sélection, Sélections (43 modules) | `pipeline.yml`, `calibration_parallele.yml` | `journal.yml` (`git add -A data`), `pipeline.yml` (`git add -A`). Construit par `matrice_scenarios/bloc_saisons.py` |
| `data/archive_test/{date}.json.gz` (82 fichiers) | `archive_donnees_test.py` (écrivain), `alpha_serie/{calibration,robustesse,suivi}.py`, `archetype_selector/sources.py`, `banc_historique.py`, `enregistre_scores_historique.py`, `collecte_europe.py`… | 82 modules moteurs | `pipeline`, `journal`, `europe`, `selector`, `scores_rattrapage`, `calibration_parallele` | `pipeline.yml`, `journal.yml` |
| Snapshots Football-Data `data/football_data/snapshots/{saison}/raw/*.csv` (110 fichiers) | `archive_football_data.py` (écrivain), `matrice_scenarios/bloc_saisons.py`, `matrice_scenarios/football_data.py`, `journal/journal_n1.py`, `journal/journal_runner.py`, `moteur_elites/etude.py`, `pouvoir_predictif.py` | blocs de saisons, journal, Élites (étude) | `football_data_snapshot.yml` (le 5 juillet), `pipeline.yml`, `journal.yml` | `football_data_snapshot.yml` |
| `data/pat_selection/base_historique.csv.gz` | `pat_selection/matrice.py` (lecteur), `etudes/pat_selection/construire_base.py` (écrivain) | `pat_selection/{matrice,robuste,suivi}.py` | `pipeline.yml` | `pipeline.yml`, `journal.yml` |
| Journaux gelés (`data/*/journal*.jsonl`, `.jsonl.gz`) | `suivi.py` de chaque moteur, `bilan_reel.py`, `megapower/tri_moteurs.py`, `suivi._lire` | chaque moteur autonome | `pipeline.yml`, `europe.yml`, `calibration_parallele.yml`, `selector.yml` | `pipeline.yml`, `journal.yml`, `europe.yml`, `selector.yml` |
| `historique_pronostics/{mois}.json` | **`historique_mensuel.py`, seul lecteur et écrivain** (vérifié à la main, chemin dérivé de `FICHIER`) | v2r, Megapower, Élites, Sigma, Pat sélection, archetype_model (par import) | `pipeline`, `journal`, `scores_rattrapage`, `calibration_parallele` | `pipeline.yml`, `scores_rattrapage.yml` |
| `data/assemblage/equipes.json` | **`contrat_moteur.py`** et aussi `moteur_dc/donnees.py`, `moteur_omega_v3/donnees.py`, `archive_donnees_test.py`, `historique_permanent.py`, `p1_source_med.py` | DC, Gamma, Megapower, Élites | `pipeline`, `journal`, `scores_rattrapage`, `calibration_parallele` | `pipeline.yml`, `journal.yml` |

### 5.2 Fichiers protégés concernés par les données

| Fichier protégé | Données qu'il lit ou écrit |
|---|---|
| `calculs.py` | `precalcul.json` |
| `run_pipeline.py` | `data.json`, `matchs_du_jour.json`, `matchs_demain.json`, `panier.json`, `precalcul.json`, `historique_pronostics/` (via `historique_mensuel`), `diagnostic/resultat_capture.json` |
| `scraper_details.py` | `diagnostic/resultat_capture.json` |
| `contrat_moteur.py` | `data/assemblage/equipes.json`, `data/correspondances/equipes.json` |

Ces fichiers ne peuvent pas être externalisés sans une couche qui leur présente les fichiers **aux mêmes chemins** (voir §8).

### 5.3 Données lues par les pages du site (15 pages)

Les données dont dépend l'affichage pèsent environ 103 Mio. Les principales :

- `data/journal_intelligence.json` (42 Mio) → `journal.html`
- `data/verif_pronostics/page_verif.json` et `journal_selections.jsonl` → `pronostics_verif.html`, `pronostics_selections.html`
- `journal.json` → `journal.html`
- `precalcul_leger.json` → `panier.html`, `pronostics_v3.html`
- `etat_systeme.json`, `controle_saisons.json` → `systeme.html`
- `data/pat_selection/*/pronostics.json` → `pronostics_pat.html`
- `data/selector/*` → `selector.html`
- `data/tickets_note/page.json` → `tickets.html`
- `data/accueil/tickets_accueil.json` → `index.html`

La liste complète est dans `PLAN_MIGRATION_LOTS.json` → `lots.7.pages_concernees`. **Ces fichiers doivent rester servis par Netlify** tant qu'une route équivalente (fonction Netlify ou Worker) n'existe pas.

### 5.4 Orphelins probables

55 groupes (14 Mio) n'ont aucun lecteur détecté : des sorties d'études dans `docs/` et `evaluation/`, `fixture_rejeu_10092026.json`, `data/controles/archive_dedoublonnage_*.json.gz` (sauvegardes de dédoublonnage), `data/verif_pronostics/ancien_journal_*.jsonl`, des captures PNG, `data/football_data/manifest.json`… **« Orphelin » ne veut pas dire inutile** : beaucoup sont des preuves conservées volontairement. Aucune suppression n'est proposée, seulement une externalisation dans le lot 1.

### 5.5 Workflows

| Workflow | Planification | Groupe de concurrence | Checkout | Pousse sur `main` | Chemins commités |
|---|---|---|---|---|---|
| `pipeline.yml` | 21:00 UTC chaque jour | `pipeline-archetype-foot` | profondeur 1 | oui, `rebase -X theirs` ×5 | **`git add -A` (tout le dépôt)**, garde-fou 99 Mo |
| `journal.yml` | 05:07 chaque jour | `pipeline-archetype-foot` | profondeur 1 | oui | `data` entier, `journal.json`, `etat_systeme.json`, `controle_saisons.json` |
| `europe.yml` | 05:40 chaque jour | `pipeline-archetype-foot` | profondeur 1 | oui | `data/europe`, `data/europe_gamma` |
| `renseignements_fotmob.yml` | **toutes les heures** et 2 passages par jour | `renseignements-fotmob` | profondeur 1 | oui | `data/renseignements/fotmob` |
| `renseignements.yml` | toutes les heures (en pause sur GitHub) | `renseignements-gemini` | profondeur 1 | oui | `data/renseignements` |
| `selector.yml` | manuel ou déclenché | `archetype-selector` | **`fetch-depth: 0` (historique complet, environ 1 Gio)** | oui | `data/selector` |
| `scores_rattrapage.yml` | manuel | `pipeline-archetype-foot` | profondeur 1 | oui | `historique_pronostics`, `journal.json`, `data/indices` |
| `calibration_parallele.yml` | manuel | `pipeline-archetype-foot` | profondeur 1 | oui | `data/calibration_p1/*`, `data/verif_pronostics`, `data/tickets_note`… |
| `football_data_collecte.yml` | manuel | `pipeline-archetype-foot` | profondeur 1 | oui | `data/football_data/` |
| `football_data_snapshot.yml` | le 5 juillet | aucun | profondeur 1 | oui | `data/football_data/snapshots/<saison>/` |
| `diagnostic_pages.yml` / `diagnostic_sources.yml` | manuel | pipeline / `diagnostic-sources` | profondeur 1 | oui | `diagnostic/` |
| `inventaire_football_data.yml` | manuel | `inventaire-fd` | profondeur 1 | sur sa propre branche | `data/inventaire` |
| `ci-migration`, `journal-ci`, `selector-ci`, `test-v3`, `sonde_transfermarkt` | manuel | — | — | non | — |

Même en profondeur 1, chaque checkout télécharge l'arbre courant entier (681 Mio non compressés). Cela arrive **environ 30 fois par jour** (FotMob toutes les heures, plus les crons quotidiens), et environ 55 fois si les renseignements Gemini sont réactivés.

---

## 6. Classement des fichiers

Le détail fichier par fichier, avec le SHA-256, la raison, le lot, le nombre de moteurs, les pages et les workflows concernés, est dans `PLAN_MIGRATION_LOTS.json` → `fichiers`.

| Décision | Fichiers | Arbre | Historique pack |
|---|---:|---:|---:|
| **À externaliser** (lots 1 à 7) | 1 095 | 671,9 Mio | 862,2 Mio |
| **À conserver dans Git** (pages, assets, docs, tests, fixtures, petites données) | 476 | 6,5 Mio | 20,5 Mio |
| **À ne jamais toucher** pendant la migration | 316 | 2,5 Mio | 1,1 Mio |

**Les 316 fichiers à ne jamais toucher :**

- les 4 fichiers protégés : `calculs.py`, `run_pipeline.py`, `scraper_details.py`, `contrat_moteur.py` ;
- 261 fichiers de code moteur : `archetype_model/`, `moteur_*`, `alpha_serie/`, `megapower/`, `pat_selection/`, `matrice_scenarios/`, `journal/`, `renseignements/`, `sources_calendrier/`… ;
- les 18 workflows ;
- 33 fichiers de configuration (`config/`, `parametres.json` des moteurs, `netlify.toml`, `wrangler.jsonc`, `.assetsignore`, `_headers`, `requirements.txt`).

S'y ajoutent des **règles de contenu** :

- les journaux gelés ne sont jamais réécrits ;
- l'archive de test n'est jamais allégée (`docs/CLAUDE_ARCHIVE.md`) ;
- les seuils et calibrations ne sont pas modifiés.

---

## 7. Proposition de migration par lots

Les chiffres d'historique ne se récupèrent **qu'avec une réécriture de l'historique** (phase 7B). La colonne « Ajouté en 30 j » indique la croissance qu'on évite dès que ces fichiers ne sont plus commités (phase 5), **sans réécriture**.

| Lot | Contenu | Fichiers | Arbre (Mio) | Historique (Mio) | Ajouté en 30 j (Mio) | Moteurs lecteurs | Pages | Workflows qui commitent |
|---|---|---:|---:|---:|---:|---:|---:|---|
| 1 | Études terminées, diagnostics, inventaire Football-Data, sorties d'études | 142 | 33,7 | 11,6 | 0,4 | 43 | 0 | pipeline, journal, diagnostic_*, inventaire_fd, ci-migration |
| 2 | Europe et international (`historique_europe`, `europe`, `selections`) | 211 | 25,2 | 7,1 | 5,7 | 11 | 0 | europe, pipeline, journal |
| 3 | Football-Data (snapshots figés et saison en cours) | 299 | 25,9 | 8,5 | 2,1 | 10 | 0 | football_data_*, pipeline, journal |
| 4 | Blocs de saisons, `calibration_p1`, `historique_med`, base Pat sélection | 22 | 23,0 | 19,2 | 17,3 | 44 | 0 | calibration_parallele, pipeline, journal |
| 5 | Archives de test et pré-match (`archive_test`, `indices`, `archive/`, `historique_pronostics/`, `historique_permanent`, `controles`) | 206 | 144,7 | 181,4 | 94,9 | 96 | 0 | pipeline, journal, scores_rattrapage, calibration_parallele |
| 6 | Journaux gelés et historiques générés (`*/journal*.jsonl[.gz]`, `data/v3/journal/`, `journal_memoire`, carnets V/V2R) | 121 | 316,4 | 178,9 | 113,8 | 56 | 0 | pipeline, journal, europe, selector, calibration_parallele |
| 7 | Données lues par les pages, et état du pipeline (`precalcul*`, `cache_*`, `etat_systeme`, `pronostics.json`…) | 94 | 102,9 | 455,5 | 205,6 | 89 | 15 | presque tous |

### Risques et besoins par lot

| Lot | Risque mesuré | Points d'attention | Cache et secours nécessaires |
|---|---|---|---|
| 1 | Faible | `diagnostic/resultat_capture.json` est lu par `run_pipeline.py` et `scraper_details.py` (protégés) : **le sortir du lot 1** et le garder. | Aucun. Lecture manuelle. |
| 2 | Faible à moyen | `data/europe/entrees_europe.json` est lu à chaque passage par `moteur_europe_gamma`, `moteur_sigma_europe` et `collecte_europe`, et réécrit par `europe.yml`. Ce n'est pas une archive figée. | Cache local et copie de la veille si R2 est indisponible. |
| 3 | Moyen | Snapshots immuables : facile. `raw/{saison en cours}` est réécrit par `collecte_football_data.py`, donc à versionner par date de collecte. | Cache local permanent, car les données sont immuables. |
| 4 | **Élevé** | `bloc_2526_2627.json.gz` est lu en direct par 4 moteurs et 3 onglets d'Analyse Verdict. `page_p1.json` (13,5 Mio) est régénéré. | Cache obligatoire avant le run, vérification SHA-256. Sans le bloc, pas de calcul (NO DATA → NO GO). |
| 5 | **Élevé** | L'archive de test est **réécrite après coup** (scores, dédoublonnage, recalage du calendrier), donc elle n'est pas immuable avant J+n. `historique_pronostics/` n'a qu'une porte, `historique_mensuel.py`, ce qui en fait le meilleur candidat pour un adaptateur. | Matérialisation complète avant le run nocturne. Publication par versions. |
| 6 | Moyen à élevé | Journaux en **ajout seul**, écrits par plusieurs workflows. La règle de Patrick sur les bilans exige qu'aucune ligne ne soit perdue. | Écriture : ajout local puis publication versionnée sous verrou. Lecture : dernière version et ajouts du jour. |
| 7 | **Élevé** | 15 pages et 3 fichiers protégés (`calculs.py`, `run_pipeline.py`, `contrat_moteur.py`). Netlify sert tout le dépôt. | Route de lecture (fonction Netlify ou Worker) obligatoire avant tout retrait. Cache HTTP court. Dernière version connue en secours. |

### Gains possibles

| Action | Gain sur le checkout et le déploiement | Gain sur l'historique |
|---|---|---|
| Lots 1 à 6 hors de Git (phase 7A) | −569 Mio (681 → environ 112 Mio) | 0, l'historique reste |
| Lot 7 servi par une route (phase 7A) | −103 Mio supplémentaires | 0 |
| Arrêt des commits d'artefacts régénérés (phase 5) | — | **la croissance passe de 17 Mio/jour à presque 0** (environ 440 des 515 Mio des 30 derniers jours) |
| Réécriture `git filter-repo` (phase 7B) | — | jusqu'à −862 Mio : pack estimé entre 100 et 150 Mio. Estimation, à mesurer sur une copie avant toute décision. |
| Suppression des 176 branches fusionnées | 0 | environ 0 (36,7 Mio pour l'ensemble des branches) |

---

## 8. Recommandations pour ajuster la feuille de route

1. **Faire la phase 5 au plus tôt, en parallèle des phases 2 et 3.** C'est elle qui arrête la croissance (17 Mio/jour), et elle n'exige aucune réécriture d'historique. La priorité est de cesser de recommiter à chaque passage `precalcul.json`, `precalcul_leger.json`, les `cache_*.json`, `etat_systeme.json`, `data/selection_intelligence.json`, `data/journal_intelligence.json`, les `pronostics.json` des moteurs et `data/gamma/journal.jsonl.gz`.
2. **Concevoir la couche d'accès de la phase 3 comme une « matérialisation » de fichiers, pas comme une API à appeler dans les moteurs.** Les moteurs lisent des **chemins de fichiers** en direct, et `contrat_moteur.py` ne couvre que l'assemblage. Concrètement :
   - une étape `archetype_data sync` télécharge, vérifie (SHA-256) et place chaque objet **à son chemin historique** avant le run ;
   - une étape `archetype_data publish` publie ensuite les fichiers écrits.

   Ainsi, aucun moteur ni fichier protégé n'est modifié, conformément au §4 de la feuille de route. `historique_mensuel.py` montre déjà ce modèle à porte unique.
3. **Ne plus réécrire de fichiers `.gz` dans Git.** Chaque réécriture ajoute le fichier entier. Une fois en R2, le gzip redevient pertinent.
4. **Traiter Netlify comme l'hébergement principal dans les phases 2, 3 et 7.** `publish = "."` publie tout le dépôt. Une étape de build qui copie seulement les fichiers du site dans un dossier `site/` réduirait le déploiement dès maintenant, sans toucher aux données. La route de données du lot 7 peut être une fonction Netlify (un dossier `netlify/functions` existe déjà) ou un Worker Cloudflare.
5. **Unifier la concurrence des pushes sur `main`** (phase 5). Les workflows `renseignements*` et `selector` n'utilisent pas le groupe `pipeline-archetype-foot`. Remplacer aussi `git add -A` et `rebase -X theirs` par une publication ciblée et versionnée.
6. **Checkout clairsemé** (`sparse-checkout`) pour les workflows horaires, et suppression du `fetch-depth: 0` de `selector.yml` s'il n'est pas nécessaire.
7. **Phase 7B (réécriture) :** à décider seulement après la phase 5, sur une mesure faite sur une copie. Le gain sur l'historique est réel (environ 860 Mio), mais 18 PR ouvertes et 276 branches seraient touchées.
8. **Vérifier `data/journal_intelligence.json`** : 42,4 Mio aujourd'hui, réécrit à chaque passage. GitHub avertit à partir de 50 Mo par fichier, et le fichier est déjà exclu du site de secours. C'est le prochain à atteindre une limite.

---

## 9. Points de vigilance

- **PR #235** (`commercialisation/fiabilisation-2026-12`) modifie `.assetsignore` (exclusion de `docs`, `etudes`, `*.py`…). La phase 7 modifiera le même fichier. Il faut les fusionner **séparément** et refaire l'inventaire Cloudflare après #235.
- **Archive de test réécrite après coup :** elle ne peut pas être déclarée immuable (`immutable: true` dans le catalogue) avant que tous les matchs du jour aient leur score et que le dédoublonnage soit passé. Il faut définir une règle de « gel » (par exemple J+7) avant la phase 4.
- **Données publiques :** le dépôt est public et Netlify sert déjà `data/` entier. La sensibilité des données reste donc à décider avant de rendre un bucket privé : quelles données doivent rester publiques ?

---

## 10. Tests et preuves

| Contrôle | Résultat |
|---|---|
| Somme des tailles de l'inventaire = taille de l'arbre `main` | ✅ 713 929 885 octets |
| Taille Git = taille sur disque, pour chaque fichier | ✅ |
| Chaque fichier inventorié a un chemin et un SHA-256 | ✅ 1 887 sur 1 887 |
| Somme des objets (`objectsize:disk`) ≈ taille du pack | ✅ 1 035 523 892 octets contre 1 036 524 544 pour `size-pack` (écart de 0,1 %, structure du pack) |
| Poids historique par chemin, contre `git filter-repo --analyze` | ✅ 390 chemins identiques sur 400 ; 7 écarts de quelques octets ; 3 petits fichiers `data/selector/classement*.json` avec plus de 1 % d'écart (blobs partagés entre plusieurs chemins, répartis autrement par les deux outils) |
| Chaque lecteur est accompagné d'une référence de code (fichier, ligne, extrait) | ✅ 0 groupe sans référence |
| `pytest tests -m "not donnees_du_jour"` | ✅ 4 282 réussis, 2 ignorés, 3 désélectionnés (254 s) |
| `pytest tests -m donnees_du_jour` | ✅ 3 réussis |
| Aucune donnée modifiée par les tests | ✅ `git status` vide après les tests |

Les journaux sont dans `audit_stockage/journaux/` : `git_sizer.txt`, `pytest_*.txt`, `poids_branches.txt`, `commandes_git_executees.txt`, `controles_coherence.json`.

### Limites de la méthode

- La détection des lecteurs est **statique**. Les chemins construits à partir d'une autre variable échappent à la recherche par nom. Ils sont récupérés quand le dossier apparaît comme un chemin (confiance `dossier_partiel`), ou à la main (`verifie_manuellement` : `historique_mensuel.py`). La phase 3 devra confirmer la liste par une **exécution instrumentée** : journaliser chaque `open()` pendant un pipeline complet sur une copie.
- Le mode lecture ou écriture d'une référence est une heuristique (`open(..., "w")`, `dump`, `write`, `git add`…).
- Le poids pack d'un blob partagé par plusieurs chemins est réparti à parts égales. Les tailles de pack dépendent du dernier `repack` : un ordre de grandeur, pas un montant facturable.
- Les `refs/pull/*` du serveur GitHub ne sont pas clonées. GitHub annonce 993 020 Kio, contre 1 012 231 Kio pour le pack local. Le pack du serveur est compressé différemment.

---

## 11. Reproduire l'audit

```bash
git clone --no-single-branch https://github.com/Patzaza81/archetype-foot && cd archetype-foot
git checkout cc65bafe06052ac28badac0450df8cfca7f5907b
git clone --mirror . /tmp/miroir.git && (cd /tmp/miroir.git && git filter-repo --analyze && git-sizer --json --json-version=2 > /tmp/git_sizer.json)
for r in $(git for-each-ref --format='%(refname)' refs/remotes/origin | grep -v '/HEAD$'); do echo "$r $(git rev-list --objects --disk-usage $r ^refs/remotes/origin/main) $(git rev-list --count $r ^refs/remotes/origin/main) $(git rev-list --count refs/remotes/origin/main ^$r) $(git log -1 --format=%cI $r)"; done > /tmp/poids_branches.txt
python audit_stockage/audit_stockage.py --depot . --sortie /tmp/audit --filter-repo-analysis /tmp/miroir.git/filter-repo/analysis --git-sizer-json /tmp/git_sizer.json --poids-branches /tmp/poids_branches.txt
```

## Livrables

| Fichier | Contenu |
|---|---|
| `AUDIT_STOCKAGE_INITIAL.json` | 1 887 fichiers : taille, SHA-256, blob Git, format, nature, famille, dates, commits (total et 30 j), versions, poids historique, statut, Netlify et Cloudflare, usages |
| `AUDIT_DEPENDANCES_DONNEES.json` | 303 groupes : lecteurs directs et indirects, moteurs, pages, workflows, écrivains, références (fichier, ligne, extrait, confiance) ; 18 workflows analysés ; imports inverses |
| `AUDIT_OBJETS_GIT.json` | Résumé des objets, git-sizer, 150 plus gros blobs, 400 chemins les plus lourds, 150 chemins supprimés, croissance par jour et par chemin, poids par dossier, extension et famille, doublons, poids des 276 branches |
| `PLAN_MIGRATION_LOTS.json` | Décision par fichier (externaliser, conserver, ne jamais toucher), lots 1 à 7 avec tailles, croissance, moteurs, pages, workflows et fichiers protégés |
| `audit_stockage.py` | Script en lecture seule qui produit les quatre JSON |
| `journaux/` | Sorties des outils et des tests |

---

## Erratum du 15/12/2026 (vérifications de la mission 2)

1. **Plus gros blob.** Il fait **102 412 158 octets**, soit 102,4 Mo décimaux et 97,67 Mio. Il est donc **au-dessus de 100 Mo décimaux**. La première version du rapport le disait « juste sous la limite de 100 Mo », ce qui ne pouvait pas s'affirmer sans vérification. La limite de GitHub est de **100 Mio, soit 104 857 600 octets** ([documentation GitHub](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github) : avertissement au-delà de 50 Mio, refus au-delà de 100 Mio). Ce blob passe sous cette limite avec une marge de **2 445 442 octets**. GitHub l'a d'ailleurs accepté, puisqu'il est sur le serveur. Le garde-fou de `pipeline.yml` (99 000 000 octets) reste plus prudent que la limite réelle.
2. **Page Europe.** `data/gamma/pronostics.json` et `data/omega/pronostics.json` ne sont **plus chargés par aucune page** depuis le ménage du 07/12. Le rattachement du §5.3 venait d'une ressemblance de noms de fichiers. La liste exacte des fichiers chargés par les pages est établie par la mission 2 (`publication_site/`), contrôlée dans un navigateur.
3. **Croissance.** Les chiffres « ajouté en 30 jours » attribuent à chaque version sa taille actuelle dans le pack. Or Git garde la version la plus récente en entier et les plus anciennes sous forme de différences, ce qui gonfle les jours récents. La mesure fiable est celle des bundles incrémentaux, c'est-à-dire ce qu'un push transmet : **14,7 Mio par jour depuis le 15/11, 16,0 depuis le 01/12 et 15,9 depuis le 08/12**. L'ordre de grandeur (environ 16 Mio par jour) et les conclusions ne changent pas.
4. **Fichiers JSON de cet audit.** Les 4 fichiers totalisent 5 155 168 octets (158 989 lignes à cause de l'indentation, 549 Ko compressés). Ce sont des instantanés écrits une seule fois, sans croissance s'ils ne sont pas régénérés. Ils sont copiés hors de Git avec la sauvegarde de la mission 2 (SHA-256 vérifiés). Recommandation : ne fusionner que le rapport et le script, et garder les 4 JSON hors de `main`.
