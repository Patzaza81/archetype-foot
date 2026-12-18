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
