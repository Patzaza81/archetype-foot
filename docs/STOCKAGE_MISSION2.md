# Stockage — mission 2 : sécurisation et arrêt de la croissance Git

Date : 15/12/2026. Base : `main` = `2df05d708cc1ce3ed5455add611dbff87fcd6311`. Branche : `securisation/mission2-croissance-git`.
**Rien n'est fusionné ni déployé** : `netlify.toml`, `wrangler.jsonc` et `.assetsignore` sont inchangés.
Aucun moteur, seuil, calibration ni fichier de données n'est modifié (§6).

Documents détaillés :
- `publication_site/` : publication Netlify limitée ;
- `croissance_git/CROISSANCE_GIT.md` : fichiers régénérés, publication ciblée, verrous ;
- `stockage_r2/CONCEPTION_R2.md` : préparation R2 ;
- `sauvegarde/verifier_sauvegarde.sh` : sauvegarde miroir et restauration.

## Avant / après

| Mesure | Avant | Après cette PR | Commentaire |
|---|---|---|---|
| Fichiers publiés par Netlify | 1 887 (681,0 Mio, tout le dépôt) | 94 (63,6 Mio), **−90,7 %** | seulement quand la config proposée sera appliquée (décision de Patrick) |
| Routes, pages, JSON du site | 18 pages | 18 pages, 0 régression sur 36 visites | bureau et 414 px |
| Passages annulés du groupe commun | 24 en 30 jours | 0 attendu (file FIFO) | essai réel sur GitHub, §3 |
| `git add` aveugles (pipeline, journal) | 3 | 0 (helper en observation, même ajout) | filet `\|\| git add ...` |
| Croissance Git | 15,9 Mio par jour | inchangée aujourd'hui | gain sans lecteur prouvé : `page_p1.json` 0,8 Mio par jour, sur décision ; le reste passe par R2 |

## 1. Sécurisation

- **PR #236 non fusionnée** : ouverte, brouillon, `merged=false`. Erratum poussé sur sa branche (commit `29c37381`).
- **Plus gros blob vérifié en octets** : `data/gamma/journal.jsonl`, blob `cbd4d278`, **102 412 158 octets**. C'est au-dessus de
  100 MB décimaux, mais en dessous de la limite GitHub de 100 Mio (104 857 600 octets), de 2 445 442 octets.
- **Les 4 JSON de l'audit** : 5 155 168 octets en tout (158 989 lignes, 549 Ko compressés) :
  - DEPENDANCES 1 494 067 octets ;
  - OBJETS_GIT 283 073 octets ;
  - STOCKAGE_INITIAL 2 396 787 octets ;
  - PLAN 981 241 octets.

  Ils sont régénérables par `audit_stockage.py` et copiés hors de Git avec leurs SHA-256. Recommandation : ne fusionner que
  le rapport et le script.
- **`main` depuis l'audit** : deux commits de robots, données seulement (`e064e4f7` Selector, `2df05d70` Journal).
- **Sauvegarde miroir complète** (`git clone --mirror`) : 529 références (278 branches et 251 références de PR, aucune étiquette).
  - `git fsck --full --strict` : 0 erreur.
  - Références identiques à `git ls-remote` de GitHub.
  - Bundle unique : `archetype-foot-20261215T170922Z.bundle`, 1 037 300 896 octets,
    SHA-256 `4df6eb183ae07b4e199e59dc41722158cc67aa569d264d3ca22a0edae4d9577d`, `git bundle verify` réussi.
- **Restauration testée** depuis le bundle :
  - 529 références identiques ;
  - fsck 0 erreur ;
  - `main` restauré = `2df05d70` ;
  - arbre `e254342a…` identique à GitHub, 1 887 fichiers ;
  - empreinte de l'index `f45f4d6c…`.
- **Attention** : cette sauvegarde est dans le conteneur de la session, qui est éphémère. Elle n'est **pas encore durable** (voir
  la conclusion de la PR).

Procédure de restauration (vers un dépôt neuf, jamais par-dessus l'original sans décision) :
```bash
sha256sum -c archetype-foot-20261215T170922Z.bundle.sha256
git bundle verify archetype-foot-20261215T170922Z.bundle
git clone --mirror archetype-foot-20261215T170922Z.bundle archetype-foot.git
git -C archetype-foot.git fsck --full --strict
# GitHub refuse l'écriture des références refs/pull/* : on les range sous un autre nom
git -C archetype-foot.git push <URL du dépôt neuf> 'refs/heads/*:refs/heads/*' 'refs/pull/*:refs/sauvegarde-pull/*'
```
Refaire une sauvegarde et la vérifier : `sauvegarde/verifier_sauvegarde.sh`, lancé dans le dossier qui contient
`archetype-foot.git`. Il fait fsck, compare les références avec GitHub, crée le bundle avec son SHA-256 et teste une
restauration à blanc.

## 2. Netlify (hébergeur principal)

- Pages et fichiers réellement nécessaires : 18 pages, 94 fichiers (63,6 Mio). Le plus gros est `data/journal_intelligence.json`
  (42,4 Mio). Environ 36 JSON sont chargés par les pages.
- `publication_site/construire_site.py` copie ces fichiers **aux mêmes chemins** (aucune URL ne change) et vérifie le SHA-256 de
  chaque copie. Il s'arrête en erreur si un fichier interdit est retenu (`*.py`, `.github/`, `data/archive_test/`, `historique_pronostics/`).
- `netlify build --offline` avec la configuration proposée, dans une copie jetable : construction réussie, fonction `trigger.js`
  toujours empaquetée, `_site` = 94 fichiers. Rien n'a été déployé.
- Prévisualisation : site A (dépôt complet, comme aujourd'hui) contre site B (publication limitée), servis en local, comparés
  par Playwright (`publication_site/verifier_site.js`). Pour chaque page :
  - jusqu'à 30 clics sur les boutons et onglets ;
  - toute requête extérieure bloquée ;
  - texte stabilisé avant lecture ;
  - comparaison des fichiers chargés, des erreurs de console et du texte affiché.

| Page | Fichiers chargés bureau (A / B) | Fichiers chargés 414 px (A / B) | Ressources perdues | Nouvelles erreurs | Texte affiché |
|---|---|---|---|---|---|
| abonnement.html | 4 / 4 | 4 / 4 | 0 | 0 | identique (2 vues) |
| admin.html | 5 / 5 | 5 / 5 | 0 | 0 | identique (2 vues) |
| compte.html | 4 / 4 | 4 / 4 | 0 | 0 | identique (2 vues) |
| corners_cartons.html | 6 / 6 | 6 / 6 | 0 | 0 | identique (2 vues) |
| index.html | 8 / 8 | 8 / 8 | 0 | 0 | identique (2 vues) |
| inscription.html | 4 / 4 | 4 / 4 | 0 | 0 | identique (2 vues) |
| journal.html | 14 / 14 | 14 / 14 | 0 | 0 | identique (2 vues) |
| panier.html | 11 / 11 | 11 / 11 | 0 | 0 | identique (2 vues) |
| pronostics_elites.html | 12 / 12 | 12 / 12 | 0 | 0 | identique (2 vues) |
| pronostics_europe.html | 15 / 15 | 15 / 15 | 0 | 0 | identique (2 vues) |
| pronostics_pat.html | 15 / 15 | 15 / 15 | 0 | 0 | identique (2 vues) |
| pronostics_selections.html | 13 / 13 | 13 / 13 | 0 | 0 | identique (2 vues) |
| pronostics_sigma.html | 12 / 12 | 12 / 12 | 0 | 0 | identique (2 vues) |
| pronostics_v3.html | 20 / 20 | 20 / 20 | 0 | 0 | identique (2 vues) |
| pronostics_verif.html | 14 / 14 | 14 / 14 | 0 | 0 | identique (2 vues) |
| selector.html | 20 / 20 | 20 / 20 | 0 | 0 | identique (2 vues) |
| systeme.html | 8 / 8 | 8 / 8 | 0 | 0 | identique (2 vues) |
| tickets.html | 8 / 8 | 8 / 8 | 0 | 0 | identique (2 vues) |

Reconstruit sur le commit final de cette PR : mêmes 94 fichiers, SHA-256 identiques.

Appliquer (décision de Patrick) : `publication_site/netlify.toml.propose`, soit 2 lignes de `netlify.toml`.
Retour arrière : remettre `publish = "."` et l'ancienne commande. Le site A est exactement le site d'aujourd'hui.
PR #235 (commerciale, ouverte) : aucun fichier en commun. Elle limite la publication Cloudflare par `.assetsignore` ; une fois
fusionnée, relancer `construire_site.py` et `verifier_site.js`.

## 3. Arrêt de la croissance Git

Voir `croissance_git/CROISSANCE_GIT.md`. En bref :
- **95 % de la croissance vient de données lues** : par le site (23 %), par les moteurs au passage suivant (32 %), ou de journaux
  gelés (40 %). Arrêter de les commiter sans autre stockage casserait le site ou les moteurs.
- **Seul gain sans lecteur prouvé** : `data/calibration_p1/page_p1.json` (page P1 retirée le 07/12), 6,6 Mio en 8 jours.
  L'arrêt est proposé avec ses 3 étapes, mais **non fait**.
- `git add -A` est remplacé par un helper **en mode observation** : même ajout, signalement des fichiers hors liste. Le rejeu montre
  que le mode ciblé aurait raté de nouveaux journaux gelés (Sigma, Pat sélection) : il ne faut pas l'activer à l'aveugle.
- **Verrous** : `queue: max` sur les 8 workflows du groupe commun, vérifié par un essai réel sur GitHub (3 passages, tous exécutés
  l'un après l'autre). Les groupes séparés et pressés (FotMob, Gemini, Selector, diagnostic des sources) sont gardés, avec un test
  qui prouve que leurs chemins sont disjoints.

## 4. Préparation R2

Voir `stockage_r2/CONCEPTION_R2.md` :
- bucket privé, verrous de bucket sur `objets/` et `catalogues/` ;
- catalogue versionné et objets adressés par leur SHA-256 ;
- écritures conditionnelles (`If-None-Match: *`, `If-Match`) ;
- cache local vérifié et matérialisation aux chemins actuels ;
- R2 en panne : cache, sinon NO GO.

Prototype hors ligne testé (10 tests), branché sur rien.

## 5. Validation

Tests lancés sur le commit de la PR, dans une copie de travail isolée :
- `python -m pytest tests -m "not donnees_du_jour"` : **4 289 réussis, 2 ignorés**, 0 échec (4 min 02 s) ;
- `python -m pytest tests -m donnees_du_jour` : **3 réussis** ;
- `python -m pytest publication_site croissance_git stockage_r2` : **29 réussis** ;
- `git status` vide après les tests : aucun fichier modifié par la suite.

Les tests de la mission sont rangés hors de `tests/` : ils ne peuvent pas bloquer le pipeline de la nuit.

- Site : 0 régression sur 36 visites (18 pages × bureau et 414 px). Pat sélection (`pronostics_pat.html`) et Analyse Verdict
  (`pronostics_verif.html`) affichent un texte identique, avec 15 et 14 fichiers chargés, tous présents.
- Retour arrière testé : `git revert` du commit de cette PR donne exactement l'arbre de `main` (`e254342a…`).
- Essai `queue: max` : passages 49606190744, 49606209865 et 49606229567 sur la branche jetable `essai/queue-max`. Cette branche
  est à supprimer à la main : la suppression a été refusée depuis la session.

## 6. Aucun changement de calcul

`git diff --name-only origin/main..` ne contient que :
- de nouveaux fichiers dans `publication_site/`, `croissance_git/`, `stockage_r2/`, `sauvegarde/`, `.github/scripts/` et
  `config/publication_git.json` ;
- `docs/STOCKAGE_MISSION2.md` et `.gitignore` (`_site/`) ;
- dans 8 workflows : les lignes `concurrency` et les lignes `git add` de `pipeline.yml` et `journal.yml`.

Aucun fichier Python existant, aucun moteur, aucune page, aucun réglage de moteur ni aucune donnée n'est touché. Les résultats des
moteurs ne peuvent donc pas changer : le code qui les calcule est identique octet pour octet.
