# Sigma Europe — onglet du moteur Europe

Onglet « Sigma Europe » de `pronostics_europe.html` (adresse `#sigma`, `#sigma-ldc`, `#sigma-el`, `#sigma-ecl` ; JS `archetype_sigma_europe.js`,
lit `data/sigma_europe/pronostics.json`). Code `moteur_sigma_europe/`, paramètres `moteur_sigma_europe/parametres.json`, étude
`docs/sigma_europe_etude.json`. Moteur distinct de Sigma (`moteur_sigma/`, page `pronostics_sigma.html`, inchangé). Même structure qu'Analyse
Verdict : décision gelée avant le coup d'envoi, résultats réels à part, cartes d'Analyse Verdict. Autonome, hors tickets et Journal.

## Méthode (07/12/2026)

Ligue des champions, Ligue Europa, Ligue Conférence seulement. Pari : **pas de match nul** (double chance 12), cote BetPawa
**entre 1,26 et 1,35**. Un pari par match. Sous-onglets : Tout, Ligue des champions, Ligue Europa, Ligue Conférence.

Pourquoi ça marche :
- Historique des coupes d'Europe 2003-2026 (`data/historique_europe`, Elo des clubs `etudes/europe_2026_12`) : dans les matchs équilibrés
  (favori 40-60 %), « pas de nul » réussit 77,2 % (3 105 matchs), contre 71-75 % en championnat (Football-Data) au même niveau d'équipes.
  2016-2026 : 78,0 % (1 884), de 70 à 82 % selon la saison, en hausse ces dernières saisons.
- BetPawa cote le nul de coupe comme en championnat : même pari aux mêmes cotes, 72,4 % en championnat (3 217, prix juste) contre
  **88,1 % en coupe d'Europe** (52 sur 59, 13/10 → 26/11/2026 ; Ligue des champions 14/17, Europa 22/23, Conférence 16/19).
- Taux attendu : 76 à 80 % (l'échantillon BetPawa de 7 semaines est trop court pour attendre 88 %).
- Les 20 règles de championnat de Sigma, appliquées aux coupes d'Europe : 60 % (26 sur 43) ; non reprises.

Environ 25-30 paris par journée européenne (28 pour les 8-10/12/2026).

## Production

`python -m moteur_sigma_europe.suivi pipeline` (étape du workflow `pipeline.yml`, après Sigma) : `geler` (journal
`data/sigma_europe/journal.jsonl`, rien après le coup d'envoi, la dernière ligne avant le coup d'envoi compte), `resultats`, `page`.
`rejeu` : rejeu sur l'archive (information).

Tests : `tests/test_moteur_sigma_europe.py`.
