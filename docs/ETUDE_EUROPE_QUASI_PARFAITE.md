# Étude « matchs européens quasi parfaits » (07/12/2026)

Demande de Patrick : une méthodologie de pronostic, matchs européens uniquement, quasi parfaite, à partir de tout ce qu'ARCHETYPE a appris.

## Données
- Football-Data, 5 saisons (2021-22 à 2025-26), 22 divisions européennes, 28 350 matchs ; probabilités sans marge tirées des cotes moyennes du marché ; statistiques des 12 derniers matchs au même lieu (5 minimum).
- Archive ARCHETYPE, matchs européens avec les vraies cotes BetPawa et le score (3 179 matchs, 28/09 → 06/12/2026), dont 1 594 reliés à Football-Data 2026-27 (cotes Betfair Exchange, scores identiques à 100 %).

## Ce qui ne marche pas à 1,26 ou plus
| Idée | Réussite réelle |
|---|---|
| Cote BetPawa 1,26-1,35, quel que soit le pari | 78,2 % (1 318 paris) |
| Paris où Betfair Exchange (sans marge) voit 75-80 % et BetPawa paie 1,26 ou plus | 78,0 % (341) |
| Betfair voit 80 % ou plus et BetPawa paie 1,26 ou plus | 12 cas en 10 semaines : BetPawa ne laisse jamais passer de quasi-certitude à 1,26 |
| Combinés de 2 paris très sûrs (Betfair ≥ 80-85 %), cote totale ≥ 1,26, couples disjoints | 76-79 % |
| Tickets de quasi-certitudes (BetPawa ≥ 88 %), cote totale ≥ 1,26 (4-5 matchs) | 73,9 % (46 tickets) |
Réussite réelle × cote BetPawa ≈ 1 à toutes les cotes (0,98-1,02) : BetPawa est au juste prix. À 1,26 ou plus, le plafond est d'environ 80 % ; les règles Élites (1X 82 %, victoire domicile 82 %) sont à ce plafond.

## La méthode quasi parfaite (paris simples, cote 1,04 à 1,12)
1. Matchs des championnats européens.
2. Cotes BetPawa 1X2 sans marge (p = (1/cote) / somme des 1/cotes) ; probabilités de 1, 2, 1X, X2, 12 ; on garde l'issue la plus probable.
3. Retenue si sa probabilité est ≥ 0,88.
4. Renfort : l'équipe qui se déplace marque 0,83 but ou moins par match à l'extérieur (12 derniers matchs dehors, 5 minimum).

| Règle | Football-Data 5 saisons | Par saison | Archive, vraies cotes BetPawa |
|---|---|---|---|
| p ≥ 0,85 | 90,9 % (5 124) | 90-92 | 92,5 % (468), cote médiane 1,09 |
| p ≥ 0,88 | 93,6 % (2 813) | 93-94 | 94,2 % (278), cote médiane 1,06 |
| p ≥ 0,88 + visiteur ≤ 0,83 but dehors | **95,8 % (758)** | 95-98 | 92,7 % (41, stats disponibles pour une partie seulement) |
| p ≥ 0,90 + visiteur ≤ 0,83 but dehors | **97,2 % (458)** | 95-99 | — |

Le renfort a été trouvé par une recherche faite sur 3 saisons (2023-24 à 2025-26) et testé sur les 2 autres : 96,6 % sur 262 matchs jamais vus, contre 91,5 % sans lui. Volume : environ 150 matchs par saison sur les 22 divisions (3-4 par semaine) ; 94 % des issues retenues sont des doubles chances 1X.

Limite : la cote (1,04-1,12) est sous le minimum de 1,26 fixé pour les paris d'ARCHETYPE. Une quasi-certitude ne peut pas être payée 1,26 : la méthode n'existe qu'à ces cotes. Les coupes d'Europe (Ligue des champions, Europa, Conférence) ne sont pas dans l'étude.

## Coupes d'Europe : Ligue des champions, Ligue Europa, Ligue Conférence (07/12/2026)
Données : 175 matchs de phase de ligue (13/10 → 26/11/2026) avec score, cotes BetPawa et historique des clubs (`data/europe/entrees_europe.json` : coupes d'Europe et championnat, au même lieu, saisons 2025-26 et 2026-27). Aucune donnée de Ligue des nations (matchs de sélections non collectés).

| Règle (issue la plus probable, cotes BetPawa sans marge) | Réussite réelle | Cote BetPawa médiane |
|---|---|---|
| p ≥ 0,80 | 86,2 % (81/94) | 1,09 |
| p ≥ 0,85 | 89,9 % (62/69) | 1,07 |
| p ≥ 0,88 | 90,9 % (50/55) | 1,06 |
| p ≥ 0,85 + le visiteur marque 1 but ou moins par match à l'extérieur en coupe d'Europe (6 derniers, 3 minimum) | **95,2 % (20/21)** | 1,08 |
| p ≥ 0,88 + même condition | **100 % (16/16)** | 1,05 |

En coupe d'Europe, les gros favoris perdent plus souvent qu'en championnat (91 % à p ≥ 0,88 contre 94 %) : Inter – Bruges 3-4, Sporting – LASK 2-3, Milan – Ferencváros 0-2. La condition de championnat (visiteur ≤ 0,83 but dehors en championnat) ne s'applique presque jamais (les visiteurs de coupe marquent en championnat) ; la condition sur ses matchs européens à l'extérieur écarte les visiteurs dangereux. Échantillon de 7 semaines et condition choisie parmi 3 essais : résultat exploratoire, à confirmer sur les prochaines journées européennes.
À 1,26 ou plus en coupe : 80,7 % entre 1,26 et 1,35 (109 paris), 65,6 % entre 1,35 et 1,50.

## Coupes d'Europe et Ligue des nations sur l'historique (archive GitHub, 07/12/2026)

Archive : `data/historique_europe/` (voir son README) — 7 696 matchs de coupes d'Europe 1999-2026 (openfootball/champions-league,
footballcsv/europe-champions-league) et 32 974 matchs internationaux 1990-2026 dont 814 de Ligue des nations (martj42/international_results).
Aucune source GitHub ne donne de cotes historiques pour ces compétitions (ClubElo fermé aux scripts) : la force des équipes est un Elo
calculé ici (`etudes/europe_2026_12/`). Clubs : départ = moyenne des clubs du même pays − 50, K = 40, avantage du terrain 40, marge de buts ;
réglages et loi des probabilités (logit ordonné) choisis sur 1999-2016, **test sur 2016-17 → 2025-26 (3 615 matchs jamais vus)**.

| Coupes d'Europe, test 2016-2026 | Réussite | Par saison |
|---|---|---|
| Favori Elo (1X ou X2) ≥ 0,85 | 88,7 % (844) | |
| Favori Elo ≥ 0,88 | 90,6 % (556) | |
| Favori ≥ 0,88 + l'adversaire marque 1 but ou moins par match dans son lieu (6 derniers matchs européens, 3 minimum) | **93,3 % (268)** | 91 à 97 chaque saison |
| Favori ≥ 0,90 + même condition | **94,5 % (200)** | 88 à 100 |
| Favori ≥ 0,88, adversaire qui marque plus | 85,9 % (220) | |

La condition sur l'adversaire avait été trouvée sur les 7 semaines de 2026 (20 sur 21) : elle tient sur 10 saisons qu'elle n'avait pas vues
(+7 points). Les recherches gloutonnes d'autres leviers (points, buts encaissés, phase) ne tiennent pas mieux au test (87,6 % et 91,8 %).

| Sélections (Elo international, logit appris 2000-2017) | Favori ≥ 0,88 | + adversaire ≤ 1 but dans son lieu |
|---|---|---|
| Ligue des nations 2018-2026 | 87,3 % (244) | 90,9 % (164) |
| Éliminatoires de l'Euro 2018-2026 | 96,2 % (292) | 97,3 % (183) |

Ligue des nations : les groupes réunissent des sélections de niveau voisin ; même ses favoris nets ne passent que 87-91 % : pas de méthode quasi parfaite.

**Méthode retenue pour les coupes d'Europe** : probabilité du favori (1X ou X2) tirée des cotes BetPawa sans marge (plus précise que l'Elo) ≥ 0,88
(0,85 pour plus de volume), et l'adversaire marque 1 but ou moins par match dans son lieu sur ses 6 derniers matchs européens (3 minimum).
Attendu : 93-95 % ; cotes 1,04 à 1,13.
