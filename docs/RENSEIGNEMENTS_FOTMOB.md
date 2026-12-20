# Renseignements FotMob (11/12/2026)

Code `renseignements/fotmob.py` (lecture des pages), `renseignements/collecte_fotmob.py` (passages, registre, bilan),
`renseignements/fotmob_ligues.py` (table des championnats) · réglages `config/fotmob.json` · registre
`data/renseignements/fotmob/` · workflow `.github/workflows/renseignements_fotmob.yml` · tests `tests/test_fotmob.py` ·
décision `docs/CLAUDE_DATA.md` (11/12/2026).

## Pourquoi

La recherche Google de l'API Gemini est payante sur le compte gratuit, et Gemini sans recherche invente
(`docs/RENSEIGNEMENTS_GEMINI.md`, en pause). Transfermarkt refuse la lecture automatique (HTTP 202, page vide). Les
PAGES de FotMob, elles, contiennent leurs données dans le bloc `__NEXT_DATA__` du HTML : une simple requête suffit,
sans navigateur, sans IA, sans contourner quoi que ce soit. Le robots.txt de FotMob autorise ces pages et interdit
son API (`/api/`, protégée par une signature) : l'API n'est jamais appelée. Décision de Patrick : « On utilise la
piste qui fonctionne ».

## Ce qui est lu

Pour chaque match de l'onglet Catégories (qui couvre Best sélection) et, depuis le 20/12/2026 (Patrick), de la page Pronostics des moteurs (`onglets_suivis` = catégories + moteurs, `page_moteurs` = `data/moteurs/pronostics.json`, `docs/PRONOSTICS_MOTEURS.md`), sur la page de match FotMob :

- **absents** de chaque équipe : joueur, type (`injury` = blessure, `suspension`), retour prévu (texte de FotMob,
  par exemple « Mid December 2026 ») et sa date quand FotMob la donne ;
- **composition** : titulaires, formation, entraîneur, avec son type tel que FotMob le publie :
  `predicted` = composition probable, `lastStarting11` = simple DERNIER onze aligné (ce n'est pas une prévision),
  `standard` = composition officielle, absent = aucune composition ;
- fournisseur des données (par exemple `enetpulse`).

Aucune statistique, aucune cote, aucun calcul. « 0 absent » veut dire « aucun absent publié par FotMob », pas « effectif
complet » : beaucoup de petits championnats n'ont aucune donnée d'absence.

## Retrouver le match sur FotMob

1. **Championnat** : `config/fotmob.json`, clé `ligues` (compétition d'ARCHETYPE → identifiant FotMob), construite par
   `python -m renseignements.fotmob_ligues`. Catalogue des championnats FotMob (plan du site + table de la page
   d'accueil, une page par championnat, lu une fois) ; pour chaque compétition, seuls les championnats du MÊME PAYS
   (table `PAYS`) sont candidats ; note = équipes reconnues / racine(nos équipes × équipes du championnat), qui écarte
   coupes et matchs amicaux (mêmes clubs, noyés dans beaucoup d'autres) ; retenu si au moins 60 % de nos équipes y
   sont et si le second candidat est noté nettement plus bas. Sinon la compétition reste sans correspondance (le doute
   n'est pas tranché) et ses matchs sont notés `ligue_inconnue` (aucune page lue). Une correspondance déjà écrite
   n'est jamais remplacée par l'outil.
   Au 11/12/2026 : 81 compétitions reliées sur 109 présentes dans `page_verif.json`.
2. **Rencontre** : sur la page du championnat, même coup d'envoi (à 3 h près) ET les deux équipes reconnues, chacune
   à sa place. Noms comparés mot par mot (mots génériques FC, AC, Club… ignorés ; « Utd. » = « United »,
   « R. » = « Rangers » si un autre mot correspond, « Hanovre » ≈ « Hannover » ; « City » ≠ « United »). Aucun
   candidat = `introuvable` ; deux candidats aussi proches = `ambigu`.
3. **Contrôle** : l'identifiant de la page de match doit être celui de la rencontre, sinon `erreur`.

## Passages (workflow `renseignements_fotmob.yml`)

| Passage | Heure (UTC) | Matchs |
|---|---|---|
| `veille` | 17 h 47 | Catégories et page des moteurs du lendemain (heure de Paris) |
| `avant_match` | chaque heure à 29 | Catégories et page des moteurs, coup d'envoi dans 60 à 150 min |
| `controle` | 6 h 13 | matchs trouvés la veille : composition officielle, une fois le match terminé |
| `bilan` | après chaque passage | `data/renseignements/fotmob/bilan.json` |
| `page` | après chaque passage | `data/renseignements/fotmob/page.json` (cartes d'Analyse Verdict) |

Volume : une page par championnat présent et une page par match, pause de 2 s entre deux pages
(`pause_entre_pages_secondes`). Un match déjà lu (`ok` ou `introuvable`) n'est pas relu au même passage.

## Registre

`data/renseignements/fotmob/AAAA-MM-JJ.jsonl` (date du match), en ajout seulement : une ligne par match et par
passage, même sans résultat (`ok`, `introuvable`, `ambigu`, `ligue_inconnue`, `erreur`, `pas_termine`), avec l'heure de
lecture `consulte_le`. Une ligne n'est **transmissible** que si elle a été lue AVANT le coup d'envoi et que le match
n'avait pas commencé (anti-fuite, `docs/CLAUDE_ARCHIVE.md`).

## Mesure

`bilan.json` donne la période, les matchs suivis, ceux trouvés avant le coup d'envoi, les lignes par résultat, et pour
chaque type de composition (`predicted`, `lastStarting11`…) le nombre de titulaires annoncés (dernière lecture
transmissible) réellement titulaires dans la composition officielle. Tout rapport annonce le nombre de matchs et la
période.

**Rien n'alimente les moteurs.** Aucun pari, aucune note, aucune sélection ne lit ces données ; tout usage dans un
calcul (filtre, note, exclusion) = nouvelle décision de Patrick, après mesure.

## Affichage sur les cartes (Patrick, 11/12/2026)

« Les informations reçues doivent intégrer les différents matchs respectifs. » Le passage `page` écrit
`data/renseignements/fotmob/page.json` : par match d'ARCHETYPE (`match_id`), la DERNIÈRE lecture transmissible (faite
avant le coup d'envoi), matchs des 4 derniers jours et à venir (`JOURS_PAGE`). Le fichier n'est réécrit que s'il
change (pas de publication ni de déploiement inutile chaque heure).

La page Analyse Verdict (`archetype_verif.js`) le lit sur GitHub (à jour sans attendre un déploiement du site), sinon
sur le site ; s'il manque, la page reste exactement la même. Sur la carte de chaque match concerné :
- carte repliée : « Absents (FotMob) : équipe A n · équipe B n » ;
- carte dépliée : bloc « Absents et composition (FotMob) » : chaque absent (Blessé, Suspendu, retour prévu traduit),
  la composition avec son type (« Composition probable », « Dernier onze aligné (pas une prévision) »), l'heure de
  lecture et le lien vers la page FotMob, avec la mention « information affichée seulement : elle ne change aucun
  pronostic ».
Seuls les matchs de l'onglet Catégories et de la page des moteurs sont lus : les autres cartes n'ont pas ce bloc.

## Commandes

    python -m renseignements.collecte_fotmob --passage veille [--date AAAA-MM-JJ] [--max N]
    python -m renseignements.collecte_fotmob --passage avant_match
    python -m renseignements.collecte_fotmob --passage controle [--date AAAA-MM-JJ]
    python -m renseignements.collecte_fotmob --passage bilan
    python -m renseignements.collecte_fotmob --passage page
    python -m renseignements.fotmob_ligues [--catalogue catalogue.json]   # compléter la table des championnats
