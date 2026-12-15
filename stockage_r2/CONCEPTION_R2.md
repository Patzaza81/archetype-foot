# Préparation R2 — conception (mission 2, rien d'activé)

Statut : **proposition**. Aucun compte, bucket, secret ni workflow n'est créé ou modifié. Le prototype `archetype_donnees.py`
tourne hors ligne sur un dossier local (tests : `python -m pytest stockage_r2`). La mise en place réelle viendra après validation
des dépendances et de la sauvegarde, sur décision de Patrick (feuille de route, phase 4).

## 1. Ce qu'on met dans R2, et ce qu'on n'y met pas

D'après `croissance_git/CROISSANCE_GIT.md` :
- **Candidats** (95 % de la croissance) : états relus entre passages (`precalcul.json`, caches, mémoire du journal, assemblage),
  archive de test du jour (`data/archive_test/*.json.gz`), journaux gelés une fois leur mois fermé.
- **Restent dans Git** : code, réglages, documentation, tests ; fichiers lus par le site (Netlify publie depuis Git) ;
  `data/renseignements/fotmob/page.json` (lu sur raw.githubusercontent.com) ; `historique_pronostics/` tant que
  `historique_mensuel.py` est son seul lecteur et écrivain (règle du projet) ; tout fichier dont un lecteur n'a pas été prouvé
  avec le nouveau mécanisme.
- La matérialisation aux chemins actuels est une **transition** (les lecteurs ne changent pas), pas l'architecture définitive.

## 2. Bucket privé

- Un bucket, par exemple `archetype-foot-donnees`, **non public** (R2 n'expose jamais un bucket par défaut : l'accès public demande
  une action explicite, à ne pas faire), sans domaine personnalisé ni `r2.dev`.
- Deux jetons API de compte R2, limités à ce bucket :
  - **écriture** (Object Read & Write), seulement dans les secrets GitHub Actions des workflows qui publient
    (`R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_ENDPOINT`) ;
  - **lecture** (Object Read only) pour les workflows qui ne font que lire.
  Aucun secret dans Git. Le prototype n'en contient aucun, et un test le vérifie.
- **Verrous de bucket** (bucket locks, rétention illimitée) sur les préfixes `objets/` et `catalogues/` : ni suppression ni
  écrasement possibles, même par erreur de code. Le seul objet réécrit est `pointeur/courant.json`, placé hors de ces préfixes.

## 3. Organisation des objets

```
objets/sha256/<2 premiers>/<sha256>     contenu brut d'un fichier, adressé par son empreinte (immuable, dédoublonné)
catalogues/<AAAAMMJJTHHMMSSffffffZ>-<id>.json   catalogue complet d'une publication (immuable)
pointeur/courant.json                   {"catalogue": "catalogues/…json"} : seul objet réécrit, toujours sous condition
```

Une entrée du catalogue (`Entree`) contient :
- `chemin` : identifiant logique, le chemin actuel dans le dépôt ;
- `sha256`, `taille` ;
- `version` : 1, 2, 3… par chemin ;
- `immuable` : journal ou archive fermés, nouvelle version refusée ;
- `schema` : version du format du fichier, si connue ;
- `produit_par` : workflow et numéro du passage.

Chaque catalogue garde aussi son `parent` (le catalogue précédent), ce qui donne l'historique complet et permet de revenir en arrière en remettant le pointeur sur un ancien catalogue.

## 4. Aucun objet écrasé en silence

R2 évalue les en-têtes conditionnels de `PutObject` atomiquement, dans l'écriture elle-même, et sa lecture est fortement cohérente.
Source : documentation Cloudflare R2, `r2/api/s3/api.mdx` (« Conditional operations ») et `r2/reference/consistency.mdx`.
- Objets et catalogues : `PutObject` avec `If-None-Match: *`. S'il existe déjà, la réponse est 412 : on relit l'objet ; s'il est
  identique, ce n'est pas une erreur ; s'il est différent, c'est un **Conflit**.
- Pointeur : `PutObject` avec `If-Match: <ETag lu>`. Si un autre passage a publié entre-temps, la réponse est 412 et c'est un **Conflit**.
  Le passage relit alors le catalogue. Si un fichier qu'il veut publier a été changé par l'autre passage depuis sa lecture
  (paramètre `base`), c'est un **Conflit**, signalé et jamais résolu par écrasement. Sinon il republie par-dessus.
- Un fichier marqué immuable refuse toute nouvelle version.

Tous ces cas sont testés dans le prototype avec un stockage local qui applique les mêmes règles.

## 5. Contrôles SHA-256

- À la publication : l'empreinte est la clé de l'objet.
- À la lecture : chaque objet reçu est recalculé. S'il diffère, il est refusé (`Corrompu`) et le fichier local en place n'est pas touché.
- Écriture atomique : écriture à côté, puis renommage. Un lecteur ne voit jamais un fichier coupé.
- Contrôle complet `verifier()` (chaque entrée du catalogue courant relue et recalculée), à lancer chaque semaine et après
  chaque incident.

## 6. Cache local

`~/.cache/archetype_donnees/<2>/<sha256>`, conservé entre passages par `actions/cache`, avec une clé contenant la version du
catalogue. Un fichier du cache n'est utilisé qu'après vérification de son empreinte : un cache abîmé est ignoré, jamais
utilisé.

## 7. Matérialisation aux chemins actuels

Le cycle d'un passage :
1. **avant** les moteurs : `materialiser()` pose chaque fichier du catalogue à son chemin actuel. Les lecteurs existants
   (`contrat_moteur.py`, moteurs, `precalcul.py`, pages) lisent exactement les mêmes fichiers qu'aujourd'hui, sans aucune
   modification.
2. le passage tourne comme aujourd'hui ;
3. **après** : `publier()` envoie les fichiers changés, puis le commit Git ciblé fait le reste (site, code).

Transition par lot, un lot à la fois (plan de la mission 1) :
1. **double écriture** : Git et R2, avec comparaison des SHA-256 à chaque passage ;
2. **lecture depuis R2** : matérialisation, puis comparaison avec la copie Git. Les résultats des jeux de référence doivent être
   identiques ;
3. seulement ensuite, **arrêt du commit Git** pour ce lot, avec la décision de Patrick et un retour arrière prêt (remettre le chemin dans
   `config/publication_git.json`).

## 8. Si R2 est indisponible

- **Lecture** : catalogue de secours, c'est-à-dire le dernier catalogue connu, gardé dans le cache. Chaque fichier vient alors du
  cache vérifié. Pendant la transition, la copie Git reste aussi disponible.
- **Fichier exigé introuvable** : `PasDeDonnees`. Le passage s'arrête avant les moteurs (**pas de données, pas de GO**) : aucun
  pronostic n'est produit sur des données partielles.
- **Publication** : en cas d'échec, les fichiers sont gardés comme artefact du passage et le travail est marqué « à republier ».
  Le passage suivant republie avant de calculer. Rien n'est perdu, rien n'est écrasé.
- Le site ne dépend pas de R2 : Netlify publie depuis Git, Cloudflare est le secours.

## 9. Ce que le prototype ne fait pas encore

- Pas de client S3 réel. Il faudra un `StockageR2` qui implémente la même interface avec `If-None-Match` et `If-Match`, et le tester
  contre un bucket de test.
- Pas d'intégration aux workflows ni à `contrat_moteur.py`.
- Pas de politique de rétention : rien n'est jamais supprimé.
