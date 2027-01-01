# Moteur Opportunités (Patrick, 01/01/2027)

Moteur AUTONOME fondé sur l'étude du 01/01/2027 : détecter les paris à fort taux de réussite avec une cote conséquente. Il ne lit aucun autre moteur et
ne fabrique aucun ticket (une première version ajoutait 95 scénarios, le plus de 1,5 de Catégories et des tickets : refusée par Patrick le jour même).

## Règle
1. Huit scénarios figés (`scenarios.json`) : trois conditions, un marché, une bande de cote.
2. Minimum : 4 matchs au même lieu, 6 sur la saison, 30 dans le championnat.
3. Un pari par match : la plus forte chance, calculée sur les cotes BetPawa sans leur marge (`chances.json`, appris sur 121 847 matchs).

| N° | Pari | Cote | 2005-2018 | 2019-2026 | BetPawa fin 2026 |
|---|---|---|---|---|---|
| 1 | domicile ou nul | 1,26-1,35 | 518/638 | 191/237 | 26/32 |
| 2 | moins de 3,5 buts | 1,26-1,35 | 530/666 | 264/336 | 23/25 |
| 3 | domicile moins de 2,5 | 1,26-1,35 | 320/409 | 160/204 | 29/32 |
| 4 | pas de match nul | 1,26-1,35 | 421/525 | 340/434 | 50/57 |
| 5 | extérieur ou nul | 1,26-1,35 | 1042/1320 | 802/1025 | 44/55 |
| 6 | extérieur moins de 1,5 | 1,36-1,49 | 347/470 | 270/370 | 48/62 |
| 7 | victoire domicile | 1,36-1,49 | 531/743 | 293/408 | 58/76 |
| 8 | extérieur ou nul | 1,50-1,79 | 270/388 | 121/172 | 17/20 |

## Limite à connaître
Les scénarios ont été retenus en regardant ces trois périodes, BetPawa compris : ces taux sont donc plus beaux que ce qui est attendu. Une sélection plus
large, choisie sans BetPawa, a fait 72,3 % à 1,26-1,35 et 66,7 % à 1,36-1,49, soit ce que les cotes promettaient. Seuls les vrais résultats, comptés à part
et comparés aux « attendus », diront si les scénarios font mieux.

## Fichiers
`moteur_opportunites/regle.py`, `suivi.py`, `scenarios.json`, `chances.json`, `pronostics_opportunites.html`, `archetype_moteurs.js` (mode
« opportunites »), `moteurs.yml`, `tests/test_moteur_opportunites.py`, étude `etudes/opportunites_2027_01/`. Changer un scénario = décision de Patrick.
