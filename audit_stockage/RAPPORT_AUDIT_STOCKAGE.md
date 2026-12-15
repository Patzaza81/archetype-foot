# Rapport d'audit du stockage — Mission 1 (audit physique et cartographie des dépendances)

Dépôt `Patzaza81/archetype-foot`, branche `audit/stockage-mission-1`, créée depuis `main` au SHA
`913aa04ef58aa087d37bbe2912b5ee8dbde0c42c` (commit « Mise à jour pipeline » du 15/12/2026 à 16:04:28 UTC).
Audit fait le 15/12/2026. **Rien n'a été modifié, déplacé, compressé, renommé ni supprimé** en dehors du dossier
`audit_stockage/`, qui est ajouté par cette branche. Aucun historique réécrit, aucun déploiement, aucune archive publiée.

Unités : Kio, Mio, Gio = 1 024, 1 024², 1 024³ octets. Les limites de GitHub (50 Mo et 100 Mo) sont en Mo (10⁶).

---

## 1. Résumé

1. **L'arbre de `main` pèse 680,7 Mio (1 887 fichiers)**. Le code n'en est qu'une petite partie : les données (`data/`,
   `archive/`, `historique_pronostics/`) font 627,8 Mio. Le logiciel (code, pages, configuration, documentation
   courte, soit les fichiers classés « ne jamais toucher ») pèse 8,4 Mio.
2. **L'historique Git pèse 986,3 Mio compressés (37,2 Gio non compressés)** sur les 523 références relevées
   (276 branches, 230 têtes de PR, 17 fusions de PR). **97,0 % de ce poids vient des données** : retirer de
   l'historique les fichiers classés « à externaliser » ramènerait le pack à **29,7 Mio**, mesuré par simulation sur
   une copie jetable.
3. **La croissance vient des commits automatiques** : 887,1 Mio sur 986,3 Mio (90 %) ont été ajoutés par les bots des
   workflows, dont 740,9 Mio par le seul message « Mise à jour pipeline ». Le dépôt a pris **514,7 Mio en 30 jours**
   (256,3 Mio en octobre, 349,7 Mio en novembre, 295,8 Mio du 1ᵉʳ au 15 décembre).
4. **Le premier levier n'est pas l'archive historique mais les artefacts régénérés à chaque passage** (77 fichiers :
   `precalcul.json`, `precalcul_leger.json`, caches de la racine, données des pages…). Ils ne pèsent que 155,1 Mio dans
   l'arbre mais **481,0 Mio dans l'historique (48,8 % du pack, mesuré)**. `precalcul.json` seul : 180,9 Mio pour 188
   versions. C'est le sujet de la **Phase 5** de la feuille de route (workflows) : tant que les workflows commitent ces
   fichiers, toute migration d'archives sera reprise par la croissance.
5. **Limites qui approchent** (projection linéaire sur 14 jours) : `data/journal_memoire.json` (20,8 Mio, publié sur
   Cloudflare) atteindrait la limite de 25 Mio par fichier de Cloudflare **vers le 16/01/2027**,
   `data/calibration_p1/page_p1.json` (13,5 Mio) **vers le 19/01/2027** ; `archive/2026-12.json` finira le mois près de
   25 Mio. `data/journal_intelligence.json` a déjà dépassé **71,8 Mo** sur 30 jours (alerte GitHub à 50 Mo).
6. **Plusieurs hypothèses de la feuille de route ne correspondent pas à l'existant** (§ 11) : il n'y a ni R2 ni Worker
   aujourd'hui (Cloudflare est un hébergement statique de secours, Netlify est l'hébergement principal) ;
   `contrat_moteur.py` n'est pas la passerelle des moteurs (c'est un contrôle, importé par un seul module hors tests ;
   DC et Gamma lisent `data/assemblage/equipes.json` sans passer par lui, et 90 modules hors tests lisent des données
   directement) ; toutes les données sont déjà publiques sur le site Netlify.
7. **Tests existants** : tous réussis avant et après l'ajout du dossier d'audit (§ 14) ; `git status` vide après les
   tests sur le SHA de référence.

---

## 2. Périmètre, référence et garanties

| Élément | Valeur |
|---|---|
| SHA de référence de `main` | `913aa04ef58aa087d37bbe2912b5ee8dbde0c42c` (arbre `39301f7c…`) |
| Relevé des références | 15/12/2026 16:07 UTC, figé dans `REFERENCES_RELEVEES.tsv` (523 lignes) |
| Taille annoncée par l'API GitHub | 993 020 Kio (969,7 Mio) |
| Base d'objets analysée | clone miroir, un seul pack (`git clone --mirror`), dans le dossier temporaire de la session |
| Branche de l'audit | `audit/stockage-mission-1`, créée depuis le SHA de référence |
| Fichiers ajoutés | uniquement `audit_stockage/` |

`main` a avancé pendant l'audit (commits des workflows) : tous les chiffres de l'arbre sont calculés sur le SHA de
référence ; ceux de l'historique, sur les SHA figés au relevé. La vérification « rien d'autre n'a changé » compare
l'arbre de la branche au SHA de référence (`verifier_audit.py`, § 14).

Règles de la mission respectées : branche dédiée depuis le SHA exact de `main` ; `main`, moteurs et données non
touchés ; aucun fichier supprimé, déplacé, compressé ni renommé ; aucun historique réécrit (les simulations de
`git filter-repo` ont tourné sur des **copies** du miroir, sans dépôt distant configuré, puis ont été effacées) ;
aucun déploiement ; aucune publication externe. La PR commerciale #235 n'a pas été touchée.

---

## 3. Livrables

| Fichier | Contenu |
|---|---|
| `AUDIT_STOCKAGE_INITIAL.json` | Les 1 887 fichiers de l'arbre : taille, SHA-256, blob Git, format réel (gzip décompressé et vérifié, JSON/JSONL valide), dates et nombre de commits (7 et 30 jours), famille, publication Netlify et Cloudflare, dépassements de limites ; totaux par famille, dossier, extension ; doublons |
| `AUDIT_OBJETS_GIT.json` | Les 35 729 objets de toutes les références : poids par chemin, par état (présent, branche seulement, supprimé partout), par famille, par mois, par auteur et message de commit ; plus gros blobs ; fichiers supprimés ; poids propre de chaque branche |
| `AUDIT_DEPENDANCES_DONNEES.json` | Pour chaque fichier de données : lecteurs, écrivains, références au code (fichier et ligne), workflows, pages du site, moteurs ; graphe des imports ; motifs non résolus |
| `AUDIT_CLASSEMENT.json` | Décision par fichier (ne jamais toucher, conserver, externaliser, historique seulement), lot 1 à 7, nature, risque, motifs |
| `LISTE_CLASSEE_FICHIERS.md` | La même liste, lisible, classée et triée par poids |
| `AUDIT_CROISSANCE_FICHIERS.json` | Taille jour par jour des fichiers de plus de 5 Mio, pente, projection vers 25 Mio et 100 Mo |
| `AUDIT_SIMULATION_ALLEGEMENT.json` | Gain **mesuré** de chaque lot par `git filter-repo` sur copie jetable |
| `AUDIT_VERIFICATIONS.json` | Contrôles de cohérence (§ 13) |
| `RESULTATS_TESTS.json` | Tests existants, sur la référence et sur la branche |
| `JOURNAL_COMMANDES.md` | Commandes exécutées, outils, durées, recoupements |
| `REFERENCE.json`, `REFERENCES_RELEVEES.tsv` | Point de référence figé |
| `*.py` | Scripts de l'audit, relançables (lecture seule, sauf leurs propres sorties) |

---

## 4. L'arbre courant (SHA de référence)

**Totaux** : 1 887 fichiers, 713 787 188 octets (680,7 Mio). Aucun fichier non suivi dans le checkout.

| Dossier | Fichiers | Mio |
|---|---:|---:|
| `data/` | 942 | 516,6 |
| `archive/` | 4 | 56,1 |
| `historique_pronostics/` | 5 | 55,1 |
| racine | 183 | 22,7 |
| `docs/` | 138 | 13,2 |
| `evaluation/` | 43 | 5,8 |
| `diagnostic/` | 44 | 5,5 |
| `tests/` | 152 | 2,7 |
| tous les dossiers de code réunis | — | moins de 2 |

**Par nature** (classement § 9) :

| Nature | Fichiers | Arbre (Mio) | Historique compressé (Mio) |
|---|---:|---:|---:|
| Journaux en ajout seul (journaux gelés des moteurs, registres) | 128 | 273,9 | 161,5 |
| Artefacts régénérés à chaque passage | 77 | 155,1 | 480,2 |
| Archives vivantes (complétées chaque jour : archive de test, historique mensuel…) | 125 | 110,3 | 164,5 |
| Données vivantes (état, paramètres, sorties courantes) | 309 | 54,1 | 24,8 |
| Archives figées (snapshots Football-Data, saisons closes…) | 272 | 46,7 | 18,3 |
| Recherche (études, évaluations terminées) | 154 | 27,4 | 10,7 |
| Diagnostic (captures, rapports) | 47 | 6,3 | 18,8 |
| Logiciel | 738 | 6,6 | 3,7 |
| Configuration | 37 | 0,4 | 1,0 |

**Principales familles** : journaux des moteurs 273,5 Mio (dont `data/v3/journal/` 119,6 Mio en 82 fichiers
quotidiens), données de production 154,0 Mio, `archive/` (archetype-model) 56,1 Mio, historique des pronostics
55,1 Mio, snapshots Football-Data 20,7 Mio, calibrations 19,5 Mio, archive de test 14,2 Mio.

**Fichiers gzip** : 171 fichiers, 40,6 Mio compressés pour 342,2 Mio décompressés, tous lisibles.

**Doublons** : 21 groupes de fichiers au contenu identique, presque tous du code (copies `moteur_europe/` et
`moteur_v3/`, fichiers de `diagnostic/` repris comme jeux d'essai des tests) ; une donnée :
`data/selector/classement.json` = `data/selector/classements/2026-12-15.json` (copie voulue du classement du jour).
Gain négligeable : les doublons ne sont pas une cause du poids.

**Publication** :

- **Netlify** (hébergement principal, `netlify.toml`, `publish = "."`, aucun build) publie **tout l'arbre :
  713,8 Mo**, y compris les journaux, `tests/`, `docs/` et le code Python. Toutes les données sont donc déjà
  lisibles par n'importe qui à l'adresse du site.
- **Cloudflare** (hébergement statique de secours, `wrangler.jsonc`, `assets.directory = "."`, sans Worker ni R2)
  publie **1 584 fichiers, 405,4 Mio** : `.assetsignore` exclut `tests`, `diagnostic`, `*.jsonl`, `*.jsonl.gz`,
  `historique_pronostics`, `precalcul.json` et `data/journal_intelligence.json`. Le calcul a été fait deux fois
  (`git check-ignore` et la bibliothèque `pathspec`) avec un résultat identique.
- Seul fichier de plus de 25 Mio : `data/journal_intelligence.json` (42,4 Mio), déjà exclu de Cloudflare — la page
  Journal ne peut donc pas le charger sur le site de secours.
- Aucun fichier de plus de 50 Mo dans l'arbre de référence.

---

## 5. L'historique Git (toutes les références)

| Mesure | Valeur |
|---|---|
| Objets | 35 729 (3 470 commits, 10 841 arbres, 21 418 blobs) |
| Pack (compressé, deltas de GitHub) | 1 034 250 948 octets = **986,3 Mio** |
| Blobs non compressés | 37,2 Gio |
| Chemins distincts | 2 580 (1 887 dans `main`) |
| Historique de `main` seul | 949,5 Mio |
| Objets absents de `main` (autres branches et PR) | 36,8 Mio |
| Clone superficiel de `main` (profondeur 1, comme les workflows) | 117,9 Mio |

Recoupements : `git verify-pack` donne les mêmes 35 765 entrées et les mêmes tailles (0 différence) ; `git-sizer`
(3,47 k commits, 21,4 k blobs, 37,2 Gio, plus gros blob 97,7 Mio, plus gros checkout 749 Mio) ; la somme par chemin
retombe exactement sur le total.

**Par état du chemin** : présent dans `main` 883,3 Mio ; absent de `main` mais présent sur une branche 88,0 Mio ;
supprimé partout (historique seul) 12,1 Mio.

**Les chemins les plus lourds de l'historique** (toutes versions, compressé) :

| Chemin | Versions | Historique (Mio) | Taille actuelle |
|---|---:|---:|---|
| `precalcul.json` | 188 | 180,9 | 6,3 Mio |
| `precalcul_leger.json` | 184 | 54,3 | 2,0 Mio |
| `data/gamma/journal.jsonl.gz` | 19 | 39,7 | 20,4 Mio |
| `data/journal_intelligence.json` | 212 | 27,5 | 42,4 Mio |
| `data/gamma/pronostics.json` | 56 | 23,4 | 15,4 Mio |
| `cache_equipes.json` | 180 | 22,1 | 3,1 Mio |
| `data/omega/journal.jsonl` | 63 | 21,1 | 20,7 Mio |
| `data/selection_intelligence.json` | 319 | 20,2 | 1,2 Mio |
| `journal.json` | 244 | 17,3 | 4,4 Mio |
| `historique_pronostics.json` (retiré de `main` le 14/12, encore sur 270 branches) | 193 | 15,3 | — |

Plus gros blob : une version de `data/gamma/journal.jsonl` de 97,7 Mio (26/11/2026), juste sous la limite de 100 Mo
de GitHub ; le fichier a ensuite été compressé en `.jsonl.gz`.

**Constat sur la compression** : `data/gamma/journal.jsonl.gz` fait 19 versions mais pèse 39,7 Mio dans l'historique,
car un fichier gzip réécrit ne se compresse pas par différence (chaque version est stockée presque entière). Le même
effet explique `data/archive_test/` : 14,2 Mio dans l'arbre, **142,2 Mio dans l'historique**, parce que chaque
`AAAA-MM-JJ.json.gz` est réécrit pendant plusieurs jours. Compresser dans Git un fichier qui change souvent coûte plus
cher dans l'historique que le laisser en texte.

**Par auteur** : bots des workflows 887,1 Mio (15 621 blobs) ; commits humains et agents 96,3 Mio (5 797 blobs).
Par message : « Mise à jour pipeline » 740,9 Mio, « Journal de rentabilité » 88,1 Mio, « Calibration P1 » 31,5 Mio.

**Croissance mensuelle** (blobs ajoutés, compressé) : août 1,9 Mio ; septembre 79,6 ; octobre 256,3 ; novembre
349,7 ; décembre (1ᵉʳ au 15) 295,8. 30 derniers jours : 514,7 Mio, 8 228 versions de fichiers.

**Branches** : 323 des 523 références n'ont aucun objet propre (tout est dans `main`). La plus lourde hors `main` est
`megapower-audit` (22,8 Mio), puis `moteur-dc-elo` (5,9 Mio). **Supprimer les branches fusionnées ne réduit presque
rien** : 36,8 Mio au total hors `main`, et les `refs/pull/*` restent de toute façon (§ 10).

---

## 6. Fichiers modifiés quotidiennement et croissance

`AUDIT_CROISSANCE_FICHIERS.json` reconstitue la taille jour par jour de chaque fichier de plus de 5 Mio. Un fichier non
modifié depuis plus de 3 jours est déclaré « figé » (pas de projection).

| Fichier | Taille | Pente 14 j | Cloudflare | Échéance projetée |
|---|---:|---:|---|---|
| `data/journal_memoire.json` | 20,8 Mio | +137 Kio/j | publié | **25 Mio vers le 16/01/2027** |
| `data/calibration_p1/page_p1.json` | 13,5 Mio | +343 Kio/j | publié | **25 Mio vers le 19/01/2027** |
| `archive/2026-12.json` (fichier du mois) | 11,6 Mio au 13/12 | +756 Kio/j | publié | près de 25 Mio au 31/12 (octobre a fini à 22,0 Mio, novembre à 20,6 Mio) |
| `data/journal_intelligence.json` | 42,4 Mio | oscille entre 17 et 68,5 Mio | exclu | a dépassé 71,8 Mo (alerte GitHub 50 Mo) ; 100 Mo vers le 13/02/2027 si la tendance continue |
| `data/europe_gamma/journal.jsonl` | 17,7 Mio | +654 Kio/j | exclu | 100 Mo vers le 16/04/2027 |
| `data/gamma/pronostics.json` | 15,4 Mio | — | publié | a atteint 23,6 Mio dans les 30 derniers jours |

Journaux des moteurs retirés le 07/12 (Gamma, Omega, alpha, Megapower) : figés depuis 8,5 jours ; DC, V, V2R : figés
depuis 35 jours. Ils ne grossissent plus mais restent dans l'arbre.

Une fois un fichier publié sur Cloudflare au-delà de 25 Mio, **toute la publication de secours échoue** (c'est ce
qui est arrivé le 09/11 avec `data/gamma/journal.jsonl`, d'après le commentaire de `.assetsignore`). Les deux
premières échéances tombent avant la fin prévue du chantier (J33–J34).

---

## 7. Dépendances : qui lit et qui écrit chaque donnée

### Méthode

Analyse statique de tout le code de l'arbre de référence (576 modules Python, 48 pages HTML et leurs scripts, 18
workflows) :

- Python : arbre syntaxique, propagation des constantes (`os.path.join`, `Path /`, `__file__`, f-strings, constantes
  importées, petites fonctions qui renvoient un chemin), action déduite (`open` et son mode, `read_text`/`write_text`,
  `gzip.open`, `json.load`/`dump`…) ; motifs (`*`, dates) reliés aux fichiers existants ;
- JavaScript et HTML : chaînes littérales et adresses `fetch`, scripts chargés par chaque page ;
- workflows : scripts lancés, modules, `git add`, filtres de chemins, `fetch-depth` ;
- graphe des imports : un moteur « atteint » les fichiers lus par tous les modules qu'il importe.

**Résultat** : 1 148 fichiers de données (674,1 Mio), **1 090 reliés à du code** (33 002 relations, chacune avec son
fichier et sa ligne), 58 sans référence détectée (12,8 Mio : captures d'écran, rapports `.txt`, empreintes `.sha256`,
paramètres d'études anciennes). 71 motifs de chemin n'ont pas pu être résolus ; ils sont listés.

**Limites** : une analyse statique ne voit pas les chemins construits à l'exécution (variables d'environnement,
arguments de ligne de commande, boucles sur des noms). Ces cas sont marqués « action indéterminée » avec leur fichier
source : par exemple `journal/journal_runner.py` écrit `data/journal_intelligence.json`, `journal_memoire.json` et
`journal_validation.json` dans une boucle — la relation est enregistrée, l'action n'est pas qualifiée. La liste des
fichiers lus par un moteur est une **borne haute** (tout ce que ses modules peuvent atteindre). Avant tout
déplacement, le lot doit être vérifié **à l'exécution** (Phase 6 : comparer les sorties).

### Les exemples de la feuille de route, vérifiés

| Donnée | Lecteurs réels (hors tests) | Écrivains |
|---|---|---|
| `data/bloc_saisons/bloc_2526_2627.json.gz` | `moteur_dc/donnees.py`, `moteur_omega/donnees.py`, `moteur_omega_v3/donnees.py`, `matrice_scenarios/bloc_saisons.py`, `alpha_serie/robustesse.py`, `verif_etude.py`, `verif_regle_buts.py`, `verif_regle_plus25.py` (8 modules, 5 workflows) | `matrice_scenarios/bloc_saisons.py` |
| `data/archive_test/*.json.gz` (82 fichiers) | **32 modules** : Analyse Verdict (`verif_pronostic.py`, `verif_matrice.py`, `verif_regles.py`), Pat sélection, Sigma, Sigma Europe, Élites, `tickets_note.py`, DC, Omega, Gamma, Megapower, alpha, V, V2R, selector, P1… (9 workflows) | `journal_indice.py`, `v2_indice.py` |
| Snapshots Football-Data (`data/football_data/`, 299 fichiers, 25,9 Mio) | 13 modules, dont `assemblage_equipes.py`, `pat_selection/matrice.py`, `corners_cartons.py`, `p1_source_med.py`, `journal/journal_n1.py` (11 workflows) | `collecte_football_data.py`, `archive_football_data.py` |
| `data/pat_selection/base_historique.csv.gz` | `pat_selection/matrice.py` seul (3 workflows) | `pat_selection/matrice.py` |
| `historique_pronostics/AAAA-MM.json` | `historique_mensuel.py` seul (passerelle respectée ; 13 modules l'importent ; 7 workflows) | `historique_mensuel.py` |

### Pages du site (données chargées par le navigateur à chaque visite)

| Page | Données | Mio par visite |
|---|---|---:|
| `journal.html` | `data/journal_intelligence.json`, `journal.json` | **46,9** |
| `selector.html` | 21 fichiers : `data/selector/` (journal, classements, bilan, modèle), bilans d'autres moteurs, `data/derniers_onglets.json` | 5,9 |
| `pronostics_verif.html` | `page_verif.json`, `data/renseignements/fotmob/page.json` | 4,7 |
| `pronostics_pat.html` | 3 fichiers `pronostics.json` | 2,9 |
| `panier.html` | `precalcul_leger.json` | 2,0 |
| `pronostics_europe.html` | Europe-Gamma, Sigma Europe | 1,8 |
| `systeme.html` | `etat_systeme.json`, `controle_saisons.json`, `data/controles/football_data.json` | 1,3 |
| `pronostics_sigma.html` | `data/sigma/pronostics.json` | 1,1 |
| `pronostics_v3.html` | 3 fichiers | 0,9 |

Les en-têtes anti-cache (`no-store` dans `netlify.toml` et `_headers`) font retélécharger ces volumes à chaque visite :
**46,9 Mio pour une ouverture de la page Journal**, y compris sur iPhone. Ce n'est pas un problème de stockage Git,
mais c'est un coût de bande passante à garder en tête pour la couche de données.

**Lecture directe depuis GitHub** : `archetype_verif.js` (ligne 7) lit
`https://raw.githubusercontent.com/Patzaza81/archetype-foot/main/data/renseignements/fotmob/page.json`. Cette page
dépend donc du dépôt GitHub lui-même, de sa branche `main` et de ce chemin exact, pas du site déployé.

### Moteurs et modules clés (fichiers de données atteignables, borne haute)

| Moteur ou module | Fichiers | Mio |
|---|---:|---:|
| Analyse Verdict (`verif_pronostic.py`) | 169 | 108,1 |
| Pat sélection | 326 | 139,3 |
| Élites | 282 | 126,4 |
| Sigma / Sigma Europe | 173 / 174 | 112,4 / 116,6 |
| Tickets de la note / accueil | 171 / 179 | 108,2 / 108,2 |
| Megapower (retiré du site) | 189 | 203,2 |
| DC / Omega / Gamma (`moteur_omega_v3`) | 87 / 89 / 89 | 27,6 / 36,7 / 54,7 |
| alpha (`alpha_serie`) | 96 | 35,0 |
| Europe-Gamma | 3 | 26,1 |
| `run_pipeline.py` / `precalcul.py` | 8 / 20 | 55,2 / 60,8 |
| `calculs.py`, `scraper_details.py` | 0 | 0 |
| `contrat_moteur.py` | 1 | 1,5 |

### Constats sur les accès

- **`contrat_moteur.py` n'est pas une passerelle.** C'est un contrôle de format de `data/assemblage/equipes.json` et
  `data/correspondances/equipes.json`, lancé par `journal.yml` (`contrat_moteur.py --verifier`) et importé par un seul
  module hors tests (`archive_donnees_test.py`). L'analyse trouve 5 autres lecteurs directs de
  `data/assemblage/equipes.json` (`moteur_dc/donnees.py`, `moteur_omega_v3/donnees.py`, `p1_source_med.py`,
  `controle_assemblage.py`, `audit_identites.py`) ; une recherche textuelle trouve ce chemin dans 26 fichiers Python
  hors tests (dont l'écrivain `assemblage_equipes.py`, `moteur_omega/donnees.py`, `megapower/donnees.py`,
  `verif_pronostic.py`, `pat_selection/matrice.py`, `alpha_serie/*` et 5 scripts de `docs/`), à confirmer à
  l'exécution. Au total, **90 modules hors tests lisent des données directement et 63 en écrivent**.
- **`historique_mensuel.py` est la seule passerelle réelle** (historique des pronostics), comme l'exige
  `docs/CLAUDE_DATA.md`.
- **Tous les workflows font un checkout superficiel** (`fetch-depth: 1`), sauf un job de `selector.yml`
  (`fetch-depth: 0`). Le poids de l'historique ne ralentit donc pas les workflows ; c'est le poids de l'arbre
  (117,9 Mio compressés à télécharger, 680,7 Mio sur disque) qui compte.
- **`pipeline.yml` fait `git add -A`** (tout le dépôt) et `journal.yml` `git add -A data journal.json
  etat_systeme.json controle_saisons.json`. Avec un `.gitignore` minimal (`__pycache__/`, `*.py[cod]`,
  `.pytest_cache/`), **tout fichier créé par un script est commité et publié**. Le pipeline peut aussi être déclenché
  à la demande depuis le site (fonction Netlify `netlify/functions/trigger.js` → `pipeline.yml` sur `main`).
- Les workflows partagent un groupe de concurrence (`pipeline-archetype-foot`) qui sérialise les publications.

---

## 8. Règles d'exclusion et de publication

| Fichier | Contenu | Constat |
|---|---|---|
| `.gitignore` | `__pycache__/`, `*.py[cod]`, `.pytest_cache/` | Rien n'empêche un fichier généré d'entrer dans Git (avec `git add -A`). |
| `.assetsignore` | exclusions Cloudflare (voir § 4) | Cohérent ; `*.jsonl` exclu de Cloudflare mais pas de Netlify. **La PR #235 modifie ce fichier** (ajout de `docs`, `etudes`, `*.py`, `requirements.txt`, `.gitignore`) : zone de conflit avec ce chantier. |
| `wrangler.jsonc` | `assets.directory = "."` | Aucun Worker, aucune liaison R2, aucune route d'API. |
| `netlify.toml` | `publish = "."`, aucun build, en-têtes anti-cache | Tout l'arbre est public, archives et journaux compris. |
| `_headers` | mêmes en-têtes anti-cache pour Cloudflare | — |

---

## 9. Classement des fichiers

Règles écrites dans `classement.py`, appliquées dans l'ordre (la première qui s'applique décide), avec leurs motifs
pour chaque fichier. Résultat détaillé : `AUDIT_CLASSEMENT.json` ; lecture : `LISTE_CLASSEE_FICHIERS.md`.

| Décision | Fichiers | Arbre (Mio) | Historique (Mio) |
|---|---:|---:|---:|
| **Ne jamais toucher** | 785 | 8,4 | 4,7 |
| **Conserver dans Git** | 137 | 8,0 | 14,2 |
| **Externaliser** (lots 1 à 7) | 965 (+223 chemins supprimés) | 664,3 | 956,5 |
| Historique seul (code supprimé de `main`) | 470 chemins | 0 | 8,1 |

- **Ne jamais toucher** : composants protégés de la feuille de route (`calculs.py`, `run_pipeline.py`,
  `scraper_details.py`, `contrat_moteur.py`, paquets des moteurs DC, Omega, alpha, Gamma, Analyse Verdict…), tout le
  code, les pages, les workflows, la configuration, les paramètres et seuils, les deux fichiers du contrat moteur.
  Tous les composants protégés sont présents dans l'arbre.
- **Conserver dans Git** : petites données (moins de 100 Kio), données lues par les tests sans être lourdes dans
  l'historique, catalogues et paramètres.
- **Externaliser** : par lot, dans l'ordre de la Phase 4 de la feuille de route.

| Lot | Famille | Fichiers (arbre) | Arbre (Mio) | Historique (Mio, avec chemins supprimés) | Gain mesuré du pack | Risque |
|---|---|---:|---:|---:|---:|---|
| 1 | Études, recherches, aperçus, diagnostics terminés | 138 (+62 supprimés) | 26,1 | 65,4 | 65,9 Mio (6,7 %) | faible pour 120, élevé pour 15 (lus par des moteurs actifs) |
| 2 | Archives européennes et internationales | 201 | 14,2 | 1,7 | 2,3 Mio (0,2 %) | moyen (137 lus par du code de workflow) |
| 3 | Snapshots bruts et inventaire Football-Data | 228 (+14) | 29,1 | 7,3 | 7,9 Mio (0,8 %) | élevé (221 : relus par la construction des blocs et Pat sélection) |
| 4 | Blocs de saisons, bases historiques, calibrations | 22 | 23,0 | 19,2 | 19,8 Mio (2,0 %) | élevé (20) |
| 5 | Archive de test (pré-match), indices, versions retirées | 166 | 21,7 | 147,8 | 148,4 Mio (15,0 %) | élevé (83) / moyen (82) |
| 6 | Journaux gelés, historiques de pronostics, sorties des moteurs | 181 (+139) | 472,1 | 318,4 | 319,3 Mio (32,4 %) | élevé (140) |
| 7 | Données consommées par le site, artefacts du pipeline à la racine | 29 (+8) | 78,2 | 396,6 | 401,6 Mio (40,7 %) | élevé (28) |

Le risque est « élevé » si le fichier est lu par une page du site, appartient au contrat moteur ou est lu par un moteur
qu'un workflow planifié atteint ; « moyen » s'il est lu par du code atteint par un workflow ; « faible » s'il n'est lu
que par des tests, des études ou par rien.

---

## 10. Gains mesurés : arbre courant contre historique

Simulation sur des **copies jetables** du miroir (dépôt distant retiré, références remises au relevé) :
`git filter-repo --invert-paths` sur les chemins du lot, expiration du reflog, `gc --prune=now`, `repack -a -d`, puis
mesure du pack, du clone superficiel de `main` et de l'arbre de `main`.

| Scénario | Chemins retirés | Pack (Mio) | Gain (Mio) | Gain | Clone superficiel (Mio) | Arbre de `main` (Mio) |
|---|---:|---:|---:|---:|---:|---:|
| Référence | 0 | 986,3 | — | — | 117,9 | 680,7 |
| Artefacts régénérés seulement | 77 | 505,3 | 481,0 | 48,8 % | 104,4 | 525,6 |
| Lot 1 | 200 | 920,4 | 65,9 | 6,7 % | 106,7 | 654,6 |
| Lot 2 | 201 | 984,0 | 2,3 | 0,2 % | 116,2 | 666,5 |
| Lot 3 | 242 | 978,4 | 7,9 | 0,8 % | 112,1 | 651,7 |
| Lot 4 | 22 | 966,5 | 19,8 | 2,0 % | 111,1 | 657,8 |
| Lot 5 | 166 | 837,9 | 148,4 | 15,0 % | 100,7 | 659,0 |
| Lot 6 | 320 | 667,0 | 319,3 | 32,4 % | 51,7 | 208,6 |
| Lot 7 | 37 | 584,7 | 401,6 | 40,7 % | 112,8 | 602,5 |
| Lots 1 à 7 | 1 188 | **29,7** | **956,6** | **97,0 %** | **3,4** | 16,4 |

L'estimation tirée de l'inventaire (somme des tailles compressées par chemin) tombe à moins de 1,3 % de la mesure pour
chaque lot : les deux méthodes se confirment. Les chemins de code supprimés de `main` restent après « lots 1 à 7 »
(8,1 Mio).

**Ce qu'il faut en retenir** :

1. **Arbre courant** : sortir les lots 6 et 7 de l'arbre suffit à faire passer `main` de 680,7 à environ 130 Mio ;
   tous les lots, à 16,4 Mio. Sans réécriture d'historique, cela allège les checkouts, les déploiements Netlify et
   Cloudflare, mais **pas** la taille du dépôt.
2. **Historique** : le gain réel ne s'obtient qu'avec une réécriture (Phase 7 B). Il est **important et mesuré**
   (97 %), ce qui répond à la condition de la feuille de route (« le résultat devra être mesuré, pas supposé »).
3. **Réserve majeure sur la réécriture** : GitHub conserve les références `refs/pull/*` (230 têtes et 17 fusions de
   PR au relevé), que le propriétaire ne peut pas supprimer. Après un `filter-repo` poussé en force, les anciens objets
   restent joignables par ces références : **la taille du dépôt sur GitHub ne baisse qu'après une intervention du
   support de GitHub** (suppression des références de PR et nettoyage côté serveur). La réécriture change aussi tous
   les SHA : clones, PR ouvertes (dont #235), branches et tout lien vers un commit deviennent obsolètes.
4. **Sans arrêter la croissance, le gain se reperd** : au rythme des 30 derniers jours (514,7 Mio), un historique
   ramené à 29,7 Mio redépasserait 500 Mio en un mois si les workflows continuaient à commiter les artefacts.

---

## 11. Écarts entre la feuille de route et l'existant

| La feuille de route suppose | L'existant |
|---|---|
| Une architecture Cloudflare (R2, Worker) à faire évoluer ; « Site Cloudflare : pages et API » | Cloudflare n'est qu'un hébergement **statique de secours** ; **Netlify est l'hébergement principal** (avec une fonction `trigger.js` et Supabase pour le panier). Aucun R2, aucun Worker, aucune API Cloudflare. Il faut décider où vivra la route de données (Netlify, Worker, ou les deux) avant la Phase 2. |
| `contrat_moteur.py` reste « la porte d'entrée des données moteur » | C'est un contrôle de format, pas une passerelle : DC et Gamma lisent `data/assemblage/equipes.json` sans lui, et 90 modules hors tests lisent des données directement. Une couche d'accès « transparente pour les moteurs » ne peut pas passer par `contrat_moteur.py` sans modifier les moteurs. La voie la moins invasive est de **remettre les fichiers à leurs chemins historiques avant l'exécution** (matérialisation vérifiée), ce qui ne change aucun moteur. |
| Le poids vient des archives historiques volumineuses | Il vient d'abord des **artefacts réécrits à chaque passage** (48,8 % de l'historique pour 77 fichiers) et des journaux. Les archives figées (Football-Data, blocs, Europe) pèsent peu dans l'historique (lots 2 à 4 : 30 Mio). |
| Phase 5 (workflows) après la migration des archives | La Phase 5 est **le levier principal** et la seule qui arrête la croissance (environ 300 Mio par mois). La préparer en parallèle des Phases 2 à 4 serait plus efficace. |
| Bucket non exposé au public | Les mêmes données sont **déjà publiques** sur Netlify. Les sortir du site réduirait l'exposition, mais les pages qui les chargent (§ 7) doivent garder la même adresse. |
| Compresser les archives | Dans Git, un fichier compressé qui change chaque jour coûte **plus** cher (pas de différence entre versions : `archive_test` 14,2 Mio dans l'arbre, 142,2 Mio d'historique). La compression n'a d'intérêt qu'une fois hors de Git. |
| Phase 6 : « Application mobile 414 px », « Site Cloudflare » | `archetype_verif.js` lit `raw.githubusercontent.com/.../main/...` : cette page dépend de GitHub lui-même ; elle doit être ajoutée aux tests de la Phase 6. |
| Seuil de 10 Go de GitHub | Le dépôt fait environ 1 Go, mais le plus gros blob a atteint 97,7 Mio (limite de refus : 100 Mo) et plusieurs fichiers approchent la limite de 25 Mio de Cloudflare **avant la fin prévue du chantier** (§ 6). |

---

## 12. Risques de l'externalisation, cache et secours

**Risques identifiés**

1. **Lecture par chemin** : 90 modules ouvrent des chemins du dépôt. Tout fichier absent au moment du calcul casse un
   moteur ou, pire, le fait tourner sur des données partielles (par exemple un `glob` sur `data/archive_test/` qui
   trouve moins de fichiers ne lève aucune erreur).
2. **Journaux gelés = preuves** : les bilans réels (`docs/CLAUDE.md`, règle du 29/10/2026) ne valent que sur les
   journaux écrits avant le coup d'envoi, en ajout seul. Une copie externe doit garder l'ordre, le contenu à l'octet
   près et l'impossibilité d'écraser ; la vérification par SHA-256 doit couvrir l'état du journal à une date donnée.
3. **Écritures concurrentes** : aujourd'hui, le groupe de concurrence des workflows sérialise les commits. Une
   publication vers un stockage objet perd cette protection si elle n'est pas reproduite (verrou ou versions
   distinctes).
4. **Pages du site** : 15 pages chargent des données par adresse relative ; la page Analyse Verdict charge en plus
   `raw.githubusercontent.com`. Changer d'adresse ou d'origine (CORS) casse les pages.
5. **Archive de test (lot 5)** : lue par 32 modules et soumise aux règles anti-fuite (`docs/CLAUDE_ARCHIVE.md`) ; un
   fichier du jour réécrit plusieurs fois doit être repris dans sa version finale.
6. **Réécriture de l'historique** : § 10, point 3.
7. **Sauvegarde** : aujourd'hui, la seule copie des journaux est le dépôt Git (GitHub et ses clones). Aucune
   externalisation ne doit précéder une sauvegarde indépendante vérifiée.
8. **PR #235** : modifie `.assetsignore` et ajoute un workflow ; à traiter séparément, comme le demande la feuille de
   route.

**Besoins de cache et de secours** (propositions, rien n'est mis en place)

- **Manifeste dans Git** : pour chaque objet externalisé, chemin historique, taille, SHA-256, version ; c'est lui qui
  rend la couche de données vérifiable et le retour arrière possible.
- **Matérialisation avant exécution** : chaque workflow télécharge les objets nécessaires à leurs chemins historiques,
  vérifie taille et SHA-256, et **refuse de lancer le calcul** si un objet manque ou diffère (pas de données, pas de
  calcul) ; aucun moteur n'est modifié.
- **Cache des workflows** (par exemple `actions/cache` indexé par l'empreinte du manifeste) pour les archives figées
  des lots 2 à 4, qui ne changent jamais.
- **Pages** : servir les données sous la même adresse (réécriture côté hébergeur vers le stockage ou une route de
  données), en gardant la même origine.
- **Secours** : sauvegarde complète avant toute opération (un `git bundle` du miroir pèse environ 986 Mio ; le
  miroir de l'audit n'a pas été conservé ni publié), deuxième copie des archives chez un autre fournisseur, restauration
  testée.

---

## 13. Proposition de migration par lots

Ordre conseillé (aucune action engagée ; chaque étape attend la validation de Patrick) :

| Étape | Contenu | Dépend de | Risque principal | Gain attendu |
|---|---|---|---|---|
| 0 | Sauvegarde indépendante complète (bundle de toutes les références + archives), restauration testée | — | aucun | sécurité |
| 0 bis | Désamorcer les limites proches : choisir pour `journal_memoire.json`, `page_p1.json` et les fichiers mensuels de `archive/` (exclusion Cloudflare ou découpage) — décision de Patrick, hors de ce chantier si elle touche une règle métier | — | page de secours incomplète | évite l'arrêt de la publication Cloudflare (janvier 2027) |
| 1 | Entrepôt (Phase 2) + manifeste + matérialisation vérifiée (Phase 3), testés sur le **lot 1** (études terminées, risque faible) | 0 | faible : 15 fichiers du lot sont lus par des moteurs actifs, à garder en dernier | 65,9 Mio d'historique, 26,1 Mio d'arbre |
| 2 | Lots 2, 3, 4 (archives figées : Europe, Football-Data, blocs) avec cache | 1 | élevé pour les lots 3 et 4 : relus par la construction des blocs, Pat sélection, DC, Omega | 30 Mio d'historique, 66 Mio d'arbre |
| 3 | **Phase 5 en parallèle** : les workflows cessent de commiter les artefacts régénérés et les journaux ; publication versionnée avec verrou ; pages servies sous les mêmes adresses | 1 | élevé : touche `pipeline.yml` (`git add -A`) et le service des pages | arrête la croissance (environ 300 Mio par mois) |
| 4 | Lot 5 (archive de test) | 1, 3 | élevé : 32 lecteurs, anti-fuite | 148,4 Mio |
| 5 | Lot 6 (journaux gelés, historiques), en commençant par les moteurs retirés (journaux figés) | 1, 3 | élevé : preuves des bilans réels | 319,3 Mio |
| 6 | Lot 7 (données des pages et artefacts de la racine) | 3 | élevé : pages et pipeline | 401,6 Mio |
| 7 | Phase 6 : fonctionnement en parallèle, sorties identiques | 2 à 6 | blocage à la première différence | — |
| 8 | Phase 7 : retrait de l'arbre, puis réécriture de l'historique **seulement** avec sauvegarde, fenêtre de maintenance et demande au support de GitHub | 7 | élevé : SHA, PR, clones | jusqu'à 956,6 Mio (97 %) |

---

## 14. Tests et preuves

**Contrôles de cohérence** (`verifier_audit.py` → `AUDIT_VERIFICATIONS.json`) : liste des fichiers = `git ls-tree`
du SHA de référence ; SHA-256 recalculés sur le disque identiques pour les 1 887 fichiers ; `git hash-object`
identique aux blobs ; totaux par famille, dossier et extension = total général ; publication Cloudflare identique par
deux calculs ; sommes de l'historique par chemin, état, famille et mois = total ; pack ≈ somme des objets ; arbre
mesuré par la simulation = inventaire ; chaque référence de code pointe vers un fichier et une ligne existants ;
classement exhaustif (chaque fichier, une décision) ; composants protégés présents ; **aucun fichier hors
`audit_stockage/` ne diffère du SHA de référence**. Le résultat de la dernière exécution est dans le fichier.

**Tests existants** (`RESULTATS_TESTS.json`), sans modifier les données, avec les dépendances de `pipeline.yml` :

| Test | SHA de référence | Branche de l'audit |
|---|---|---|
| `python -m moteur_v2_6_10 --autotest` | TOUS LES TESTS PASSENT | TOUS LES TESTS PASSENT |
| `python pont_moteur.py --autotest` | TOUS LES TESTS PASSENT | TOUS LES TESTS PASSENT |
| `pytest -m "not donnees_du_jour"` | 4 283 réussis, 1 ignoré, 0 échec | 4 291 réussis, 1 ignoré, 0 échec |
| `pytest -m donnees_du_jour` | 3 réussis | 3 réussis |
| `git status` après les tests | 0 ligne | seulement les fichiers de `audit_stockage/` |

Les 8 tests de plus sur la branche sont ceux de `tests/test_integrite_du_depot.py` qui vérifient que chaque fichier
Python du dépôt compile : ils s'appliquent aussi aux scripts de l'audit (liste des tests collectés comparée ligne à
ligne, aucune autre différence). Le dernier script écrit (`liste_classee.py`) a été vérifié à part : 9 réussis.

**Relancer l'audit** (depuis la racine du dépôt, Python 3.12) :

```bash
git clone --mirror https://github.com/Patzaza81/archetype-foot.git /tmp/miroir.git
```

```bash
AUDIT_GIT_DIR=/tmp/miroir.git python audit_stockage/audit_git.py
```

puis `audit_arbre.py`, `audit_dependances.py`, `classement.py`, `mesure_croissance.py`, `liste_classee.py`,
`simulation_allegement.py` (avec `AUDIT_TMP` pour les copies jetables) et `verifier_audit.py`. Les commandes exactes,
les versions des outils et les durées sont dans `JOURNAL_COMMANDES.md`.

---

## 15. Limites de l'audit

- L'analyse des dépendances est statique (§ 7) : borne haute pour les moteurs, quelques actions indéterminées,
  71 motifs non résolus listés. Elle ne remplace pas la comparaison des sorties de la Phase 6.
- Les tailles d'historique sont celles du pack servi par GitHub au clonage ; le stockage interne de GitHub peut
  différer légèrement (l'API annonce 969,7 Mio).
- Les projections de croissance sont linéaires sur 14 jours ; elles indiquent un ordre de grandeur, pas une date
  certaine.
- Les références sont celles du relevé de 16:07 UTC ; les commits de `main` arrivés depuis ne sont pas comptés.
- Aucune mesure de fréquentation du site n'était disponible : le coût de bande passante des pages (§ 7) n'est pas
  chiffré.
- Le dossier `audit_stockage/` lui-même pèse 16,1 Mio non compressés (environ 1 Mio compressé), surtout
  `AUDIT_DEPENDANCES_DONNEES.json` (10,6 Mio, une ligne par référence de code). La PR est un rapport : elle n'est pas
  destinée à être fusionnée ; si elle l'était, ces fichiers seraient publiés par Netlify comme le reste du dépôt.
