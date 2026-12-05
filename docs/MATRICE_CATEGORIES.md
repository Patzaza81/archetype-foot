# Matrice de l'onglet Best sélection (Patrick, 04/12/2026)

**L'onglet Catégories reste intact** (Patrick, 04/12/2026) : aucun pari retiré, aucune phrase ni tableau ajoutés. La matrice apprend sur les résultats réels des paris Catégories gelés et ne sert qu'à classer les candidats de l'onglet Best sélection. Le nom des fichiers (`matrice_categories`) rappelle seulement d'où viennent les données.

## Demande de Patrick
Étudier l'onglet Catégories marché par marché : vérifier les réussites réelles de chaque marché, trouver les critères qui distinguent les pronostics gagnés des perdus, et en faire une **matrice qui recalibre les critères de choix des meilleurs, par type de marché**. Chaque marché a sa spécificité : rien n'est généralisé. Le type de championnat doit être pris en compte. La matrice s'adapte au fur et à mesure que les matchs sont joués. Décision de Patrick (04/12/2026) : la taille des échantillons n'est pas évoquée dans les rapports de cette matrice.

## Décisions de Patrick du 04/12/2026
- **Double chance 12 (`12`) écartée de Best sélection** jusqu'à ce qu'elle fasse mieux que 3 sur 6 (50 %). Seuls les résultats obtenus **depuis l'exclusion** (04/12/2026) comptent : sur toute la période gelée avant l'exclusion (25/11 au 03/12), le marché faisait 7 sur 11, ce qui l'aurait laissé actif. Le marché reste dans l'onglet Catégories, donc gelé et mesuré comme avant ; il revient automatiquement dès que sa réussite depuis l'exclusion dépasse 50 %. Note : le 12 ne fait pas partie des 9 marchés de Best sélection (`MARCHES_BEST`) ; l'exclusion ne change donc rien tant qu'il n'y est pas ajouté.
- **Plus de 1,5 (`total_plus_1.5`) maintenu tel quel** : hors matrice, aucune note, classement de Best sélection inchangé (ancienne formule).

## Données
UNIQUEMENT les paris de l'onglet Catégories gelés avant le coup d'envoi (journal `data/verif_pronostics/journal_selections.jsonl`, sélection « categories », dernier état avant le coup d'envoi), sur des matchs terminés. Jamais d'archive ni de rejeu.
- Cote, verdict et taux : ceux du journal gelé.
- Autres critères : `data/verif_pronostics/categories_criteres.jsonl`, écrit à chaque génération de la page pour chaque pari Catégories d'un match à venir, seulement quand ils changent, jamais réécrit ; seul le dernier état enregistré avant le coup d'envoi compte.
- Amorçage du 04/12/2026 (`python verif_matrice.py amorcer`, lignes marquées `"amorcage": true`) : critères des paris déjà gelés relus dans `page_verif.json` (fiches calculées avec les seuls matchs précédents) ; pour les paris que la page n'avait plus (25 et 26/11 surtout), seulement le championnat, relu dans le flux.

## Critères
Taux du match (4 piliers), réussite du domicile et de l'extérieur, matchs observés, cote, distance à la borne de l'intervalle, verdict (TIENT 1, avec réserve 0,5, ne tient pas 0), lecture du xG (confirme 1, limite ou non lisible 0,5, contredit 0), valeurs de la fiche (hM, hC, aM, aC, EH, EA, ET, SM, SC, dE), **type de championnat** : son niveau de buts (`mu`) et le championnat lui-même.

## Calcul (`verif_matrice.py`)
Pour chaque marché, sur ses seuls résultats réels :
1. **Poids d'un critère** = corrélation entre ce critère et la réussite du marché (signe compris). La page montre, pour les 3 critères les plus liés, leur moyenne chez les gagnés et chez les perdus.
2. **Note d'un candidat** = réussite réelle du marché
   + moyenne, pondérée par la force de chaque critère, de l'écart de réussite que prévoit ce critère (corrélation × écart-type de la réussite × écart du candidat à la moyenne, exprimé en écarts-types et borné à ±2)
   + **effet du championnat** = réussite réelle du marché dans ce championnat, rapprochée de celle du marché (5 paris fictifs, `lissage_championnat`), elle-même décalée par la réussite de ce championnat tous marchés confondus.
   La note est affichée entre 1 % et 99 % ; Best sélection classe sur la valeur brute (`score`).
3. Recalcul à chaque génération de la page (`python verif_pronostic.py page`) : `VM.appliquer(d, VM.recalculer())`, écrit `data/verif_pronostics/matrice_categories.json` et `matrice_categories` dans la page.

## Effet sur la page
- Onglet Catégories : **aucun changement** (les paris portent une clé `matrice` dans les données, que cet onglet ne lit pas).
- Onglet Best sélection : **affichage dans l'ordre des dates et heures des matchs, comme l'onglet Catégories** (Patrick, 04/12/2026) ; la note sert à choisir les retenus de chaque marché, pas à ordonner l'affichage. **Au plus 5 par marché et PAR JOUR (jour de Douala), sur toute la période affichée, sans jamais forcer** (Patrick, 05/12/2026 : « les 5 meilleurs par jour sans rien forcer pour combler si insuffisant ») : sur 4 jours, un marché peut avoir jusqu'à 20 pronostics, moins si peu de matchs entrent dans l'intervalle de Catégories ; avant, c'était 5 par marché sur toute la période. Un match n'est pris qu'une fois (par le premier marché dans l'ordre de `MARCHES_BEST`) ; un match sans heure de coup d'envoi connue (jour incertain) n'entre pas dans Best sélection.
- **Autre tendance forte du match (Patrick, 05/12/2026)** : la plaque montre le marché principal (celui que Best sélection a retenu). Si un AUTRE marché du même match, valable pour Best sélection (retenu par Catégories, l'un des 9 marchés, ni exclu ni « ne tient pas »), a une **note de matrice plus haute que le principal**, le mieux noté d'entre eux (**un seul**, la qualité plutôt que le nombre) est affiché, **seulement plaque dépliée**, avec sa note et sa cote. But : lire d'un coup d'œil deux tendances fortes du match pour construire un pari (ex. V-Varen – Shimizu : « ou nul + moins de 4,5 » 92 % et « moins de 3,5 » 97 % → « V-Varen ou nul + moins de 3,5 »). Comparaison par la note de la matrice (seule mesure comparable d'un marché à l'autre) ; sans note (plus de 1,5 maintenu tel quel, marché sans résultat gelé), pas de comparaison. Cette tendance ne prend aucune des 5 places du jour et n'est pas suivie comme pronostic de Best sélection. Code : `tendanceMatch` dans `archetype_verif.js`, classe `vf-tendance` dans `af-verif.css`.
- **Combiné des deux tendances = la cible (Patrick, 05/12/2026)** : au-dessus de l'autre tendance, la plaque dépliée montre le marché qui réunit les deux à la fois (issue commune 1, N, 2, 1N, N2 ou 12, et ligne de buts la plus serrée), avec **sa cote Betpawa réelle** (`1x2_total_L` ou `dc_total_L`, gardés dans `cotes_combines` par `page_donnees` pour les matchs à venir qui ont au moins 2 paris Catégories). Ex. « V-Varen ou nul + moins de 4,5 » et « moins de 3,5 » → « V-Varen ou nul + moins de 3,5 » ; « Viktoria Cologne gagne » et « Viktoria Cologne ou nul + plus de 1,5 » → « Viktoria Cologne gagne + plus de 1,5 ». Pas de note propre (les deux tendances sont liées : multiplier les notes serait faux). Si Betpawa ne cote pas ce marché, ou s'il n'existe pas (issues contraires, fourchette plus/moins, « équipe marque »), la plaque l'indique. Code : `lireMarche`, `combineTendances` dans `archetype_verif.js`.
- **Normes des combinés, marché par marché (Patrick, 05/12/2026, FIGÉES)** : chaque tendance doit avoir une note de matrice au moins égale à la norme de son marché ; marché sans norme = pas de combiné. Victoire domicile 75 % ; X1 + plus de 1,5 80 % ; X1 + moins de 4,5 80 % ; moins de 3,5 90 % ; victoire extérieur, X2 et ses combinés : pas de combiné pour l'instant (aucun seuil ne tient d'une période à l'autre) ; plus de 1,5 et X1 seul : sans note, pas de combiné. Trouvées par simulation sur les matchs joués du 25/10 au 02/12 : tendances de Catégories des fiches d'avant-match, notes recalculées sans les résultats du jour du match, vraie cote Betpawa du combiné et vrai score ; un seuil par marché cherché pour le meilleur profit, gardé seulement s'il tient sur les deux moitiés de la période (sinon : pas de combiné). Contrôle sur des semaines jamais vues (validation par semaine) : sans seuil 53 % et perte (−8 %) ; seuils de Catégories 58 % (≈ 0) ; seuils libres par marché 55 % (0 %) ; **normes retenues 69 %, rendement +16 %, cote moyenne 1,71**. Pas de recalcul automatique (décision de Patrick : risque de seuils qui sautent d'une semaine à l'autre) ; toute modification est une décision de Patrick après lecture des résultats réels. Constante `NORMES_COMBINE` dans `archetype_verif.js`. Choix par la note de la matrice à l'intérieur de chaque marché (au lieu de taux + xG + verdict) ; le plus de 1,5 garde l'ancienne formule ; un marché exclu est écarté. Chaque carte montre la note dans son titre et la phrase « Matrice (résultats réels de ce marché) : note … ; ce qui pèse le plus : … » ; tableau « Matrice » en tête de l'onglet (statut, réussite réelle et critères qui distinguent les gagnés, par marché).

## Première matrice (04/12/2026, paris gelés du 25/11 au 03/12, 374 paris, 283 réussis)

| Marché | Statut | Réussite réelle | Critères les plus liés à la réussite (corrélation) |
|---|---|---|---|
| Moins de 3,5 | actif | 78/102 | niveau de buts du championnat −0,28 ; xG de l'extérieur −0,22 ; écart de xG +0,21 |
| X1 + moins de 4,5 | actif | 64/81 | buts encaissés du domicile chez lui −0,12 ; distance à la borne +0,12 ; xG de l'extérieur −0,12 |
| Victoire domicile | actif | 23/34 | cote −0,41 ; buts encaissés de l'extérieur dehors −0,19 ; matchs observés −0,19 |
| X1 + plus de 1,5 | actif | 20/31 | taux du match +0,43 ; buts marqués du domicile chez lui +0,33 ; réussite de l'extérieur +0,32 |
| Extérieur marque | actif | 23/28 | cote +0,33 ; matchs observés −0,28 ; réussite du domicile +0,25 |
| X2 + moins de 4,5 | actif | 18/24 | matchs observés +0,50 ; xG du domicile −0,44 ; cote −0,42 |
| X2 | actif | 15/20 | buts encaissés cumulés +0,33 ; réussite de l'extérieur −0,33 ; buts encaissés du domicile +0,25 |
| X2 + plus de 1,5 | actif | 11/13 | buts encaissés du domicile chez lui −0,60 ; buts encaissés cumulés −0,51 |
| Double chance 12 | **exclu de Best sélection** | 7/11 (avant exclusion) | — |
| Plus de 1,5 | **fixe** | 11/11 | — |
| Victoire extérieur | actif | 5/10 | xG du domicile −0,82 ; écart de xG −0,67 ; buts marqués du domicile −0,54 |
| Domicile marque | actif | 8/9 | taux du match −0,24 ; cote +0,18 |

## Configuration
`config/matrice_categories.json` : `fixes` (marchés hors matrice), `exclusions` (marché → `depuis`, `reactiver_si_taux_superieur_a`), `lissage_championnat`. Toute nouvelle exclusion ou tout nouveau marché fixe est une décision de Patrick : mettre à jour ce document et `tests/test_verif_matrice.py` en même temps.

## Ce qui ne change pas
L'onglet Catégories (`docs/CATEGORIES_INTERVALLES.md`) n'est pas touché : intervalles, seuils, cotes minimales, paris retenus et affichage. La matrice ne décide que du classement dans Best sélection (et de l'exclusion décidée par Patrick, dans Best sélection seulement).
