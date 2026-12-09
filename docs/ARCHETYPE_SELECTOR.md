# ARCHETYPE Selector : sélecteur expérimental au-dessus des moteurs (09/12/2026)

Branche `selector/archetype-selector` : main (`a82fb39`) plus l'audit `audit/ticket-accord` (`72a9d72`). **Rien en production** : aucun
moteur, aucune page et aucun workflow ne sont modifiés ; le sélecteur n'est branché sur rien.

- Code : `archetype_selector/`
- Tests : `tests/test_archetype_selector.py` (17 tests)
- Étude reproductible : `etudes/selector_2026_12/`
- Résultats complets : `resultats_rejeu.json`, `resultats_reel.json`

## 1. Ce que fait le sélecteur

1. **Il lit les sorties de tous les moteurs** sans en appeler ni en modifier aucun :
   - Verdict (TIENT, TIENT AVEC RÉSERVE, NE TIENT PAS) ;
   - Sigma, Élites, Catégories, Best sélection, Omega, Sigma Europe.
2. **Il normalise les marchés** (`marches.py`). Un pari est défini par l'ensemble des scores qui le font gagner, de 0-0 à 10-10. Les paris identiques sont ainsi reconnus quel que soit leur nom. Par exemple, `handicap_0.5|domicile` (Sigma), `double_chance_1x` (Élites) et `1N` (Verdict) sont le même pari. Il garde alors la **meilleure cote BetPawa** parmi les marchés équivalents.
3. **Il regroupe par pari réel** (`candidats.py`). Pour chaque match et chaque pari, il retient :
   - les moteurs qui le proposent ;
   - le nombre de moteurs d'accord ;
   - les moteurs qui proposent un pari incompatible (aucun score gagnant commun) ;
   - l'avis « ne tient pas » de Verdict.

   **Un désaccord n'élimine rien** : c'est une variable du modèle.
4. **Il estime la probabilité de réussite** (`modele.py`). C'est une régression logistique sur le prix BetPawa, le marché, chaque moteur, l'accord et le désaccord.
   - Tous les effets, sauf le prix, sont tirés vers zéro.
   - La force de ce rappel est choisie par **validation chronologique** : on apprend sur les saisons d'avant et on mesure sur la suivante, trois fois.
   - Un effet qui ne se répète pas d'une période à l'autre est donc effacé. C'est ce qui fait primer la performance répétée sur l'accord ponctuel.
5. **Il classe chaque jour tous les pronostics jouables** (cote de 1,26 ou plus), **un seul par match**, du plus probable au moins probable (`selecteur.py`).
6. **Il retient seulement ceux qui sont aussi fiables que le meilleur moteur seul.** Aucun chiffre n'est fixé à la main :
   - **Référence :** la réussite du moteur seul qui a la plus haute borne basse de Wilson sur les saisons de validation. La borne basse évite de suivre un petit échantillon chanceux.
   - **Seuil :** la probabilité estimée à partir de laquelle la réussite réelle passée atteint cette référence. Elle est mesurée par une calibration isotonique, sans paramètre.
   - **Volume :** aucun nombre imposé. Un jour sans pronostic au-dessus du seuil affiche : « Aucune sélection retenue : aucun pronostic du jour n'atteint la fiabilité du meilleur moteur seul. »

Commande du jour : `python -m archetype_selector classement --jour AAAA-MM-JJ` écrit `data/selector/classement.json`.

Elle produit le classement complet, avec pour chaque pronostic : rang, probabilité, cote, moteurs d'accord, moteurs opposés, et la mention retenu ou non.

## 2. Tests chronologiques

| Test | Données | Cotes | Séparation |
|---|---|---|---|
| Rejeu saison par saison | 15 saisons Football-Data (2011-12 → 2025-26), 956 788 pronostics | reconstruites | tout est appris sur les saisons d'avant, puis gelé pour la saison testée |
| Réel A (transfert) | journaux gelés des moteurs, 27/10 → 08/12/2026, 6 949 pronostics réglés | **vraies BetPawa** | modèle et seuil appris sur le rejeu (jusqu'à 2025-26), appliqués tels quels |
| Réel B (réel seul) | mêmes journaux | **vraies BetPawa** | tout réappris jusqu'au 22/11, gelé, joué du 23/11 au 08/12 |

Le rejeu s'arrête le 03/09/2026 et les journaux commencent le 27/10/2026 : aucun match commun.

## 3. Résultats : sélecteur contre chaque moteur seul

### Rejeu 2011-12 → 2025-26 (règles gelées chaque saison)

| | Réussite | Paris | Par jour | Wilson | Cote moyenne |
|---|---|---|---|---|---|
| **Sélecteur** | **74,9 %** | 53 933 | 17,5 | 74,6 % | 1,27 |
| Sigma | 73,9 % | 49 110 | 16,6 | 73,5 % | 1,29 |
| Élites | 75,7 % | 2 018 | 1,8 | 73,8 % | 1,30 |
| Verdict TIENT | 68,3 % | 382 582 | 117 | 68,1 % | 1,39 |
| Catégories | 69,6 % | 64 291 | 21,1 | 69,2 % | 1,38 |
| Best sélection | 69,6 % | 27 532 | 9,1 | 69,0 % | 1,38 |

**Mêmes matchs.** Sur les matchs où le moteur et le sélecteur ont chacun un pronostic :

| Moteur | Matchs | Moteur | Sélecteur |
|---|---|---|---|
| Sigma | 36 655 | 74,2 % | 74,9 % |
| Élites | 1 597 | 76,0 % | 77,5 % |
| Verdict TIENT | 53 450 | 69,0 % | 74,9 % |
| Catégories | 29 961 | 70,2 % | 75,1 % |
| Best sélection | 18 868 | 70,3 % | 75,3 % |

**Même volume chaque jour.** Le sélecteur prend ses N premiers pronostics, N étant le volume du moteur ce jour-là :

| Moteur | Moteur | Sélecteur |
|---|---|---|
| Sigma | 73,9 % | 74,9 % |
| Élites | 75,7 % | 77,0 % |
| Best sélection | 69,6 % | 75,2 % |
| Catégories | 69,6 % | 75,0 % |

**Par période.**

| Période | Contamination | Sélecteur | Meilleur moteur à volume comparable (Sigma) |
|---|---|---|---|
| 2011-16 | Catégories réglée sur ces saisons | 75,1 % (15/jour) | 73,7 % |
| **2017-20** | **aucun moteur rejoué réglé dessus** | **74,5 %** (22,7/jour) | 73,2 % |
| 2021-25 | Sigma et Élites réglés sur ces saisons | 75,2 % (16,3/jour) | 74,7 % |

**Stabilité.**
- **Par saison :** 73,1 / 75,6 / 75,2 / 75,1 / 75,7 / 75,5 / 75,0 / 74,9 / 74,1 / 73,8 / 76,0 / 75,6 / 75,0 / 73,3 / 76,1 %. Aucune saison sous 73 %.
- **Par championnat :** le plus faible, avec 200 pronostics ou plus, est la Bundesliga, à 73,2 %.
- **Par marché :** de 73,4 % (handicap +1,5 extérieur) à 77,8 % (X2).
- **Jours sans sélection :** 189 sur 3 263 (5,8 %).

**Volume et réussite.** Prendre les k premiers pronostics de chaque jour donne :

| k | 1 | 2 | 3 | 5 | 8 | 12 | 20 |
|---|---|---|---|---|---|---|---|
| Réussite | 76,2 % | 76,4 % | 75,9 % | 75,6 % | 75,0 % | 74,7 % | 74,5 % |

Le classement sait donc ordonner, mais l'écart entre le haut et le bas reste faible.

### Réel, vraies cotes BetPawa

| Test | Sélecteur | Par jour | Wilson | IC 95 % (jours) | Cote |
|---|---|---|---|---|---|
| A, toute la période | **75,6 %** sur 710 | 22,9 | 72,3 % | 72,1-78,2 % | 1,27 |
| A, après le 23/11 | 76,6 % sur 448 | 28 | 72,4 % | 72,6-79,1 % | 1,27 |
| B, test après le 23/11 | 74,7 % sur 789 | 49 | 71,5 % | 71,3-78,8 % | 1,28 |

Moteurs seuls sur la même période de test (après le 23/11) :

| Moteur | Réussite | Paris | Cote |
|---|---|---|---|
| Verdict TIENT | 68,0 % | 2 205 | 1,40 |
| Catégories | 70,5 % | 701 | 1,41 |
| Omega | 66,8 % | 1 246 | 1,43 |
| Sigma | 69,2 % | 26 | — |
| Élites | 60,0 % | 5 | — |
| Sigma Europe | 33,3 % | 3 | — |

Mêmes matchs (test B), moteur contre sélecteur :

| Moteur | Matchs | Moteur | Sélecteur |
|---|---|---|---|
| Verdict | 771 | 69,0 % | 74,7 % |
| Catégories | 364 | 70,8 % | 74,7 % |
| Omega | 639 | 68,2 % | 75,0 % |
| Sigma | 20 | 68,0 % | 75,0 % |

## 4. D'où vient le gain (à lire avant toute décision)

**Le sélecteur ne bat pas la cote, et ce n'est pas son but.** Sa réussite est celle du témoin « la cote seule » à 0,1 point près (74,9 % contre 75,0 % en rejeu). Son gain sur les moteurs vient de trois choses :

1. **Le choix du pari le plus probable de chaque match, parmi tous les moteurs.** Les moteurs proposent souvent des paris à 1,35-1,45 ; le sélecteur prend l'option jouable la plus sûre (cote moyenne 1,27).
2. **La normalisation.** Un même pari sous plusieurs noms donne la meilleure cote BetPawa disponible, et compte une seule fois.
3. **Un seuil appris.** Il écarte les jours et les paris sous la fiabilité du meilleur moteur.

**Accords et désaccords.** Ils pèsent peu : la validation chronologique les efface presque.
- Seule exception régulière : la combinaison **Sigma + Élites + Verdict**. Elle fait +3,1 points au-dessus de la cote, positifs 11 saisons sur 15, mais sur seulement 564 pronostics, et Élites a été réglé sur 2021-26.
- Un désaccord coûte environ 1 à 2 points.

## 5. Limites constatées

- **Cotes du rejeu reconstruites.** Seuls les journaux réels portent les vraies cotes, et ils ne couvrent que six semaines.
- **Données manquantes par moteur.**
  - Omega : aucun rejeu, journal réel seulement. Il entre dans le modèle avec un effet nul.
  - Sigma Europe : coupes d'Europe absentes de la base, et 3 pronostics réglés en réel.
  - Best sélection : pas de journal réel ; elle n'est évaluée qu'en rejeu.
- **Échantillons réels trop petits** pour juger Sigma (26), Élites (5) et Sigma Europe (3) en production.
- **Contamination des paramètres.**
  - Sigma et Élites ont été réglés sur 2021-26. Quand ces saisons servent de validation (tests 2023 et 2024), la pénalité choisie devient faible, et 2024 tombe à 73,3 %, la pire saison. La période propre 2017-20 est la référence.
  - Verdict utilise des règles et un modèle xG appris sur le flux de 2026.
  - La matrice de Best sélection a été réglée sur des résultats réels de 2026.
- **Validation peu sensible à la pénalité.** Les pertes de validation varient à la 5e décimale. Les effets des moteurs ne sont pas mesurables au-delà de la cote, d'où des pénalités très fortes (jusqu'à la plus forte de la grille dans le test B).
- **La référence dépend des moteurs présents.** En réel seul (B), Sigma est trop rare : Verdict devient la référence (68,3 %), donc le seuil est plus bas et le volume plus grand (49 par jour). Le modèle de production garde la référence du rejeu : Sigma, 74,2 %, seuil 0,738.

## 6. Avant toute mise en production

1. Faire tourner `python -m archetype_selector classement` chaque jour, et geler son classement avant les matchs, comme les autres moteurs.
2. Comparer sur ces jours réels, gelés, le sélecteur à chaque moteur. C'est le seul test sans aucune contamination ni cote reconstruite.
3. Décider ensuite, avec Patrick, s'il remplace ou complète le Ticket Accord.
