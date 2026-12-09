# Sigma Europe — onglet du moteur Europe

Onglet « Sigma Europe » de `pronostics_europe.html` (adresse `#sigma`, `#sigma-ldc`, `#sigma-el`, `#sigma-ecl` ; JS `archetype_sigma_europe.js`,
lit `data/sigma_europe/pronostics.json`). Code `moteur_sigma_europe/`, paramètres `moteur_sigma_europe/parametres.json`, étude
`docs/sigma_europe_etude.json`. Moteur distinct de Sigma (`moteur_sigma/`, page `pronostics_sigma.html`, inchangé). Même structure qu'Analyse
Verdict : décision gelée avant le coup d'envoi, résultats réels à part, cartes d'Analyse Verdict. Autonome, hors tickets et Journal.

## Méthode (07/12/2026)

Ligue des champions, Ligue Europa, Ligue Conférence seulement. Règle 1 : **pas de match nul** (double chance 12), cote BetPawa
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

## Règle 2 : le moteur Europe (09/12/2026)

Quand la règle 1 ne s'applique pas (cote du « pas de nul » hors 1,26-1,35), Sigma Europe prend **le pari le plus probable du moteur Europe**
(`moteur_europe` : 6 derniers matchs européens de chaque club pour 70 %, 6 derniers de championnat pour 30 %, au même lieu, Poisson ;
entrées `data/europe/entrees_europe.json`, workflow `europe.yml`), tous marchés sauf « pas de nul », **probabilité ≥ 80 %**, cote BetPawa
**1,26 à 1,60**. Un pari par match, toujours.

Pourquoi : sans tri, les autres marchés européens réussissent moins qu'en championnat aux mêmes cotes (67 % contre 73 % à 1,26-1,35 sur
l'archive) ; l'historique 2003-2026 montre plus de buts en coupe à force égale (2,82 contre 2,64 par match). Le moteur Europe lit
l'historique européen de chaque club et trie ces paris.

Vraies cotes BetPawa, matchs joués 13/10 → 08/12/2026 (`python -m moteur_sigma_europe.suivi rejeu`) :
- règle 2 : **34 sur 43 (79,1 %)**, cote moyenne ≈ 1,40 ; surtout « moins de 3,5 / 4,5 / 5,5 buts » (du match ou d'une équipe), handicaps +1,5 / +2, « marque » ;
- règles 1 et 2 ensemble : **87 sur 104 (83,7 %)**, contre 53 sur 61 pour la règle 1 seule ;
- seuil choisi sur ces mêmes matchs (75, 80, 85 % : 73 à 77 % avec les cotes du moteur Europe) : échantillon court, taux attendu 74 à 79 %.

Rejouée sur 20 saisons (09/12/2026, `etudes/europe_2026_12/sigma_europe_historique_*.py`) : aucune source GitHub n'a de cotes de
coupes d'Europe sur plusieurs saisons (seulement des relevés de 20 à 31 matchs). Le moteur Europe a donc été rejoué sur l'historique
`data/historique_europe` (coupes d'Europe, GitHub) avec les championnats Football-Data des clubs de 11 pays (1 988 matchs 2006-2026),
la fenêtre de cote 1,26-1,60 étant estimée par le modèle du championnat seul (59 à 75 %, BetPawa cotant les coupes comme les championnats) :
- **739 paris, 83,4 %**, aucune saison sous 70 % (de 71 à 97 %), 2025-26 : 78 % ;
- les paris choisis : moteur Europe 84 % en moyenne, championnat seul 71 % : la partie européenne apporte 12 points ;
- le moteur Europe dit vrai en coupe : annoncé 80-85 % → 81,6 % réel, 85-90 % → 87,0 %, 90-95 % → 92,6 % ;
- limite : clubs des grands championnats seulement (BetPawa propose aussi des petits clubs), cote estimée et non réelle.

Pour les 9-10/12/2026 : 33 paris, 26 « pas de nul » et 7 de la règle 2 (moins de buts d'une équipe ou du match, handicaps).
Étude : `etudes/europe_2026_12/sigma_europe_moteur.py`.

## Production

`python -m moteur_sigma_europe.suivi pipeline` (étape du workflow `pipeline.yml`, après Sigma) : `geler` (journal
`data/sigma_europe/journal.jsonl`, rien après le coup d'envoi, la dernière ligne avant le coup d'envoi compte), `resultats`, `page`.
`rejeu` : rejeu sur l'archive (information).

Tests : `tests/test_moteur_sigma_europe.py`.
