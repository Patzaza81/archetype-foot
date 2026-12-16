# Étude « écart au classement » + profil (Patrick, 15/12/2026)

Demande de Patrick : « On va intégrer un paramètre important dans l'analyse des pronostics, avec Analyse Verdict comme moteur test.
1. On calcule l'écart de points au classement entre les deux équipes ; on le teste sur un grand échantillon pour voir ce que l'on peut tirer.
2. On prend le profil de chaque équipe (moyenne de buts marqués et encaissés par match), on compare avec des équipes qui ont le même
profil, on tire les conclusions. » Exemple de la carte : Persija – Madura Utd (Indonésie, Ligue 1, 17/12/2026).

**C'est une ÉTUDE sur des matchs passés (rejeu)**, pas un bilan de pronostics gelés. Rien n'est branché : aucun onglet, aucun moteur,
aucun ticket ne lit ce paramètre. L'intégrer = décision de Patrick (options en fin de document).

## Données et méthode

- Code : `etudes/ecart_classement_2026_12/construire.py` (table d'étude), `analyse.py` (calculs) ; résultats complets :
  `etudes/ecart_classement_2026_12/resultats.json`.
- Football-Data, 22 championnats, saisons 2005-06 à 2026-27 (jusqu'au 14/12/2026) : 165 497 matchs ; 138 735 où chaque équipe a joué
  au moins 6 matchs (le classement a un sens).
- **Classement avant le match** reconstruit avec les seuls matchs de la même saison et de la même division joués à une date antérieure
  (anti-fuite). Les retraits de points administratifs ne sont pas dans Football-Data.
- **Écart** : brut (points de l'équipe qui reçoit − points de celle qui se déplace) et **par match joué** (points par match de l'une −
  de l'autre). Le brut dépend de la journée (12 points d'écart à la 8e journée ≠ à la 30e) : l'écart par match est la bonne mesure.
- **Profil** = celui de la carte d'Analyse Verdict : 10 derniers matchs de la saison au même lieu (5 minimum), buts marqués, encaissés,
  points par match ; « force du profil » = (marqués − encaissés de l'équipe qui reçoit, à domicile) − (marqués − encaissés de celle qui
  se déplace, à l'extérieur).
- **Deux périodes** : apprentissage 2005-06 → 2015-16, vérification 2016-17 → 2026-27 (jamais vue pendant l'apprentissage).
- Cotes Football-Data (moyenne de clôture, sans marge) : **évaluation seulement** (décision du 19/10/2026) ; elles servent à savoir si le
  marché connaît déjà l'information, jamais à faire un pronostic.

## Volet 1 — l'écart de points au classement, seul

Réussite selon l'écart de points PAR MATCH (équipe qui reçoit − équipe qui se déplace), période de vérification 2016-2026 :

| Écart par match | Matchs | Victoire dom. | Nul | Victoire ext. | X1 | X2 | +1,5 | +2,5 | −3,5 |
|---|---|---|---|---|---|---|---|---|---|
| ≤ −1,0 | 4 072 | 20,2 | 22,1 | 57,8 | 42,2 | 79,8 | 77,1 | 53,4 | 69,6 |
| −1,0 à −0,6 | 7 683 | 28,8 | 26,5 | 44,7 | 55,3 | 71,2 | 74,7 | 50,1 | 72,2 |
| −0,6 à −0,3 | 9 725 | 34,0 | 28,2 | 37,9 | 62,1 | 66,0 | 73,3 | 48,6 | 73,6 |
| −0,3 à −0,1 | 8 178 | 39,8 | 29,2 | 31,1 | 68,9 | 60,2 | 74,0 | 48,0 | 73,3 |
| −0,1 à +0,1 | 8 447 | 42,8 | 29,1 | 28,0 | 72,0 | 57,2 | 73,2 | 47,2 | 74,3 |
| +0,1 à +0,3 | 7 908 | 46,9 | 27,3 | 25,8 | 74,2 | 53,1 | 73,7 | 48,5 | 74,0 |
| +0,3 à +0,6 | 9 273 | 51,7 | 25,7 | 22,6 | 77,4 | 48,3 | 75,0 | 50,5 | 71,8 |
| +0,6 à +1,0 | 6 869 | 60,2 | 22,3 | 17,5 | 82,5 | 39,8 | 76,9 | 54,0 | 70,0 |
| ≥ +1,0 | 4 397 | 72,2 | 17,6 | 10,3 | 89,7 | 27,8 | 80,9 | 59,7 | 62,4 |

Constats (mêmes chiffres à 1-2 points près sur 2005-2016) :
1. **L'écart au classement trie très fortement le résultat 1X2** : la victoire à domicile passe de 20 % à 72 %, le X1 de 42 % à 90 %.
2. **Le nul est le plus fréquent quand les équipes sont proches** (29 %) et tombe à 18 % quand l'écart est grand.
3. **Les buts bougent peu**, et seulement aux extrêmes : un grand écart (≥ 1,0 point par match, dans un sens ou l'autre) donne plus de
   buts (+1,5 à 77-81 %, −3,5 à 62-70 %). Entre −0,6 et +0,6, rien ne change.
4. **L'écart brut doit se lire avec la journée** : 12 à 20 points d'avance donnent 70 % de victoires à domicile entre les journées 6 et 12,
   62 % entre 13 et 24, 56 % à partir de la 25e.

## Volet 2 — le profil, et ce que le classement ajoute

Pat sélection teste déjà le profil de la carte sur les matchs passés du même profil (`docs/PAT_SELECTION.md`). La question utile est donc :
**le classement apporte-t-il quelque chose EN PLUS du profil ?**

Modèle appris sur 2005-2016, jugé sur 2016-2026 (56 986 matchs), perte logarithmique (plus bas = meilleur) :

| Marché | Profil seul → profil + classement | Gain |
|---|---|---|
| Victoire dom. / X2 | 0,654 → 0,642 | **1,9 %**, certain |
| Victoire ext. / X1 | 0,584 → 0,573 | **1,9 %**, certain |
| Nul | 0,5727 → 0,5724 | aucun gain utile |
| +1,5 / +2,5 / −3,5 / les deux marquent | — | **aucun** gain |

**À profil égal, l'écart au classement change complètement le 1X2.** Profils très favorables à l'équipe qui reçoit (force ≥ 2,0, comme
Persija – Madura Utd), 2005-2026 :

| Écart par match | Matchs | Victoire dom. | X1 | +1,5 |
|---|---|---|---|---|
| < +0,1 | 733 | 51,0 | 76,8 | 77,2 |
| +0,1 à +0,5 (Persija – Madura : +0,36) | 2 300 | 54,9 | 79,7 | 74,5 |
| +0,5 à +1,0 | 4 590 | 64,4 | 86,3 | 78,1 |
| ≥ +1,0 | 4 229 | 77,9 | 92,3 | 81,9 |

Exemple de la carte : Persija marque 2,7 et encaisse 0,6 chez lui (7 victoires sur 7), Madura Utd marque 1,0 et encaisse 1,3 dehors.
Le profil seul crie « victoire Persija ». Mais au classement, Persija (29 pts en 14 matchs) n'a que 5 points d'avance sur Madura
(24 pts en 14 matchs). Les matchs passés de ce type n'ont fini en victoire à domicile que 55 fois sur 100, contre 78 quand le
classement confirme le profil (≥ 1 point par match d'écart).

**Signaux contraires** (profil favorable à l'équipe qui reçoit, force ≥ 1,0, mais l'autre est devant au classement) : victoire à
domicile 42 % au lieu de 62 % quand les deux vont dans le même sens. **Le classement corrige le profil**, et pas l'inverse.

## Ce que la cote sait déjà (la limite)

À cote égale, l'écart au classement **n'ajoute presque rien** : le marché le connaît déjà.
- Gain en plus de la cote (même modèle, même période) : 0,02 à 0,03 % sur le 1X2, **non distinct de zéro** ; rien sur les buts.
- Simulation à la manière d'Analyse Verdict (profil favorable au pari, cote ≥ 1,26) : la réussite monte bien avec l'écart (victoire
  domicile 40 % → 67 %, X1 62 % → 73 %), mais elle **suit la probabilité de la cote** à 0-3 points près, dans les deux périodes.
  Le petit surplus au-dessus de la cote existe aussi sans écart au classement (favoris un peu sous-estimés par la cote moyenne).

**Conclusion** : l'écart au classement est un excellent **filtre de réussite** pour les marchés 1X2 et double chance, surtout
pour corriger un profil trompeur, mais il ne donne **pas d'avantage sur la cote**. En l'ajoutant, on gagnera des pronostics plus
sûrs, en moins grand nombre et à des cotes plus basses. Il n'aide pas les marchés de buts, sauf aux écarts extrêmes.

## Décision de Patrick (15/12/2026) : intégré à la matrice de Pat sélection

« On tient un paramètre décisif, on doit l'intégrer à ma matrice des marchés victoire, double chance et combos ; un pourcentage acceptable
par marché ; rien ne doit être inventé. » Puis : 70 % pour chaque marché. Les options A / B / C ci-dessous ne sont pas retenues.

Rejeu de la matrice Buts :
- Ajouter l'écart comme condition de recherche des matchs passés (même écart à 0,1 ou 0,2 près, ou écart « au moins aussi marqué ») ne
  change presque rien : les victoires retenues font 61 à 64 % dans tous les cas (12 000 matchs tirés de 2016-2026).
- En revanche, parmi les pronostics de la matrice, l'avance au classement sépare nettement ceux qui gagnent : d'où l'onglet « Classement »
  (avance minimum par marché, `etudes/ecart_classement_2026_12/seuils.py` ; règle et chiffres : `docs/PAT_SELECTION.md`).
- Persija – Madura Utd (16/12/2026, avance +0,4) : victoire refusée (jamais validée), X1 + plus de 1,5 refusé (+0,6 exigé),
  X1 + moins de 4,5 validé (+0,1 exigé).

## Test sur les vrais pronostics d'Analyse Verdict (15/12/2026)

Demande de Patrick : tester d'abord sur les anciens matchs d'Analyse Verdict avant tout affichage. `etudes/ecart_classement_2026_12/bilan_verdict.py`
(résultats `bilan_verdict.json`) : pronostics gelés avant le coup d'envoi (journal des sélections, tous onglets, un même pronostic compté
une fois), matchs terminés du 12/11 au 14/12/2026, 1 149 matchs. Avance calculée avec les seuls matchs joués avant chaque match.
Période courte (un mois) : résultats à lire avec prudence.

| Marché | Tous | Avance minimum de l'onglet Classement : gardés / écartés | Avance +1,0 et plus |
|---|---|---|---|
| Victoire domicile | 54,0 % (637) | jamais validée | 64,2 % (120) |
| X1 + plus de 1,5 | 61,5 % (439) | 62,3 % (239) / 60,5 % (190) | 68,5 % (89) |
| Double chance X1 | 71,6 % (363) | 72,1 % (283) / 71,0 % (69) | 72,7 % (11) |
| X1 + moins de 4,5 | 72,8 % (272) | 73,2 % (254) / 66,7 % (18) | 78,3 % (92) |
| Double chance X2 | 65,3 % (75) | 66,7 % (6) / 65,2 % (69) | 80,0 % (25, pour l'extérieur) |

Constat : avec les avances minimum apprises sur Football-Data, **pas de progrès réel** sur les pronostics d'Analyse Verdict (gardés et
écartés réussissent presque autant). Seule une très grande avance (+1,0 point par match et plus) fait mieux, mais ce seuil a été repéré
en regardant ces mêmes résultats et la progression n'est pas régulière (la tranche +0,6 à +0,9 fait moins bien que +0,3 à +0,5) :
rien n'est prouvé. L'onglet « Classement » n'est pas mis en ligne (branche non fusionnée).

## Décision de Patrick (16/12/2026) : règle unique +1,0, en ligne, reprise par Robustes

Tous marchés sauf la victoire domicile (mêmes pronostics, même période), par palier d'avance (partie `regle_unique` de `bilan_verdict.json`) :
+0,8 et plus 69,7 % (478 paris, −2,2 %), **+0,9 72,6 % (380, +1,6 %)**, +1,0 73,9 % (330, +3,8 %), +1,2 75,5 % (204, +6,2 %),
+1,5 79,3 % (92, +11,7 %) ; moins de +1,0 : 65,8 % (938, −6,7 %) ; avance contre l'équipe choisie (−0,5 ou moins) : 61,1 % (18, −17,3 %).
Deux moitiés : gardés 77,0 % puis 72,1 %. Victoire domicile à +1,0 ou plus : 64,2 % (120, −7,0 %).

Règle adoptée : **+1,0 point par match d'avance au moins** pour la double chance X1 / X2 et les combinés X1 ; **victoire domicile jamais
validée**. +0,9 est le premier palier au-dessus des 70 % de Patrick ; +1,0 garde une marge. Appliquée à l'onglet Classement (remplace les
avances par marché) et à l'onglet Robustes (épreuve 7), où la victoire domicile reste comme avant, sans cette épreuve (Patrick, 16/12/2026). Limites : un mois, et le palier vient de ces mêmes résultats ; la confirmation
viendra des journaux gelés à partir du 16/12/2026. Détail : `docs/PAT_SELECTION.md`.

## Options proposées avant la décision (non retenues)

Le classement des matchs à venir existe déjà : `cache_classement.json` (54 championnats, Matchendirect ; points et matchs joués de
chaque équipe, ex. Indonésie : Persija 29 pts / 14 j, Madura Utd 24 pts / 14 j). Options :
- **A — affichage seul** : l'écart (brut + par match) et la réussite historique de sa tranche sur la carte. Rien d'autre ne change.
- **B — mode test (comme le filtre du championnat sur le −3,5)** : décision « confirmé / contraire » gelée avant le coup d'envoi sur
  les pronostics victoire, X1, X2 de tous les onglets ; bilan réel gardés / écartés à part ; rien n'est retiré.
- **C — filtre actif** : un pronostic 1X2 / double chance n'est gardé que si le classement ne le contredit pas (seuil à fixer sur
  l'étude, puis jugé sur le bilan réel).

## Test sur les marchés de buts et « les deux équipes marquent » (16/12/2026)

Demande de Patrick : tester la même règle (+1,0) sur les buts et les deux équipes marquent. `etudes/ecart_classement_2026_12/bilan_buts.py`
(résultats `bilan_buts.json`) : mêmes vrais pronostics gelés d'Analyse Verdict, du 12/11 au 14/12/2026, 1 254 matchs. Marché de buts du
match : écart au classement dans un sens ou dans l'autre ; marché de buts d'une équipe : avance comptée pour cette équipe.

| Marché | Écart +1,0 et plus | Écart moins de +1,0 | Deux moitiés (écart +1,0 et plus) |
|---|---|---|---|
| Plus de 2,5 buts | 73,3 % (90, +7,2 %) | 58,9 % (268, −10,6 %) | 82,9 % puis 65,3 % |
| Les deux équipes marquent | 62,4 % (93, −0,4 %) | 56,3 % (357, −14,6 %) | 63,8 % puis 60,9 % (écartés 61,5 % en 2ᵉ moitié) |
| Moins de 3,5 buts | 70,8 % (24) | 74,1 % (301) | aucun effet (un peu moins bien) |
| Plus de 1,5 buts | 84,6 % (13) | 76,7 % (116) | trop peu de paris |
| Moins de 2,5 buts | 54,5 % (22) | 51,1 % (90) | perd partout |
| Domicile plus de 1,5 (avance du domicile) | 70,8 % (48, +0,8 %) | 52,1 % (188, −9,4 %) | 66,7 % puis 74,1 % |

Constat : les deux équipes marquent n'atteint jamais 70 % et l'effet disparaît sur la 2ᵉ moitié ; le moins de 3,5 n'en profite pas.
Le plus de 2,5 et le « domicile plus de 1,5 » montrent un vrai écart, mais le plus de 2,5 retombe à 65 % sur la 2ᵉ moitié. Rien n'est
appliqué : décision de Patrick.

## Marché « l'équipe qui reçoit marque » (+0,5 but du domicile, 16/12/2026)

Demande de Patrick. Étude de marché (pas un bilan de moteur) : Football-Data 2005-2026 (138 735 matchs, 6 matchs joués minimum) et
archive BetPawa (vraies cotes, 3 649 matchs terminés du 28/09 au 14/12/2026).
- Football-Data : l'avance trie très bien, et de façon stable (2005-16 / 2016-26) : avance < −1,0 62 %, 0 à +0,4 79 %, +0,5 à +0,9 84 %,
  +1,0 à +1,4 89 %, +1,5 et plus 93-96 %. À cote 1X2 égale, l'avance n'ajoute que 1 à 2 points : la cote le sait déjà.
- BetPawa : avec +1,0 d'avance ou plus, le domicile marque 86-93 % du temps, mais sa cote moyenne est de 1,09 à 1,12 (jamais jouable à
  1,26). Aux cotes de 1,26 ou plus : 11 matchs seulement en deux mois et demi avec +1,0 d'avance (63,6 %, −15,9 %), contre 1 353 en
  dessous (66,9 %, −5,7 %). Vrais pronostics d'Analyse Verdict sur ce marché : 45 paris, 2 avec +1,0 d'avance.
Conclusion : la règle ne donne rien d'exploitable sur ce marché ; rien n'est appliqué.
