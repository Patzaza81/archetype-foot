# Moteur Opportunités (Patrick, 01/01/2027)

Moteur AUTONOME fondé sur l'étude du 01/01/2027 : détecter les paris à fort taux de réussite avec une cote conséquente. Il ne lit aucun autre moteur et
ne fabrique aucun ticket (une première version ajoutait 95 scénarios, le plus de 1,5 de Catégories et des tickets : refusée par Patrick le jour même).

## Règle
1. Sept scénarios figés (`scenarios.json`) : trois conditions, un marché, cote BetPawa de 1,26 à 1,35. Validés par Patrick le 01/01/2027 au soir.
2. Minimum : 4 matchs au même lieu, 6 sur la saison, 30 dans le championnat.
3. Un pari par match : la plus forte chance, calculée sur les cotes BetPawa sans leur marge (`chances.json`, appris sur 121 847 matchs).
4. Combinés : la cote relevée doit être cohérente avec les cotes « 1 et total » et « nul et total » (`regle.cote_sure`), certains relevés étant faux.

| N° | Pari | Test honnête | 2005-2018 | 2019-2026 | BetPawa fin 2026 |
|---|---|---|---|---|---|
| 1 | domicile ou nul | 361/486 (74,3 %) | 518/638 | 191/237 | 26/32 |
| 2 | moins de 3,5 buts | 377/482 (78,2 %) | 530/666 | 264/336 | 23/25 |
| 3 | domicile moins de 2,5 | 374/512 (73,0 %) | 320/409 | 160/204 | 29/32 |
| 4 | pas de match nul | 507/683 (74,2 %) | 421/525 | 340/434 | 50/57 |
| 5 | extérieur ou nul | 510/668 (76,3 %) | 1042/1320 | 802/1025 | 44/55 |
| 6 | domicile ou nul + moins de 4,5 | 315/407 (77,4 %) | 711/869 | 327/415 | 14/17 |
| 7 | domicile ou nul + plus de 1,5 | 258/336 (76,8 %) | 396/481 | 152/201 | 20/21 |

**Test honnête** = la même méthode rejouée de 2013 à 2026 : scénarios choisis avec les saisons d'avant seulement, joués sur la suivante. C'est le taux à
attendre (environ 75 %). Les autres colonnes ont servi au choix : elles sont trop belles. Dans la base historique, seules les cotes de victoire et de plus
de 2,5 buts sont réelles ; les autres sont calculées au prix habituel de BetPawa.

Testés et non retenus : extérieur moins de 1,5 et victoire domicile à 1,36-1,49, extérieur ou nul à 1,50 et plus, 12 + plus de 1,5 (75,4 %),
X2 + moins de 4,5 (70,9 %), X2 + plus de 1,5 (67,9 %), 12 + moins de 4,5 (64,6 %), double chance + moins de 3,5 (coté vers 1,45, environ 70 %).

## Deux onglets (Patrick, 01/01/2027)
« **Filtre resserré** » = les sept scénarios, trois conditions sur trois (inchangé). « **Filtre léger** » = deux conditions sur trois AU MOINS, même bande de
cote, un pari par match : un pari qui remplit les trois conditions est donc dans les DEUX onglets (Patrick). À deux conditions, quatre marchés seulement
(`scenarios.json`, `leger`) : X1, X2, moins de 3,5, X1 + moins de 4,5 ; écartés : 12 (73 %), X1 + plus de 1,5 (71-72 %), domicile moins de 2,5 (61-71 %).
**Note minimum 72** pour les paris à deux conditions (`note_min`, note affichée ; Patrick, 01/01/2027) ; les paris à trois conditions ne sont pas concernés.
Étude de l'onglet, note minimum comprise : 23748/31267 (76,0 %) de 2005 à 2026, 7674/10045 (76,4 %) depuis 2019, 667/846 (78,8 %) sur BetPawa fin 2026 ; choix
faits sur ces mêmes matchs : environ 75 % à attendre. Journal : champ `leger` gelé seulement pour les matchs sans pari resserré (`suivi.vue_legere`) ; chaque
onglet a son bilan réel.

**Une limite par marché ? Testé, non retenu** (`marche.py`, limites apprises sur les saisons d'avant, jouées sur la suivante, 2013-2026) : à nombre de paris
égal, 11418/15168 (75,3 %) par marché contre 11425/15168 (75,3 %) avec une note unique ; plus sévère, 7981/10507 (76,0 %) contre 7977 (75,9 %), puis 6743/8851
(76,2 %) contre 6753 (76,3 %). La note est déjà calculée avec une formule propre à chaque marché.

## Ordre de la page et note (Patrick, 01/01/2027)
Les matchs sont rangés par jour et par heure, pour valider vite un ticket ; la note est affichée sur la carte et ne change pas l'ordre. Note = chance
estimée du pari. Choisie sur le
test honnête (un pari par match, 2013-2026) : note de 76 et plus 681/869 (78,4 %), 74 à 76 908/1190 (76,3 %), moins de 74 1058/1445 (73,2 %). Le taux du
scénario ne range pas les paris (2015-2026 : tiers du haut 76,2 %, tiers du bas 77,0 %) : non utilisé. Sur BetPawa fin 2026 (226 paris), aucun ordre visible.

## Fichiers
`moteur_opportunites/regle.py`, `suivi.py`, `scenarios.json`, `chances.json`, `pronostics_opportunites.html`, `archetype_moteurs.js` (mode
« opportunites »), `moteurs.yml`, `tests/test_moteur_opportunites.py`, étude `etudes/opportunites_2027_01/`. Changer un scénario = décision de Patrick.
