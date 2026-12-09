# Audit du Ticket Accord : test chronologique gelé (09/12/2026)

Branche d'audit, rien en production. Code des moteurs : commit `a82fb3971d59c7c3c6ceed9d8c24c499d8e84c00` (main). Scripts, données d'entrée versionnées et sorties : `etudes/audit_2026_12/` (voir son README pour reproduire).

## Question

La réussite du Ticket Accord tient-elle sur un test chronologique **sans fuite** (règles gelées avant les matchs testés), **sans doublons**, **sans chevauchement** ? Et d'où vient-elle ?

## Réponse courte

- **Oui, le taux tient : 74,6 %** sur 8 751 paris, 15 saisons (2011-12 à 2025-26), règles gelées avant chaque saison. Wilson 73,7 %, IC 95 % par journées 73,7-75,5 %. Aucune saison sous 72 %.
- **Mais ce taux vient de la cote, pas de la sélection.** Le témoin « la cote seule » (tous les matchs du même marché à la même cote) fait **74,8 %**, soit un écart de **−0,2 point**. Les conditions de Sigma, l'accord entre moteurs et le départage Verdict n'ajoutent rien de mesurable.
- Conséquence : un sélecteur « au-dessus des moteurs » construit sur ces moteurs ne serait pas une élite. Ce serait un tri de cotes basses (environ 1,27).

## 1. Contrôles de base

| Contrôle | Résultat |
|---|---|
| Doublons de matchs (jour, équipes) | 0 sur 156 549 |
| Paris par match dans le ticket | 1 (8 751 paris = 8 751 matchs) |
| Données utilisées pour juger un match | celles d'avant le jour du match (`date < jour`) |
| Indépendance | IC calculé en tirant des journées entières |
| Rejeu / réel | rejeu jusqu'au 03/09/2026, journaux réels depuis le 13/10/2026 : aucun match commun, jamais additionnés |

## 2. Fuite par les paramètres (point soulevé par Patrick)

Les paramètres actuels de Sigma et d'Élites ont été choisis sur 2021-2026. Rejouer 2005-2021 avec ces paramètres n'est **pas** un test chronologique : c'est un test « à rebours ». Le premier audit (74,7 % et 73,8 %) n'est donc qu'une **preuve préliminaire**.

Les autres moteurs portent aussi des paramètres appris plus tard :
- Verdict utilise des seuils de règles par marché (`config/verif_regles.json`) et un modèle xG appris sur le flux de 2026.
- Les cotes BetPawa reconstruites utilisent des prix appris sur l'archive de 2026.

## 3. Test gelé (walk-forward)

La procédure de recherche de Sigma existe en scripts (`millions.py`, `choisir.py`, `portefeuille.py`). Elle a été relancée **pour chaque saison Y**, avec les mêmes seuils :
- recherche sur Y-6..Y-2 (5 saisons) ;
- validation sur Y-1, qui remplace l'archive ;
- portefeuille gelé, puis joué sur Y.

Les 192 règles gelées sont dans `portefeuilles_geles.json` : de 9 à 17 par saison, toujours différentes.

**Correction nécessaire avant le test.** Au premier essai, une règle « handicap +2,5 domicile à cote 1,26 ou plus » gagnait 97 %. Le contrôle `controle_cotes.py` a montré que la cote reconstruite est fausse pour ce marché : la vraie cote BetPawa n'existe que dans 8 % des cas, et la réussite dépasse de 17 points la cote annoncée. Seuls les **55 marchés** dont la cote reconstruite concorde avec la vraie ont été gardés : au moins 30 cas dans l'archive, accord de 93 % ou plus, écart de 6 points au plus. Les 20 marchés de Sigma en production en font tous partie.

### Sigma gelé, tous ses paris

73,7 % sur 26 056 paris, cote moyenne 1,29. Par saison : 74,1 / 72,7 / 71,9 / 74,8 / 73,8 / 75,2 / 72,3 / 74,2 / 73,7 / 72,8 / 75,0 / 73,7 / 72,1 / 74,6 / 74,8 %.

### Ticket Accord gelé (un pari par match, jusqu'à la cote 5)

| Variante | Paris | Réussite | Wilson | IC 95 % jours | Tickets entiers |
|---|---|---|---|---|---|
| **Strict** : Sigma gelé, sans départage Verdict | 8 751 | **74,6 %** | 73,7 % | 73,7-75,5 % | 13,8 % (1 255) |
| Sigma gelé + départage Verdict | 8 711 | 74,3 % | 73,4 % | 73,4-75,2 % | 12,2 % |
| + Élites actuel (contaminé) | 8 829 | 74,4 % | 73,5 % | 73,6-75,3 % | 12,2 % |

Strict, par période : 2011-16 74,4 % · 2016-21 73,9 % · 2021-26 75,7 %. Par saison : de 72 à 77 %.

Par marché (strict, 100 paris ou plus) : de 68,9 % (moins de 1,5 but du domicile) à 78,6 % (moins de 4,5 buts). Détail dans `resultats_accord_wf.txt`.

## 4. D'où vient la réussite : le témoin « la cote seule »

Pour chaque pari, le témoin est la réussite de **tous** les matchs du même marché à la même cote (au centime), calculée sur les **saisons antérieures** seulement.

| Ensemble | Réel | Témoin | Écart |
|---|---|---|---|
| Ticket strict (gelé) | 74,6 % | 74,8 % | **−0,2 pt** |
| Ticket + Verdict (gelé) | 74,4 % | 74,5 % | −0,1 pt |
| Sigma gelé, tous ses paris | 73,8 % | 73,8 % | −0,1 pt |
| Audit 1 (paramètres actuels), 2016-21 | 73,9 % | 74,7 % | −0,8 pt |
| Audit 1 (paramètres actuels), 2021-26 (période de réglage) | 75,4 % | 74,6 % | +0,8 pt |

Même sur ses propres saisons de réglage, Sigma ne fait que **+0,8 point** de plus que la cote.

## 5. Mêmes matchs : Ticket Accord contre moteurs seuls

- **Verdict TIENT** juge 8 720 des 8 751 matchs du ticket strict.
  - Seul, il fait 74,3 % (cote 1,28) ; Sigma fait 74,6 % sur ces mêmes matchs.
  - Son propre ticket fait 75,0 % sur 16 397 paris, cote 1,27. C'est aussi le niveau du témoin.
- **Élites actuel** a 346 matchs communs avec le ticket : 73,4 % seul, contre 72,5 % pour Sigma sur ces matchs. Hors de ces matchs, Sigma fait 74,7 %. Aucun gain.
- **Accord** : il n'apporte rien de mesurable. L'audit 1 trouvait +1,0 point à marché et cote égaux, ce qui reste dans le bruit.

## 6. Limites

- Les cotes du rejeu sont reconstruites (écart médian 0,01 avec la vraie sur l'archive). Le témoin et les règles utilisent la même cote : si les vraies cotes BetPawa sont moins justes que la reconstruction, une règle pourrait battre la cote en réel. Seul le journal réel peut le montrer.
- Élites et Verdict n'ont pas été rejoués en gelé, car leurs seuils ont été choisis en partie à la main. Ils ne changent pas le résultat (section 5).
- Journaux réels encore trop courts pour juger un moteur : Sigma 13 sur 19, Élites 3 sur 5, Sigma Europe 1 sur 2.

## 7. Conséquences pour le sélecteur

1. Un taux de 74 % à cote 1,27 n'est pas une performance : c'est le prix. Le critère d'élite doit être **l'écart au témoin** (réussite moins réussite attendue à la même cote), pas le taux brut.
2. Aucun des moteurs audités (Sigma, Élites, Verdict, leur accord) ne montre d'écart au témoin hors échantillon.
3. Avant tout sélecteur, il faut une source dont l'écart au témoin est positif sur un test gelé, puis confirmé sur les journaux réels avec les vraies cotes BetPawa.
4. Les autres moteurs (Catégories, Best sélection, Sigma Europe, Omega…) peuvent passer le même test : `accord_wf.py` contient déjà le témoin.
