# Pat sélection (matrice des profils de Patrick, 12/12/2026)

Page `pronostics_pat.html` (menu « Pat sélection »), code `pat_selection/` (`matrice.py`, `suivi.py`), JS `archetype_pat.js`,
réglages `data/pat_selection/parametres.json`, base historique figée `data/pat_selection/base_historique.csv.gz`,
deux cas (voir plus bas) : journaux gelés `data/pat_selection/buts/journal.jsonl` et `data/pat_selection/points/journal.jsonl`,
données de la page `data/pat_selection/buts/pronostics.json` et `data/pat_selection/points/pronostics.json`.
Étape « Pat sélection » de `.github/workflows/pipeline.yml` (`python -m pat_selection.suivi pipeline`). Tests : `tests/test_pat_selection.py`.

Recherche par date et par pays (Patrick, 13/12/2026) : même barre qu'Analyse Verdict (`af-date-navigation.js` : Aujourd'hui, Demain,
toutes les dates, date précise, championnat avec recherche par pays) ; présentation seulement, aucune donnée ni règle ne change.

## Origine

Processus de Patrick : sur une carte d'Analyse Verdict, il lit le profil du match (exemples du 12/12/2026 : Madura Utd–Isenmulang,
Hertha BSC–Darmstadt) et le teste sur les matchs passés du même profil. **L'étude décide des marchés** ; la cote n'intervient qu'à
l'admission. Il a demandé une matrice qui fasse ce test pour chaque match, sur une page dédiée (tous les matchs ; ceux de l'onglet Catégories
marqués pour comparer).

## Deux cas, deux onglets (Patrick, 12/12/2026)

« On n'annule pas le travail passé » : la page a deux onglets, chacun avec ses paris, son journal gelé et son bilan réel.
- **Buts** (`buts`) : la matrice d'origine, profil = les quatre moyennes de buts seulement (sans les points par match).
- **Buts + points** (`points`) : les quatre moyennes de buts ET les points par match .

Tout le reste est commun (historique, médianes, marchés, seuil de 70 %, cote de 1,26, marque Catégories). Réglages : `variantes`
de `parametres.json` (`mesures` = conditions du cas, `version` = règle du cas ; `matrice.charger(variante=...)`).
L'ancien journal `data/pat_selection/journal.jsonl` (les deux règles mêlées, du 12/12/2026 matin) est conservé tel quel et n'est plus
écrit : chacune de ses lignes a été recopiée, inchangée (même heure de gel), dans le journal de sa règle (4 conditions → `buts`,
6 conditions → `points`). Lien direct vers un onglet : `pronostics_pat.html#points/victoire_dom`.

## Troisième onglet « Robustes » (Patrick, 12/12/2026)

« Ajoute un troisième onglet où tu passes tous les pronostics des deux onglets à ton filtre ; tu n'affiches que ce qui réussit à passer. »
Code `pat_selection/robuste.py` (`variantes.robustes` : `coupure` 2016-07-01, `pas` 0,1), journal `data/pat_selection/robustes/journal.jsonl`.
Candidats : les pronostics admis dans l'onglet Buts OU Buts + points. Épreuves, chacune doit DÉPASSER 70 % :
1. réussite sur le profil « Buts » ET sur le profil « Buts + points » ;
2. retrait d'un match passé gagnant ((réussis − 1) / (matchs − 1)), pour chaque profil ;
3. constance : avant le 01/07/2016 ET depuis, pour chaque profil (une période sans match est sautée) ;
4. profils voisins : chaque valeur du profil bougée de 0,1, une par une, élargie et resserrée, pour chaque profil (voisin sans match sauté) ;
5. vraies équipes : réussite du marché sur la liste de la carte de l'équipe qui reçoit (à domicile) ET de celle qui se déplace (à l'extérieur).
6. marchés X1 seulement (victoire domicile, double chance X1, X1 + plus de 1,5, X1 + moins de 4,5 ; Patrick, 13/12/2026, réglages
   `marches_x1` et `x1_points_ext_max`) : l'équipe qui se déplace a pris AU PLUS 0,8 point par match à l'extérieur (profil de la carte).
   C'est une limite, pas un taux : elle n'entre pas dans le « pire » affiché. Origine : les 2 X1 perdus de Robustes le 12/12 (Casarano,
   Pendikspor) avaient un adversaire à 1,0 et 1,1 point dehors. Vérifié sur l'historique avant d'être adopté : rejeu de Pat sélection
   sur 79 748 matchs Football-Data (01/07/2012 → 09/12/2026, profil de chaque match, matchs passés seulement, marché retenu au-dessus de
   70 %, sans cote) ; profil Buts + points, réussite des retenus avec l'extérieur à 0,8 point ou moins / au-dessus : double chance X1
   78,3 % / 74,1 %, X1 + moins de 4,5 69,7 % / 64,7 %, X1 + plus de 1,5 65,1 % / 59,8 %, victoire domicile 63,3 % / 56,5 % ; même sens
   sur 2012-2015, 2016-2019 et 2020-2026 et avec le profil Buts. Gain modeste (2 à 3 points), mais constant.
7. avance au classement (Patrick, 16/12/2026 : « cette règle doit être appliquée sur les pronostics de Robustes » ; réglage
   `avance_classement` = "classement", la variante dont on lit `j_min` et `avance_min` : une seule source pour les deux onglets ;
   `classement.decision`) : double chance X1 / X2, X1 + plus de 1,5 et X1 + moins de 4,5 seulement si l'équipe choisie a **+1,0 point
   par match d'avance au moins** (X2 : l'équipe qui se déplace ; 6 matchs joués minimum ; liste `avance_classement_marches`). La
   **victoire domicile reste comme avant**, sans cette épreuve (Patrick, 16/12/2026 : « la victoire domicile doit être maintenue comme cela
   était déjà, sans changement »). Une limite, pas un taux (hors du « pire »). Les marchés de buts (plus de 1,5 / 2,5, les deux marquent, équipe + 1,5,
   étoile, moins de 3,5 filtré) ne sont pas concernés. La carte montre le classement avant le match. Preuve : section « Règle unique +1,0 ».
Un seul échec élimine le pronostic. Le pourcentage affiché est la PIRE épreuve. La cote n'entre dans aucune épreuve. Plusieurs paris par
match possibles. Premier passage (12/12/2026, 09h50) : 57 paris sur 51 matchs à venir, dont 38 sur 34 matchs du jour.

**Affichage (Patrick, 14/12/2026)** : l'onglet Robustes n'affiche que les marchés qui ont passé les épreuves (ou le filtre du moins de 3,5).
Les candidats refusés ne sont plus montrés sur la carte ; leur décision et la raison du refus restent gelées dans le journal (`marches`, `echecs`).

### Étoile en or : le plus de 1,5 buts de l'onglet Catégories (Patrick, 13/12/2026)

« Ajoute ce marché dans l'onglet Robustes, il doit avoir une étoile en or pour être distingué. » Raison : le plus de 1,5 buts SEUL de
l'onglet Catégories d'Analyse Verdict est le meilleur marché réel de tous les moteurs (18 sur 20 du 27/11 au 12/12, paris gelés avant le
coup d'envoi). Réglage `variantes.robustes.etoile_categories` (version « 2026-12-13 robustes + etoile Categories »).
- Source : `suivi.matchs_verdict` (même calcul que la page Analyse Verdict) donne, pour chaque match à venir, le pari `total_plus_1.5` de
  l'onglet Catégories. Il est repris TEL QUEL (même règle, même cote, 1,24 accepté comme dans Catégories), SANS les épreuves de Robustes.
- Si Robustes a déjà admis le plus de 1,5 pour ce match, le pari garde ses épreuves (« au pire ») et reçoit l'étoile ; sinon il est ajouté
  avec l'étoile seule (`etoile`, `categories_plus15` : cote, réussite de la catégorie, verdict). Un match sans profil Pat sélection (moins de
  5 matchs au même lieu) reçoit quand même l'étoile (fiche sans étude).
- Gel : la DERNIÈRE ligne avant le coup d'envoi compte, comme pour tous les paris ; si l'onglet Catégories retire le pari, une nouvelle ligne
  est écrite. Page Analyse Verdict illisible lors d'un passage : l'étoile déjà gelée reste (on ne retire rien faute d'information).
- Bilan : compté dans Robustes ET à part (`bilan.etoiles`, ligne « ★ Plus de 1,5 buts de l'onglet Catégories »).
- Page : étoile ★ dorée sur le pari et son cadre ; texte « onglet Catégories » à la place du « au pire » quand il n'a pas d'épreuve.

### Moins de 3,5 buts de l'onglet Catégories, FILTRÉ (Patrick, 14/12/2026)

« Trouve un moyen de filtrer les mauvais pronostics −3,5 buts de Catégories ; tu peux utiliser le calcul du nombre de buts attendus par
match qu'utilise déjà Robustes, ajouter une marge pour le rendre plus robuste, t'appuyer aussi sur l'étude qu'on vient de faire. » puis
« Mets-le dans Robustes. » Réglage `variantes.robustes.moins35_filtre` ; code `robuste.filtre_moins35`, `suivi.moins35_filtre`.

Le moins de 3,5 buts proposé par l'onglet Catégories entre dans Robustes si les DEUX conditions sont vraies :
1. l'équipe qui reçoit marque au plus `dom_marque_max` (1,4) but par match à domicile : valeur `hM` de la fiche Catégories (l'étude des
   défaites : 78 % de réussite à 1,4 ou moins, 65 % au-dessus, sur les deux moitiés de la période) ;
2. l'équipe qui se déplace est attendue à au plus `ext_attendus_max` (1,3) but. Marge : on prend le PLUS HAUT de trois calculs — buts
   attendus des matchs passés au profil « Buts », au profil « Buts + points », et (ses buts marqués à l'extérieur + buts encaissés à domicile
   par l'équipe qui reçoit) / 2.

Sans profil Pat sélection ou sans `hM` : il n'entre pas. Cote = celle de l'onglet Catégories (pas d'épreuve, pas de cote minimale ajoutée).
Refusé : il n'est pas affiché (la raison reste dans la fiche gelée) ; bilan compté dans Robustes et à part (`bilan.moins35_categories`).

Mesure (paris −3,5 de l'onglet Catégories gelés avant le coup d'envoi, matchs terminés ; seuils choisis sur 25/11-04/12, vérifiés sur la suite) :

| Période | −3,5 Catégories sans filtre | Avec le filtre (étude) |
|---|---|---|
| 25/11 → 04/12 | 77 % | 84 % (31/37) |
| 05/12 → 13/12 | 74 % | 85 % (41/48) |
| 12/12 | 72 % (31/43) | 90 % (9/10) |
| 13/12 | 86 % (19/22) | 89 % (8/9) |

Rejeu du code tel qu'il tourne (plus strict : hM ou profil inconnu = refusé) : 65 gagnés sur 78 (83 %) contre 75 % pour tous.
Historique Football-Data depuis 2016 (4 930 matchs, sans le tri de Catégories) : le même filtre fait passer le moins de 3,5 de 72 % à 76 % ;
l'effet réel sera sans doute plus petit que sur les paris de Catégories. À juger sur son bilan réel à part.

### Moins de 3,5 buts de l'onglet Catégories, passé aux épreuves (Patrick, 14/12/2026) — COUPÉ le jour même

**Coupé le 14/12/2026 (Patrick)** : réglage `moins35_categories` à `false`. Raison : du 25/11 au 11/12, les −3,5 qui passaient les épreuves
faisaient 72,7 % (24/33) contre 74,0 % pour tous les −3,5 de Catégories ; seuls le 12 et le 13/12 (10/11) tiraient la moyenne vers le haut,
et l'ajout faisait entrer dans Robustes (79 %) des paris à 77 %. Le code reste (`robuste.tester`, `suivi.moins35`), il n'est plus appelé.
Ce qui suit décrit le mécanisme tel qu'il a fonctionné.

« On va exploiter le bon taux de réussite du marché −3,5 buts de Catégories : tu récupères les −3,5 proposés par l'onglet Catégories, tu
les passes au test de l'échantillon, tu gardes ce qui passe ; si on obtient un meilleur pourcentage, tu les ajoutes dans l'onglet Robustes. »
Réglage `variantes.robustes.moins35_categories` (version « 2026-12-14 … + moins 3,5 Categories ») ; code `robuste.tester`, `suivi.moins35`.

- Le moins de 3,5 buts n'est pas un des 10 marchés de la matrice. Quand l'onglet Catégories d'Analyse Verdict le propose pour un match
  (`total_moins_3.5`, lu par `suivi.matchs_verdict`), il passe les épreuves 1 à 5 de Robustes sur le profil du match (les deux profils,
  retrait d'un match gagnant, avant et depuis 2016, voisins à ±0,1, matchs de la carte des deux équipes). L'épreuve 6 (X1) ne le concerne pas.
- Il entre dans Robustes seulement s'il les réussit TOUTES (chacune au-dessus de 70 %), avec la cote de l'onglet Catégories ; affiché =
  sa pire épreuve, marque « onglet Catégories ». Le test est toujours montré dans les candidats du match, même quand il échoue.
- Sans profil Pat sélection (moins de 5 matchs au même lieu) : pas de test, il n'entre pas. Page Analyse Verdict illisible lors d'un passage :
  le pari Catégories déjà gelé reste candidat et est testé à nouveau.
- Bilan : compté dans Robustes, dans la ligne du marché « Moins de 3,5 buts », et à part (`bilan.moins35_categories`).

Mesure qui a décidé (paris −3,5 de l'onglet Catégories gelés avant le coup d'envoi, matchs terminés, 25/11 au 13/12/2026, épreuves
calculées sur les seuls matchs passés avant chaque match) :

| Paris −3,5 de l'onglet Catégories | Paris | Gagnés | Réussite |
|---|---|---|---|
| Tous | 275 | 206 | 74,9 % |
| Passent toutes les épreuves | 44 | 34 | 77,3 % |
| Échouent à au moins une épreuve | 218 | 162 | 74,3 % |
| Sans profil Pat sélection | 13 | 10 | 76,9 % |

Le test garde 44 paris sur 262 testables et gagne 2,4 points sur l'ensemble : l'écart est petit et la période courte (19 jours) ; le bilan
réel à part dira s'il tient.

## Quatrième onglet « Classement » (Patrick, 15/12/2026)

« On tient un paramètre décisif, on doit l'intégrer à ma matrice des marchés victoire, double chance et combos. On doit pouvoir définir un
pourcentage acceptable pour que le marché soit validé, chaque marché individuellement. Rien ne doit être inventé et pris au hasard. »
Puis : « Descendre tout à 70 %. » Code `pat_selection/classement.py`, réglages `variantes.classement` de `parametres.json`, journal
`data/pat_selection/classement/`, lien direct `pronostics_pat.html#classement/tout`. Les onglets Buts, Buts + points et Robustes ne changent pas.

- **Candidats** : les pronostics de la matrice **Buts** (même profil, mêmes matchs passés, > 70 %, cote BetPawa ≥ 1,26) pour 5 marchés
  seulement : victoire domicile, double chance X1, double chance X2, X1 + plus de 1,5, X1 + moins de 4,5.
- **Avance au classement** = points par match (3 par victoire, 1 par nul) de l'équipe qui reçoit − ceux de l'équipe qui se déplace, sur
  TOUS leurs matchs de la saison joués avant le match (domicile et extérieur, listes de la carte), une décimale. Ex. Persija 29 pts en 14,
  Madura Utd 24 pts en 14 : +0,4. Pour la double chance X2, l'avance est comptée pour l'équipe qui se déplace. Une équipe à moins de
  `j_min` (6) matchs joués : marché refusé.
- **Validé** si l'avance atteint l'avance minimum du marché (`avance_min`). `null` = marché jamais validé.

### Règle unique +1,0 (Patrick, 16/12/2026) — en ligne, reprise par Robustes (sauf la victoire domicile)

« Cette règle doit être affichée maintenant et devrait être appliquée sur les pronostics de Robustes. » `avance_min` : **+1,0** pour la
double chance X1, la double chance X2 (pour l'équipe qui se déplace), X1 + plus de 1,5 et X1 + moins de 4,5 ; victoire domicile `null`
(jamais validée). Elle remplace les avances par marché du 15/12 (tableau ci-dessous, apprises sur Football-Data), qui n'apportaient aucun
progrès sur les vrais pronostics. Mesure : `etudes/ecart_classement_2026_12/bilan_verdict.py`, `bilan_verdict.json` partie `regle_unique`
(pronostics gelés d'Analyse Verdict avant le coup d'envoi, matchs terminés du 12/11 au 14/12/2026, 1 149 matchs, tous marchés sauf la
victoire domicile, un même pronostic compté une fois) :

| Avance pour l'équipe choisie | Paris | Réussite | Rendement |
|---|---|---|---|
| moins de +1,0 | 938 | 65,8 % | −6,7 % |
| +0,9 et plus | 380 | 72,6 % | +1,6 % |
| **+1,0 et plus** | **330** | **73,9 %** | **+3,8 %** |
| +1,2 et plus | 204 | 75,5 % | +6,2 % |
| +1,5 et plus | 92 | 79,3 % | +11,7 % |
| contre l'équipe choisie (−0,5 ou moins) | 18 | 61,1 % | −17,3 % |

Deux moitiés (par ordre de date, 634 paris chacune) : gardés 77,0 % puis 72,1 %, écartés 68,1 % puis 63,0 %. +0,9 est le plus petit palier
au-dessus des 70 % de Patrick ; +1,0 garde une marge. Victoire domicile : 64,2 % (120 paris, −7,0 %) même à +1,0 ou plus, donc refusée.
Par onglet d'Analyse Verdict, +1,0 et plus / moins : Catégories 74,6 % / 61,8 %, Étude 77,1 % / 48,8 %, Top 20 80,0 % / 71,1 %, Règles
67,4 % / 65,9 % (pas d'effet). Un mois seulement, et le palier a été choisi en regardant ces résultats : le bilan réel des journaux gelés
de Classement et de Robustes, à partir du 16/12/2026, est la vraie confirmation.

### Avances par marché du 15/12/2026 (remplacées le 16/12)

- **Avances minimum** (pourcentage de Patrick : 70 % pour chaque marché, `pourcentage`) : calculées par
  `etudes/ecart_classement_2026_12/seuils.py`, résultats `seuils.json`, jamais posées à la main. Rejeu de la matrice Buts sur Football-Data
  (22 championnats), chaque match avec les seuls matchs joués avant lui ; paris joués = cote Football-Data ≥ 1,26 (victoire, X1, X2 ;
  les combinés n'ont pas de cote dans Football-Data) ; avance minimum = la plus petite (pas de 0,1) qui atteint 70 % sur 2008-2016 avec
  au moins 30 paris, vérifiée sur 2016-2026 :

| Marché | Sans classement 2008-16 / 2016-26 | Avance minimum | Avec 2008-16 / 2016-26 |
|---|---|---|---|
| Victoire domicile | 57,0 % / 59,4 % | jamais (70 % jamais atteint) | — |
| Double chance X1 | 67,6 % / 67,3 % | −0,1 | 70,1 % / 69,9 % |
| Double chance X2 | 62,8 % / 62,6 % | +1,4 (pour l'extérieur) | 73,2 % / 71,6 % (41 et 74 paris) |
| X1 + plus de 1,5 | 62,9 % / 67,0 % | +0,6 | 70,5 % / 72,8 % |
| X1 + moins de 4,5 | 67,9 % / 69,1 % | +0,1 | 70,5 % / 71,2 % |

Victoire domicile : au mieux 66 % sur 2008-2016 et 69-70 % sur 2016-2026, avec une avance de +1,0 à +1,2 ; jamais 70 % sur la période
d'apprentissage, donc jamais validée avec le pourcentage de 70 %.

Constat du rejeu : la matrice seule annonce plus de 70 % mais ses victoires, X1 et X2 joués (cote ≥ 1,26) réussissent 57 à 68 % ;
l'avance au classement les ramène à 70 %, sauf la victoire domicile. X2 ne passe que très rarement (avance de +1,4 pour l'extérieur).
C'est une étude (rejeu) : le bilan réel de l'onglet est celui de son journal gelé.

## La règle

0. **Périmètre** : tous les matchs à venir de l'archive (Patrick, 12/12/2026 ; un essai du même jour limité à l'onglet Catégories
   a été annulé). Les matchs de l'**onglet Catégories** d'Analyse Verdict (`suivi.matchs_verdict` = `verif_pronostic.page_donnees`,
   même calcul que la page) sont **marqués** (`categories` dans la fiche gelée) : le bilan montre tous les matchs ET les seuls matchs
   Catégories, et la page a un bouton « Catégories seulement ». Si la marque change avant le coup d'envoi, une nouvelle ligne est gelée.
1. **Profil du match** = les quatre moyennes de la carte (« Marque » / « Encaisse », une décimale, arrondi au demi supérieur comme
   la carte) : buts marqués et encaissés de l'équipe qui reçoit **à domicile**, de l'équipe qui se déplace **à l'extérieur** ;
   **et les points par match** de chacune à ce lieu (3 par victoire, 1 par nul, 0 par défaite, une décimale : les victoires, nuls et
   défaites de la carte, Patrick, 12/12/2026). Listes de la carte : `verif_pronostic.derniers_matchs` (10 derniers matchs de la
   saison en cours à ce lieu, avant le match). Au moins `n_min` = 5 matchs de chaque côté, sinon le match n'est pas évalué.
2. **Matchs du même profil** = matchs passés dont chaque moyenne est au moins aussi marquée, dans le sens où celle du match s'écarte
   de la médiane de l'historique (`medianes` : buts 1,4 / 1,1 / 1,1 / 1,4 ; points 1,6 / 1,1) : valeur ≥ médiane → « ≥ valeur », sinon « ≤ valeur ».
   Exemple Hertha–Darmstadt : Hertha marque ≥ 2,5, encaisse ≤ 0,7 et prend ≥ 3,0 points par match chez lui ; Darmstadt marque ≤ 0,2,
   encaisse ≥ 2,8 et prend ≤ 0,0 point par match dehors.
   Seuls les matchs joués avant le jour du match comptent (le jour même est exclu).
3. **Marchés** (liste de Patrick) : victoire domicile ; X1 + plus de 1,5 buts ; X1 + moins de 4,5 buts ; plus de 2,5 buts ;
   plus de 1,5 buts ; double chance X1 ; double chance X2 ; les deux équipes marquent ; l'équipe à domicile marque plus de 1,5 buts ;
   l'équipe à l'extérieur marque plus de 1,5 buts.
4. **Retenu** si la réussite sur les matchs du même profil **dépasse** `seuil` = 70 % (règle de l'onglet Étude). Le nombre de matchs
   passés n'est pas un critère (décision de Patrick).
5. **Admis** si la cote BetPawa du marché est d'au moins `cote_min` = 1,26. Plusieurs paris possibles par match.
6. **Filtre du plus de 1,5 buts** (Patrick, 13/12/2026, choix « B » ; réglage `plus15_filtre`, `matrice.filtre_plus15`) : le plus de
   1,5 retenu et coté n'est admis que si, EN PLUS :
   - le **profil total** (buts marqués + encaissés de l'équipe qui reçoit à domicile et de celle qui se déplace à l'extérieur, les
     quatre moyennes de la carte additionnées) atteint `total_min` = 6 ;
   - et, quand le championnat est relié à Football-Data (`assemblage.equipe_dom/equipe_ext.division_football_data`, les deux équipes
     dans la même division), ce championnat a fini avec 2 buts ou plus dans au moins `championnat_min` = 76 % de ses matchs des
     `jours` = 730 derniers jours (base historique + saison en cours, au moins `matchs_min` = 100 matchs, sinon inconnu). Championnat
     inconnu (hors Football-Data) : seul le profil total compte.
   S'applique aux deux onglets, donc aussi à Robustes (qui ne prend que leurs paris admis). Les ★ étoiles de l'onglet Catégories ne sont
   pas concernées. Sur la page, la matrice du match affiche « Filtre +1,5 » et la raison.
   Origine : 18 plus de 1,5 perdus sur 59 le 12/12/2026 (les trois onglets ; tous 0-0, 1-0 ou 0-1). Aucune mesure ne séparait ces
   perdants des gagnants ce jour-là (profil, xG, buts attendus, championnat, taux affiché). Rejeu 2012-2026 (Football-Data, onglet
   Buts, 66 071 plus de 1,5 retenus) : 74,9 % de réussite réelle pour 78,7 % annoncés, autant que le plus de 1,5 sur TOUS les matchs
   (74,5 %) ; profil total ≥ 6 : 79,5 % ; championnat ≥ 76 % : 79,4 % ; les deux : 81,8 % (9 300 paris, 14 %), stable dans les trois
   périodes (2012-15 81,4 %, 2016-19 80,9 %, 2020-26 82,2 %). Appliqué au 12/12 : il n'aurait gardé qu'un plus de 1,5 sur 59 (APOEL, perdu) ;
   Robustes 22/24 au lieu de 30/36. Un seul jour réel : le bilan des paris gelés dira s'il tient.

Victoires, nuls et défaites : comptés par les points par match (Patrick, 12/12/2026, choisi parmi trois versions mesurées sur
l'historique : victoires, nuls et défaites séparés = aucun match passé pour un match sur trois, Madura compris ; victoires et
défaites seules = un sur sept ; points par match = un sur vingt-cinq environ). Limite : un nul et un tiers de victoire comptent pareil.

**Buts attendus** (Patrick, 13/12/2026) : sur la carte, sous le profil, la moyenne des buts de l'équipe qui reçoit, de celle qui se
déplace et du total, sur les matchs passés au même profil (`attendus` de `matrice.etude`, gelé dans la fiche ; Robustes : profil Buts +
points). Affiché seulement : n'entre dans aucune règle. Une fiche gelée sans ce champ reçoit une nouvelle ligne une seule fois.

## Historique

- Football-Data 2005-06 à 2025-26, 22 championnats (162 217 matchs) : base figée, construite par
  `python etudes/pat_selection/construire_base.py --cache <dossier>` (sommes de buts et de points des 10 derniers matchs de chaque équipe à son lieu,
  même saison, même division, avant le match ; médianes réécrites dans `parametres.json`).
- Saison 2026-27 de Football-Data (`data/football_data/raw/2627`, mise à jour par la pipeline), recalculée à chaque passage.
- Matchs terminés de l'archive BetPawa des championnats que Football-Data ne couvre pas (`donnees_football_data` faux), mêmes listes
  que la carte.

## Suivi réel

Même structure que Sigma et Élites : une ligne « pronostic » ajoutée au journal quand un match a au moins un pari admis, ou quand sa
décision change (autres paris, cote qui bouge) ; la dernière ligne écrite **avant le coup d'envoi** compte ; une ligne « resultat »
par match terminé (chaque pari gagné ou non), dans le journal de chaque cas. Le bilan de la page ne compte que ces paris gelés (au total et par marché).
L'étude sur les matchs passés n'est jamais présentée comme un résultat réel. Autonome : aucun lien avec les autres moteurs, le
Journal ni les tickets.

### Fichiers du journal (Patrick, 14/12/2026)

Les journaux grossissaient d'environ 4 Mo par jour (le journal Buts aurait atteint la limite de 100 Mo de GitHub vers la fin janvier).
Deux changements, sans rien perdre ni réécrire :

- **Un fichier par mois** : les nouvelles lignes vont dans `journal_AAAA-MM.jsonl` (mois de l'heure du gel ou du règlement, UTC),
  à côté de `journal.jsonl`, qui garde tel quel tout ce qui a été écrit jusqu'au 14/12/2026 et n'est plus écrit. La lecture prend
  `journal.jsonl` puis les mois dans l'ordre (`suivi.fichiers`, `suivi._lire`) : même suite de lignes qu'avant.
- **Carte d'Analyse Verdict écrite une fois par match** (`fiche.vf`, plus de la moitié du poids des lignes) : une nouvelle ligne du même
  match ne la recopie pas si elle est identique à la dernière écrite ; elle n'est réécrite que si elle change. La page reprend, pour
  chaque ligne, la dernière carte écrite avant elle (`suivi.cartes_effectives`). Les décisions, les paris et les bilans ne changent pas.

## Filtre du championnat sur le moins de 3,5 (14/12/2026, mode test)

Le moins de 3,5 de l'onglet Robustes porte aussi la décision du filtre du championnat (moyenne de buts par match du championnat, saison en cours, matchs déjà joués ; 3,0 ou plus = écarté), affichée seulement : rien n'est retiré du journal ni de la page. Voir `docs/FILTRE_CHAMPIONNAT_MOINS_3_5.md`.

## Onglet « Les deux marquent » (Patrick, 23/12/2026)

Demande de Patrick : étudier « les deux équipes marquent » avec tous les paramètres d'un match, classement et écart de points compris, trouver une méthode au-dessus de 70 %, puis la mettre en avant.

- **Règle** (`pat_selection/deux_marquent.py`, variante `btts` de `parametres.json`) : cote BetPawa entre 1,26 et 1,40 ; l'équipe qui reçoit a marqué dans au moins 75 % de ses matchs à domicile de la saison ; moins de 10 points d'écart au classement ; 4 matchs minimum au même lieu pour chaque équipe.
- **Écart de points** : tableau Matchendirect relevé avant le match (`data/classements_matchs.json`, écrit juste avant dans le pipeline), sinon points recalculés sur les matchs de la saison.
- **Étude** (`python -m etudes.deux_marquent_2026_12.etude`, même code que la production) : 55/70 du 28/09 au 14/11 (recherche), 21/28 du 15/11 au 04/12 (validation), 20/25 du 05/12 au 22/12 (test) ; total 96/123 = 78,0 %, rendement +6,2 %. La cote seule : 68,4 %. La même règle avec 10 points d'écart ou plus : 53,2 % (33/62).
- **Limites** : 123 matchs seulement, règle choisie parmi beaucoup d'autres : une part de hasard est possible. Seul compte le bilan des paris gelés de l'onglet, à partir du 23/12/2026 (`data/pat_selection/btts/`).
- **Mise en avant** : onglet doré, et encart « À la une » (`af-deux-marquent.js`) en tête de Pat sélection, Pronostics des moteurs et Scénarios. Le marché reste écarté des paris classés de Pronostics des moteurs (`marches_exclus`, Patrick 20/12/2026) : l'encart est à part.
