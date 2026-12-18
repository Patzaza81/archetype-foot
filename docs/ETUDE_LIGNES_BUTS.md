# Étude : la bonne ligne de buts des combos double chance (+1,5 / −3,5 / −4,5) — 18/12/2026

Demande de Patrick : savoir le nombre de buts adéquat et le meilleur choix pour nos combos. Scripts : `etudes/lignes_buts_2026_12/`.
Données : 4 464 matchs joués de l'archive (28/09-17/12/2026), favori = celui de Sigma/Trident (900 matchs) sinon celui de BetPawa ;
recherche jusqu'au 28/11, contrôle sur le 29/11-16/12 jamais vu ; cote BetPawa >= 1,26.

1. **BetPawa estime déjà bien les buts.** Un modèle avec toutes les statistiques des équipes ne prévoit pas mieux ces combos que les cotes
   BetPawa sans marge (log-loss égal sur le contrôle) et ne trouve pas d'erreurs de prix qui tiennent.
2. **La ligne seule plafonne vers 70 %.** Mêmes matchs, contrôle : toujours +1,5 61 % ; toujours −3,5 56 % ; toujours −4,5 69 % ; ligne la plus
   probable selon BetPawa 70 %. Sur les vrais combos gelés de l'onglet Catégories (432 paris, 25/11-16/12) : 68,3 % tels quels, 66,2 % en
   prenant la ligne la plus probable : changer la ligne n'aide pas.
3. **Pourquoi.** Dans les combos réels de Catégories, chaque partie est juste 74 à 92 % du temps, mais les deux ensemble 59 à 72 % : les pertes
   viennent à moitié du résultat, à moitié des buts.
4. **Recherche de conditions** (deux conditions sur 687, quatre lignes) : les 10 meilleures tombent sur le contrôle à 75 % (+1,5), 71 % (−4,5),
   63 % (+2,5), 52 % (−3,5). Une seule piste nette : double chance + plus de 1,5 quand l'adversaire fait 40 % de nuls ou plus à son lieu et
   que BetPawa donne au nul 21,9 % ou moins : 16/18, 19/22, puis 23/27 (85 %) sur le contrôle (une condition parmi plusieurs centaines de
   milliers : à confirmer).
5. **Conclusion.** La réussite vient du choix du MATCH (scénarios de l'onglet Trident + Sigma : 80-81 %), pas de la ligne : par défaut −4,5 est la
   ligne la plus stable, +1,5 la moins stable.

## Deuxième étude (18/12/2026, demandée par Patrick : la première « pas assez convaincante »)
Scripts : `hist.py`, `feat.py`, `model.py`, `biais.py` (même dossier). 4 711 matchs joués, buts SEULS (sans la double chance).
1. **Statistiques d'équipes corrigées par la force des adversaires** (buts marqués moins ce que l'adversaire encaisse d'habitude, buts
   encaissés moins ce qu'il marque d'habitude, xG quand il existe, 10 derniers matchs au même lieu) -> modèle de Poisson appris jusqu'au 28/11.
   Sur le contrôle (29/11-16/12, ~1 200 matchs), il prévoit MOINS bien que les cotes BetPawa sans marge (log-loss plus de 1,5 : 0,559 contre
   0,546 ; moins de 3,5 : 0,613 contre 0,602 ; moins de 4,5 : 0,438 contre 0,425) ; mélangé à la cote, il ne change presque rien.
2. **BetPawa se trompe sur certains combinés, toujours dans le même sens** (saison entière, cote 1,26 à 2,00, réel contre ce que dit la cote) :
   - pièges : double chance + moins de 2,5 (40 % contre 63 %), double chance + plus de 2,5 (47 % contre 60 %), 1X ou X2 + moins de 3,5 à
     cote 1,26-1,45 (46-49 % contre 73-74 %), pas de nul + moins de 3,5 ou 4,5 à cote basse (56-61 % contre 71-73 %) ; vrai sur les trois périodes ;
   - fidèles à leur cote : double chance + moins de 4,5 (1X 69 % contre 73 % à 1,26-1,45 ; 63 % contre 64 % à 1,46-1,70), moins de 3,5 seul,
     plus de 1,5 seul.
3. **Vrais paris gelés d'Analyse Verdict** (tous onglets) : 1X + moins de 4,5 = 74 % (251 paris à 1,26-1,45) et 75 % (76 paris à 1,46 et
   plus, la cote disait 65 %) ; 1X + plus de 1,5 = 66 % (338) et 53 % (246) ; X2 + plus de 1,5 = 79 % (28) ; X2 + moins de 4,5 = 79 % (67) à 1,26-1,45.
   Sur les 1X + plus de 1,5 de Catégories, le 1X + moins de 4,5 du même match aurait fait 64 % contre 56 %.
**Règle qui en sort** : pour un combo double chance, la ligne de buts est −4,5 ; jamais −2,5, jamais +2,5, jamais −3,5 à cote basse ;
le 1X + plus de 1,5 est notre combo faible.

## Troisième partie (18/12/2026) : le taux de réussite seul, la cote ne sert qu'au filtre de 1,26 (Patrick : « battre BetPawa n'est pas le but »)
Script `choix.py`. Favori des moteurs (581 matchs avec les trois lignes cotées 1,26 ou plus) et combos gelés de Catégories (266) :
toujours −4,5 : 72 % et 68 % ; toujours +1,5 : 62 % et 59 % ; toujours −3,5 : 58 % et 56 % ; ligne la plus sûre selon les buts des
équipes (modèle ajusté sur les adversaires) : 70 % et 66 %. Par buts attendus du match (2,2-2,5 / 2,5-2,8 / 2,8-3,1 / 3,1 et plus) :
−4,5 fait 74 / 70 / 69 / 74 %, toujours au-dessus de +1,5 (60 / 59 / 62 / 65 %) et de −3,5 (59 / 56 / 55 / 54 %), sur les trois périodes.
**Le −4,5 est la meilleure ligne quel que soit le nombre de buts attendu** ; le reste de la réussite se joue sur la double chance.
Sans filtre de cote (Patrick : la cote de 1,26 n'est pas nécessaire puisqu'on joue le combo ; script `choix2.py`) : favori des moteurs,
900 matchs : −4,5 69 %, +1,5 64 %, −3,5 54 %, ligne la plus sûre selon les buts des équipes 70 % ; Catégories, 355 matchs : 70 %, 62 %, 55 %, 69 %.
Par buts attendus : −4,5 devant jusqu'à 3,1 (70 / 70 / 69 % contre 58 / 61 / 64 %) ; à 3,1 et plus, +1,5 71 % contre −4,5 69 % (égalité selon les périodes).

## Quatrième partie (18/12/2026) : les vrais paris gelés des moteurs (Patrick : « utilise les données des autres moteurs »)
Script `moteurs.py`. Combos double chance + buts gelés avant le coup d'envoi, matchs terminés, 12/11-17/12/2026 : 1 293 paris sur 678 matchs
(Analyse Verdict : Catégories, Règles, Top 20, Étude ; Pat sélection : Buts, Buts + points, Robustes, Classement ; Sigma ; Élites).
- Tous moteurs : double chance + moins de 4,5 = 420/568 (74 %) ; double chance + plus de 1,5 = 448/722 (62 %).
- Moteur par moteur, le −4,5 est devant partout où les deux existent : Catégories 72 % contre 63 %, Étude 78 % contre 59 %, Top 20 77 % contre 68 %,
  Pat Buts 77 % contre 69 %, Pat Buts + points 69 % contre 60 % ; Sigma (−4,5 seul) 12/14, Robustes 9/9.
- Sur les 722 paris +1,5, la même double chance avec moins de 4,5 aurait fait 67 % au lieu de 62 % (6 moteurs sur 7).
