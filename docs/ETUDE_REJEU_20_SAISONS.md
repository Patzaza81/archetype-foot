# Rejeu des moteurs sur 20 saisons — conclusions (08-09/12/2026)

Objectif fixé par Patrick : **le taux de réussite**, avec une cote BetPawa d'au moins 1,26 par pari (filtre appliqué à la fin).

## Méthode

- Base publique (Club-Football-Match-Data) : 156 549 matchs de 22 championnats européens, 2005 → 2025.
- Cotes BetPawa reconstruites pour tous les marchés à partir des cotes du marché et des écarts réellement observés sur l'archive
  BetPawa d'ARCHETYPE (écart médian aux vraies cotes : 0,01 ; légèrement pessimistes : Sigma 76,8 % contre 78,6 % avec les vraies).
- Chaque moteur rejoué **avec son propre code** : Sigma, Élites, Analyse Verdict (constat), Catégories (intervalles figés),
  Best sélection (matrice figée), méthode du parieur (accueil du 08/12).
- Découpage : recherche 2005-2016, contrôle 2016-2020, **test 2020-2025 jamais utilisé pour régler quoi que ce soit**.
- Non rejouables : Sigma Europe (coupes d'Europe absentes de la base), V3 (choix figés).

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

1. Onglets **Catégories** et **Best sélection** retirés de la page Analyse Verdict (08/12) ; le calcul de Catégories reste
   (suivi d'Élites +1,5 et journaux).
2. Ticket de l'accueil = **Ticket Accord** (09/12, `accueil_tickets.py`) :
   - paris d'Élites, Sigma et Sigma Europe, chacun gardé tel que le moteur l'a donné, cote ≥ 1,26 ;
   - même pari = mêmes scores gagnants (de 0-0 à 5-5), quel que soit le nom du marché ; Verdict compte quand il juge ce pari « TIENT » ;
   - ordre : nombre de moteurs d'accord, Élites dans l'accord, Verdict d'accord, puis la cote la plus basse ; un pari par match ;
   - jusqu'à une cote totale de 5 ; la forme sur les 6 derniers matchs est affichée pour information et ne trie rien.

Scripts et données de l'étude : hors dépôt (bloc-notes de la session), résultats recopiés ici.
