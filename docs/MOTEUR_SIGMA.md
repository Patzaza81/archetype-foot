# Sigma Europe — onglet du moteur Europe

Onglet « Sigma Europe » de `pronostics_europe.html` (adresse `#sigma`, `#sigma-ldc`, `#sigma-el`, `#sigma-ecl` ; JS `archetype_sigma.js`, lit `data/sigma/pronostics.json` ; `pronostics_sigma.html` renvoie vers l'onglet), code `moteur_sigma/`, paramètres `moteur_sigma/parametres.json`,
étude `docs/sigma_etude.json`. Même structure qu'Analyse Verdict et Élites : décision gelée avant le coup d'envoi, résultats réels à part,
cartes d'Analyse Verdict (tableau des équipes, derniers matchs, H2H). Autonome, hors tickets et Journal.

## Version 2 (07/12/2026) : Ligue des champions, Ligue Europa, Ligue Conférence seulement

Pari : **pas de match nul** (double chance 12), cote BetPawa **entre 1,26 et 1,35**. Un pari par match. Onglets : Tout, Ligue des
champions, Ligue Europa, Ligue Conférence.

Pourquoi ça marche :
- Historique des coupes d'Europe 2003-2026 (`data/historique_europe`, Elo des clubs `etudes/europe_2026_12`) : dans les matchs équilibrés
  (favori 40-60 %), « pas de nul » réussit 77,2 % (3 105 matchs), contre 71-75 % en championnat (Football-Data) au même niveau d'équipes.
  2016-2026 : 78,0 % (1 884), de 70 à 82 % selon la saison, en hausse ces dernières saisons.
- BetPawa cote le nul de coupe comme en championnat : même pari aux mêmes cotes, 72,4 % en championnat (3 217, prix juste) contre
  **88,1 % en coupe d'Europe** (52 sur 59, 13/10 → 26/11/2026 ; Ligue des champions 14/17, Europa 22/23, Conférence 16/19).
- Taux attendu : 76 à 80 % (l'échantillon BetPawa de 7 semaines est trop court pour attendre 88 %).

Environ 25-30 paris par journée européenne (28 pour les 8-10/12/2026).

## Version 1 (retirée le 07/12/2026)

Portefeuille de 20 règles de championnat issu de 21,3 millions de stratégies (76,8 % sur les matchs de championnat jamais vus).
Appliqué aux coupes d'Europe (historique des clubs en championnat) : 60 % (26 sur 43). Retiré : Patrick ne voulait que les coupes d'Europe.
Le moteur garde la mécanique (règles à conditions sur `regle.mesures`, testée dans `tests/test_moteur_sigma.py`). Les lignes du journal
des matchs hors coupes d'Europe restent écrites mais sont ignorées à la lecture (`suivi._lire`).

## Production

`python -m moteur_sigma.suivi pipeline` (étape du workflow `pipeline.yml`, après Élites) :
- `geler` : ajoute une ligne au journal `data/sigma/journal.jsonl` quand un match est retenu ou que sa décision change (cote, écarté) ;
  rien après le coup d'envoi ; la dernière ligne avant le coup d'envoi compte ;
- `resultats` : une ligne par pronostic réglé ;
- `page` : `data/sigma/pronostics.json` (bilan réel avec rendement, études affichées à part).
`python -m moteur_sigma.suivi rejeu` : rejeu sur l'archive (information).

Tests : `tests/test_moteur_sigma.py`.
