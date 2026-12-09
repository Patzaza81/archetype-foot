# Rejeu des moteurs sur 20 saisons — conclusions (08-09/12/2026)

État final du 09/12/2026 : Ticket Accord à l'accueil, Sigma Europe à deux règles (voir plus bas).

Objectif fixé par Patrick : **le taux de réussite**, avec une cote BetPawa d'au moins 1,26 par pari (filtre appliqué à la fin).

## Méthode

- Base publique (Club-Football-Match-Data) : 156 549 matchs de 22 championnats européens, 2005 → 2025.
- Cotes BetPawa reconstruites pour tous les marchés à partir des cotes du marché et des écarts réellement observés sur l'archive
  BetPawa d'ARCHETYPE (écart médian aux vraies cotes : 0,01 ; légèrement pessimistes : Sigma 76,8 % contre 78,6 % avec les vraies).
- Chaque moteur rejoué **avec son propre code** : Sigma, Élites, Analyse Verdict (constat), Catégories (intervalles figés),
  Best sélection (matrice figée), méthode du parieur (accueil du 08/12).
- Découpage : recherche 2005-2016, contrôle 2016-2020, **test 2020-2025 jamais utilisé pour régler quoi que ce soit**.
- Non rejouables dans cette base : Sigma Europe (coupes d'Europe absentes ; rejoué à part, voir « Sigma Europe »), V3 (choix figés).

## Résultats (test 2020-2025, cote ≥ 1,26)

| Paris | Réussite | Remarque |
|---|---|---|
| Sigma + Verdict + Élites donnent le même pari | **78,6 %** | 257 paris |
| Sigma + Élites | 76,6 % | |
| Élites | 76,0 % | 1 à 2 paris par jour |
| Sigma | 74,7 % | 16 paris par jour dans la base (environ 20 en réel) |
| Méthode du parieur (vérification 6 derniers + saison) | 71,5 % | moitié moins de matchs que Sigma |
| Catégories | 69,4 % | 72 % réels du 25/11 au 07/12 |
| Best sélection | 69,3 % | réel : 86 % sur les jours qui ont servi à régler sa matrice, 63 % ensuite |
| Verdict « TIENT » | 68,3 % | aucun écart avec les paris non validés |

Autres approches testées, sans gain au-delà de Sigma :

- **Étude des échecs** (exclusions successives des profils perdants), par moteur et par marché : les règles retenues ne faisaient
  qu'écarter les cotes hautes. Attention : la première version utilisait la cote équitable (sans marge BetPawa) ; 1,26 équitable
  correspond à 1,21 chez BetPawa.
- **Équipes spécialistes** (6 912 règles « l'équipe passe ce marché dans X % de ses N derniers matchs ») : les signaux existent et
  tiennent dans le temps (X1 89 %, domicile marque 85 % quand les deux équipes ont la statistique), mais leurs paris cotés ≥ 1,26
  retombent à 71-73 %. Combinés de deux points forts du même match : 70-72 %.
- **59 indices non évidents** (tirs, tirs cadrés, corners, cartons, mi-temps, repos, classement, enjeu, confrontations directes,
  séries, Elo) et modèle d'apprentissage : 75-76 % pour les 5 % de paris les mieux notés, soit le niveau de Sigma.

## Décisions

1. Onglets **Catégories** et **Best sélection** : retirés de la page Analyse Verdict le 08/12, **remis le 09/12** (Patrick : ce sont
   des atouts d'Analyse Verdict). Leurs chiffres du rejeu ci-dessus restent une information.
2. Ticket de l'accueil = **Ticket Accord** (09/12, `accueil_tickets.py`) :
   - paris d'Élites, Sigma et Sigma Europe, chacun gardé tel que le moteur l'a donné, cote ≥ 1,26 ;
   - même pari = mêmes scores gagnants (de 0-0 à 5-5), quel que soit le nom du marché ; Verdict compte quand il juge ce pari « TIENT » ;
   - ordre : nombre de moteurs d'accord, Élites dans l'accord, Verdict d'accord, puis la cote la plus basse ; un pari par match ;
   - jusqu'à une cote totale de 5 ; la forme sur les 6 derniers matchs est affichée pour information et ne trie rien.

3. **Sigma Europe** à deux règles (09/12, `moteur_sigma_europe`, détail `docs/MOTEUR_SIGMA_EUROPE.md`) :
   - règle 1 : « pas de match nul », cote 1,26-1,35 (vraies cotes BetPawa 52/59, historique des coupes 77,2 %) ;
   - règle 2, sinon : le pari le plus probable du **moteur Europe** (historique européen 70 % + championnat 30 % de chaque club),
     tous marchés, probabilité ≥ 80 %, cote 1,26-1,60 ;
   - pourquoi : sans tri, les autres marchés de coupe font moins bien qu'en championnat aux mêmes cotes (67 % contre 73 %) ;
     le moteur Europe les trie ;
   - vraies cotes BetPawa 13/10 → 08/12 : règle 2 34/43 (79,1 %), les deux règles 87/104 (83,7 %) ;
   - rejoué sur 20 saisons de coupes d'Europe (clubs de 11 pays, cote estimée faute de cotes historiques sur GitHub) :
     739 paris, 83,4 %, aucune saison sous 70 % ; le moteur Europe annonce juste en coupe (80-85 % → 81,6 % réels) ;
   - le Ticket Accord reçoit ces paris comme ceux des autres moteurs.

Scripts de Sigma Europe : `etudes/europe_2026_12/sigma_europe_*.py`. Scripts et données du rejeu des championnats : hors dépôt (bloc-notes de la session), résultats recopiés ici.
