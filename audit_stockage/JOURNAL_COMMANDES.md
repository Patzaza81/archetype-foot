# Journal des commandes — Mission 1 (audit de stockage, lecture seule)

Session du 15/12/2026, environnement Linux éphémère (Python 3.12.3 pour les scripts et les tests, git 2.x,
git-sizer 1.5.0, git-filter-repo a40bce548d2c). Aucune commande n'a écrit sur `main`, aucun déploiement n'a été
déclenché, aucune archive n'a été envoyée sur un stockage externe, aucun historique distant n'a été réécrit.

## 1. Gel de l'état de référence

```bash
gh api repos/Patzaza81/archetype-foot          # taille annoncée par GitHub : 993 020 Ko ; 276 branches
git clone --depth 1 https://github.com/Patzaza81/archetype-foot      # HEAD = 913aa04ef58aa087d37bbe2912b5ee8dbde0c42c
git config remote.origin.fetch '+refs/heads/*:refs/remotes/origin/*'
git fetch --depth=2147483647 --no-tags origin                         # historique complet des 276 branches
git fetch --no-tags origin '+refs/pull/*/head:refs/remotes/pr/*'       # 230 têtes de PR : aucun objet nouveau
git fetch --no-tags origin '+refs/pull/*/merge:refs/remotes/prmerge/*' # 17 fusions de PR calculées par GitHub
git checkout -b audit/stockage-mission-1 913aa04ef58aa087d37bbe2912b5ee8dbde0c42c
git for-each-ref refs/remotes/ > audit_stockage/REFERENCES_RELEVEES.tsv   # 523 références figées (SHA)
```

`main` a avancé pendant l'audit (`e064e4f`, puis `2df05d7`, commits « Mise à jour pipeline » des workflows) :
tous les chiffres de l'arbre portent sur `913aa04`, ceux de l'historique sur les 523 SHA relevés.

## 2. Base d'objets pour l'historique

Le clone de travail, d'abord superficiel puis approfondi, contient deux packs (certains objets y sont en double).
Pour mesurer exactement ce que GitHub sert, un clone miroir à pack unique a été fait hors du dépôt :

```bash
git clone --mirror https://github.com/Patzaza81/archetype-foot <scratchpad>/mirror.git   # 1 pack, 988,06 Mio
```

## 3. Outils de la feuille de route

```bash
git-sizer --verbose --no-progress         # 3,47 k commits, 21,4 k blobs, 37,2 Gio de blobs non compressés, plus gros blob 97,7 Mio
git count-objects -vH                     # 35 765 objets, 988,06 Mio (miroir)
git rev-list --objects --all              # (via audit_git.py, sur les SHA relevés)
git cat-file --batch-all-objects --batch-check='%(objectname) %(objecttype) %(objectsize) %(objectsize:disk)'
git log --all --raw -m --root --no-renames --no-abbrev   # chaque version de chaque chemin, fusions comprises
```

Contrôle croisé effectué : `git verify-pack -v` sur le pack du miroir (« ok », 2 min 35 s) donne, pour les 35 765 objets,
exactement la même taille dans le pack que `%(objectsize:disk)` (comparaison ligne à ligne : 0 différence). Les
scripts utilisent donc `%(objectsize:disk)`. Chaînes de deltas : 50 au plus.

## 4. Scripts de l'audit (tous dans `audit_stockage/`, relançables)

| Ordre | Commande | Produit | Durée |
|---|---|---|---|
| 1 | `python audit_stockage/audit_arbre.py` | `AUDIT_STOCKAGE_INITIAL.json` | ≈ 18 s |
| 2 | `AUDIT_GIT_DIR=<miroir> python audit_stockage/audit_git.py` | `AUDIT_OBJETS_GIT.json` | ≈ 25 s |
| 3 | `python audit_stockage/audit_dependances.py` | `AUDIT_DEPENDANCES_DONNEES.json` | ≈ 15 s |
| 4 | `python audit_stockage/classement.py` | `AUDIT_CLASSEMENT.json` | ≈ 2 s |
| 5 | `python audit_stockage/mesure_croissance.py` | `AUDIT_CROISSANCE_FICHIERS.json` | ≈ 10 s |
| 6 | `AUDIT_GIT_DIR=<miroir> python audit_stockage/simulation_allegement.py` | `AUDIT_SIMULATION_ALLEGEMENT.json` | ≈ 40 s à 3 min par scénario |
| 7 | `python audit_stockage/liste_classee.py` | `LISTE_CLASSEE_FICHIERS.md` | < 1 s |
| 8 | `python audit_stockage/verifier_audit.py` | `AUDIT_VERIFICATIONS.json` | ≈ 10 s |

Dépendances des scripts : bibliothèque standard, `pyyaml` (lecture des workflows), `pathspec` (second calcul des
exclusions Cloudflare), `git-filter-repo` (simulation seulement).

La simulation (6) travaille sur des copies jetables du miroir, sans aucun remote (supprimés avant toute opération),
effacées après mesure : elle ne peut rien pousser.

## 5. Tests existants (SHA de référence, sans modifier les données)

Exécutés dans un worktree détaché à `913aa04`, séparé de la copie auditée, Python 3.12.3, mêmes dépendances que
`pipeline.yml` (`requests beautifulsoup4 pandas numpy scipy lxml playwright pytest`) :

```bash
python -m moteur_v2_6_10 --autotest      # TOUS LES TESTS PASSENT
python pont_moteur.py --autotest         # TOUS LES TESTS PASSENT
python -m pytest tests -q -p no:cacheprovider -m "not donnees_du_jour"   # 4283 passed, 1 skipped, 3 deselected (372,8 s)
python -m pytest tests -q -p no:cacheprovider -m donnees_du_jour         # 3 passed, 4284 deselected (16,2 s)
git status --porcelain --untracked-files=all                             # 0 ligne : les tests n'ont rien modifié
```

Les mêmes commandes ont été relancées sur la branche `audit/stockage-mission-1`, avec le dossier `audit_stockage/`
présent (16:41 à 16:47 UTC) : autotests « TOUS LES TESTS PASSENT » ; `4291 passed, 1 skipped, 3 deselected` (347,5 s) ;
`3 passed` ; `git status` = seulement les fichiers de `audit_stockage/`. Les 8 tests de plus sont ceux de
`tests/test_integrite_du_depot.py::test_tout_fichier_python_compile` appliqués aux scripts de l'audit (listes de tests
collectés comparées par `pytest --collect-only` et `diff` : aucune autre différence). Détail : `RESULTATS_TESTS.json`.
