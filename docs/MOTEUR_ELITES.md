# Moteur Élites (06/12/2026, demande de Patrick)

Un marché par onglet, chacun avec sa propre règle à seuils (sans probabilité estimée). Onglets de la page : **Tout** (une carte par match, un bandeau par marché retenu), **Victoire domicile**, **+1,5 buts**, **1X −4,5 buts**, **1X** (07/12/2026 ; les onglets 1X +1,5 buts, X2 et −3,5 buts ont été retirés le même jour, voir plus bas).

- Victoire domicile : l'équipe qui reçoit domine nettement l'équipe qui se déplace, et la cote BetPawa le confirme (règle ci-dessous).
- 1X −4,5 buts : combiné « l'équipe qui reçoit ne perd pas ET 4 buts ou moins », règle propre à Élites (section dédiée).
- +1,5 buts : **exactement la sélection de l'onglet Catégories d'Analyse Verdict** pour le marché « Plus de 1,5 » (`docs/CATEGORIES_INTERVALLES.md`), voir la section dédiée.

Code : `moteur_elites/` (`regle.py` la règle victoire domicile, `etude.py` son étude, `plus15.py` la sélection +1,5, `suivi.py` le journal et la page). Paramètres : `moteur_elites/parametres.json`. Page : `pronostics_elites.html` (+ `archetype_elites.js` ; cartes **identiques à celles d'Analyse Verdict, onglet Catégories** (Patrick, 07/12/2026) : bandeau des marchés retenus avec leur cote, la règle remplie en une phrase, la ligne de pari « réussi k sur n » avec sa jauge, puis, carte dépliée, le tableau « Les deux équipes » (xG) et « Derniers matchs » avec les onglets À domicile / À l'extérieur / H2H ; mêmes feuilles de style `af-p1.css` et `af-verif.css`), qui lit `data/elites/pronostics.json` sans rien calculer. Autonome : aucun lien avec les autres moteurs, le Journal ni le générateur de tickets.

## La règle (valeurs de Patrick, version `elites-1`)

Données : saison en cours, même compétition, matchs **strictement avant le jour du match** ; l'équipe qui reçoit = ses **12 derniers matchs à domicile**, la visiteuse = ses **12 derniers matchs à l'extérieur** ; **au moins 5** de chaque côté, sinon aucun pari.

1. Écart de buts marqués (moyenne du domicile − moyenne de l'extérieur) **≥ +1,1**.
2. Écart de buts encaissés (moyenne du domicile − moyenne de l'extérieur) **≤ −0,5**.
3. L'équipe qui reçoit a gagné **au moins 65 %** de ces matchs à domicile.
4. Cote BetPawa de la victoire à domicile **strictement sous 1,40** (sans cote : aucun pari).

Les conditions 1 et 2 forment le « profil ». Comparaisons sur les valeurs exactes (non arrondies). Les seuils ont été trouvés avec Patrick le 06/12/2026 : profil par balayage des écarts (pas de 0,1), puis les deux conditions 3 et 4 ajoutées après l'analyse des échecs (équipes aux bonnes moyennes tirées par quelques gros scores mais qui gagnent peu chez elles ; cotes plus hautes).

## Étude sur Football-Data (`python -m moteur_elites.etude` → `docs/elites_etude.json`)

22 championnats européens, saisons 2021-22 à 2025-26 (snapshots immuables), du 2021-09-28 au 2026-05-31. Chaque match est jugé par la **même fonction** que la production, avec les seuls matchs antérieurs de la même saison et division. Cote : moyenne du marché (Football-Data), pas BetPawa.

| Règle | Matchs | Victoire à domicile |
|---|---|---|
| Tous les matchs jugeables | 28350 | 43,4 % |
| Profil (écarts de buts) | 1755 | 71,1 % |
| Profil + victoires à domicile | 1224 | 73,2 % |
| Profil + cote | 940 | 81,2 % |
| Élites (profil + victoires à domicile + cote) | 766 | 82,4 % |

| Saison | Matchs | Réussite |
|---|---|---|
| 21-22 | 128 | 81,2 % |
| 22-23 | 179 | 83,8 % |
| 23-24 | 185 | 83,2 % |
| 24-25 | 146 | 79,5 % |
| 25-26 | 128 | 83,6 % |

Saisons 2021-24 (période d'où viennent les seuils) : 82,9 % sur 492 ; 2024-26 : 81,4 % sur 274. Environ 153 matchs retenus par saison ; pire série : 6 échecs d'affilée.

| Championnat (20 matchs ou plus) | Matchs | Réussite |
|---|---|---|
| Portugal D1 | 86 | 88,4 % |
| Grèce D1 | 40 | 87,5 % |
| Écosse D1 | 79 | 87,3 % |
| Pays-Bas D1 | 73 | 84,9 % |
| Angleterre D5 | 55 | 83,6 % |
| Italie D1 | 38 | 81,6 % |
| Angleterre D1 | 59 | 81,4 % |
| Turquie D1 | 36 | 80,6 % |
| Belgique D1 | 24 | 79,2 % |
| Espagne D1 | 69 | 78,3 % |
| France D1 | 40 | 75,0 % |
| Angleterre D2 | 38 | 73,7 % |
| Allemagne D1 | 57 | 71,9 % |

**Limites (à rappeler dans tout rapport)** :
- matchs rejoués après coup (étude), pas des pronostics gelés : ce n'est pas un résultat réel du moteur ;
- les seuils ont été choisis en regardant toutes ces saisons : la séparation 2021-24 / 2024-26 n'est pas une validation stricte ;
- la condition de cote fait l'essentiel du gain (profil + cote : 81,2 % ; la condition des victoires à domicile ajoute environ 1 point) ;
- championnats européens seulement : les autres championnats du flux BetPawa (Amérique du Sud, Afrique, Balkans…) ne sont pas couverts par l'étude.

## Rejeu sur l'archive ARCHETYPE (information, avant branchement)

`python -m moteur_elites.suivi rejeu` : la règle rejouée sur les matchs joués de `data/archive_test` (cotes BetPawa prises avant le coup d'envoi). Au 06/12/2026 : **65 victoires à domicile sur 75 matchs (86,7 %)**, du 11/10 au 05/12/2026, cote moyenne 1,225. Rejeu, pas un bilan réel.

## 1X +1,5 buts : retiré (Patrick, 07/12/2026)

Un onglet « 1X et plus de 1,5 buts » a existé le 07/12/2026 (règle victoire domicile + 80 % de matchs à 2 buts ou plus chez soi + cote du plus de 2,5 sous 1,60 : 476 matchs, 87,6 % dans l'étude). Avec la cote BetPawa du combiné exigée à 1,26 ou plus, il ne restait que 3 matchs en 5 saisons (cote réelle de ces combinés : environ 1,10-1,12). Aucun pronostic n'a été gelé pour ce marché ; code, paramètres et onglet retirés.

Recherche faite avant de le retirer (Football-Data, 28 350 matchs ; cote des combinés estimée) : sur les matchs cotés de 1,26 à 1,35, tous marchés confondus (victoire domicile, victoire extérieur, plus et moins de 2,5, 1X, X2, 1X +1,5, 1X −4,5), la réussite réelle suit la cote (environ 73-77 % pour 76-77 % annoncés par la cote). Les filtres statistiques choisis sur 21-22 à 23-24 (80-84 %) retombent à 63-76 % sur 24-25 et 25-26 ; un écart « forme récente contre cote » (Poisson) fait moins bien que le marché. Seul le 1X −4,5 garde plus de 80 % avec une cote de 1,26 ou plus (section suivante). Décision de Patrick : on garde le 1X −4,5.

## Cote minimale du combiné : 1,26 (Patrick, 07/12/2026)

La cote BetPawa du combiné 1X −4,5 doit valoir **1,26 ou plus** (`cote_combine_min` dans `un_x_moins45` ; sans cote du combiné, aucun pari). En production, c'est la vraie cote BetPawa. Dans l'étude, Football-Data n'a pas ces combinés : `cotes_estimees.py` estime la cote BetPawa à partir des cotes 1X2 et plus/moins de 2,5 (modèle de Poisson ajusté, puis facteur calé sur l'archive ARCHETYPE : 0,9098 et 0,9204 ; la décision « 1,26 ou plus » est la même que sur la vraie cote dans 97,5 % et 98,3 % des matchs de l'archive).

Conséquences mesurées (07/12/2026) :
- **1X −4,5** : version 2 + cote du combiné estimée 1,26 ou plus : **84 matchs, 84,5 %** (21-22 à 23-24 : 85,2 % ; 24-25 et 25-26 : 83,3 % ; saison la plus faible 79 %), environ 17 par saison ; sur l'archive ARCHETYPE avec la vraie cote BetPawa 1,26 ou plus : 8 sur 8 (30/10 → 05/12/2026). Petit échantillon.

## Onglet 1X −4,5 buts (combiné, demande de Patrick du 07/12/2026)

Règle (`regle.evaluer_1x45`, paramètres `un_x_moins45`, version `elites-1x45-3` du 07/12/2026 ; 12 derniers matchs au même lieu, 5 minimum) :
- écart de buts encaissés (domicile − extérieur) ≤ −0,5 ; victoires de l'équipe qui reçoit, chez elle ≥ 50 % ;
- buts encaissés par match de l'équipe qui reçoit, chez elle ≤ 0,9 ;
- buts marqués par match de l'équipe qui reçoit, chez elle ≤ 1,7 (version 2, voir plus bas) ;
- moyenne de buts des deux équipes, chacune à son lieu ((marqués + encaissés du domicile + marqués + encaissés de l'extérieur) / 2) ≤ 2,75 ;
- cote BetPawa de la victoire à domicile < 1,60 ; cote BetPawa du plus de 2,5 buts ≥ 1,70 ;
- cote BetPawa du combiné (`dc_total_4.5`, « 1N|moins ») 1,26 ou plus (version 3 ; sans elle, aucun pari).
Gagné si l'équipe qui reçoit ne perd pas ET s'il y a 4 buts ou moins.

Pourquoi pas les écarts de la victoire à domicile : sur ce marché les matchs perdus viennent de deux côtés opposés, les défaites (l'équipe qui reçoit trop faible) et les matchs à 5 buts ou plus (l'équipe qui reçoit trop forte, match trop ouvert). Les écarts de buts seuls plafonnent vers 73 %. Ce qui sépare : une défense solide à domicile, des matchs peu prolifiques, une favorite nette sans l'être à l'excès (cote sous 1,60) et un plus de 2,5 buts peu attendu par le marché.

| Étape | Matchs | 1X et −4,5 réussi |
|---|---|---|
| Tous les matchs jugeables | 28 350 | 60,6 % |
| Profil (écart encaissés ≤ −0,5, victoires à domicile ≥ 50 %) | 6 186 | 67,4 % |
| + encaissés à domicile ≤ 0,9 et moyenne de buts ≤ 2,75 | 2 470 | 70,2 % |
| + cote victoire domicile < 1,60 | 874 | 77,8 % |
| + cote plus de 2,5 buts ≥ 1,70 (version 1) | 483 | 82,6 % |
| + buts marqués à domicile ≤ 1,7 (version 2) | **258** | **86,4 %** |

Par saison : 87,9 / 84,7 / 81,6 / 87,5 / 90,5 % ; 21-22 à 23-24 : 85,2 % sur 176 ; 24-25 et 25-26 : 89,0 % sur 82. Pire série : 3 échecs d'affilée. Environ 52 matchs par saison. Matchs perdus : 15 défaites, 20 matchs à 5 buts ou plus.
Version 2 (« on peut faire mieux ? », 07/12/2026) : sur les 483 matchs de la version 1, chaque variable a été coupée à plusieurs seuils, seule et par paires (réussite exigée sur 21-22 à 23-24 ET sur 24-25 à 25-26). La plus simple qui tient : l'équipe qui reçoit ne marque pas trop chez elle (1,7 but ou moins par match) ; une attaque trop forte fait les matchs à 5 buts. Une variante à deux conditions (écart de buts marqués ≤ 1,0 et l'extérieur perd au moins 40 % de ses matchs dehors : 263 matchs, 87,1 %) a été écartée : 7 sur 10 seulement sur les cotes BetPawa. Ces seuils viennent d'une recherche parmi beaucoup de combinaisons : à confirmer sur le journal réel.
Rejeu sur l'archive ARCHETYPE avec les cotes BetPawa et la cote du combiné exigée : 12 sur 14 (85,7 %) du 30/10 au 05/12/2026, cote moyenne du combiné 1,26 (version 1 : 20 sur 25, 80,0 %). Rejeu, pas un bilan réel.
Limites : cotes Football-Data (moyenne du marché), pas BetPawa (la marge de BetPawa rend la cote du plus de 2,5 un peu plus basse : la condition « 1,70 ou plus » y est un peu plus stricte) ; championnats européens seulement ; seuils choisis en regardant toutes les saisons.

## Onglet +1,5 buts (sélection de l'onglet Catégories)

`moteur_elites/plus15.py` ne réimplémente rien : il lit l'archive du jour comme Analyse Verdict (`archetype_donnees_test.lire_archive`) et appelle `verif_categories`/`fiche_match` sur chaque match à venir ; un match est retenu quand la fiche contient un pari `total_plus_1.5` dans `categories.paris`. Mêmes conditions (intervalle de `data/verif_pronostics/categories_zones.json`), même cote minimale, même version :
- 5 matchs minimum par équipe à son lieu (`n_dom`, `n_ext`, saison en cours, avant le match) ;
- `F2h` ≥ 0,4706 : l'équipe à domicile a marqué 2 buts ou plus dans au moins 47 % de ses matchs à domicile (3 sur 5, 3 sur 6, 4 sur 7, 4 sur 8) ;
- `F2a` ≥ 0,4375 : l'équipe à l'extérieur a marqué 2 buts ou plus dans au moins 44 % de ses matchs à l'extérieur (3 sur 5, 3 sur 6, 4 sur 7, 4 sur 8, 4 sur 9) ;
- `hC` ≥ 0,857 : buts encaissés par match du domicile, à domicile ; `aC` ≥ 1,0 : buts encaissés par match de l'extérieur, dehors ;
- cote BetPawa du plus de 1,5 ≥ 1,24.

Les seuils 47 % / 44 % sont ceux appris par l'étude de Catégories : plus stricts que les 40 % de départ (2 sur 5 ne suffit pas). Si l'onglet Catégories change, Élites suit.

Chiffres de l'étude (repris de Catégories, affichés à part) : 79,2 % sur 664 matchs jamais vus (2017-2020), 82,0 % sur 815 (2025-26), 81,6 % sur 125 avec la cote 1,24 ou plus.

Journal : une ligne par match ET par marché (`marche` = `victoire_domicile`, `plus_1_5` ou `dc_moins_4_5` ; une ancienne ligne sans `marche` vaut victoire domicile). Un +1,5 déjà gelé qui n'est plus retenu avant le coup d'envoi reçoit une ligne « ecarte ». Gagné : victoire domicile si buts domicile > buts extérieur ; +1,5 si 2 buts ou plus ; 1X −4,5 si buts domicile ≥ buts extérieur et 4 buts ou moins. Bilan réel par onglet (`tout`, `victoire_domicile`, `plus_1_5`, `dc_moins_4_5`).

## Cartes (données d'Analyse Verdict)

`plus15.selection` passe chaque match à venir par `verif_pronostic.fiche_match` ; pour chacun il garde la carte d'Analyse Verdict (`equipes`, `buts_attendus`, `xg_source`, `derniers_matchs` avec H2H) et la ligne de pari au format d'Analyse Verdict (`constat`) pour la victoire à domicile (`1`) et le combiné (`1N&total_plus_1.5`) ; le +1,5 reprend la ligne de l'onglet Catégories. Ces données sont gelées dans la fiche (`vf`, `pari`). Une fiche déjà gelée sans carte reçoit UNE ligne de plus quand la carte arrive (même décision) ; la décision ne dépend jamais de la carte.

## Production : journal gelé (`data/elites/journal.jsonl`)

Étape « Moteur Élites » de `pipeline.yml` (`continue-on-error`, après Megapower) : `python -m moteur_elites.suivi pipeline`.
- Matchs : `moteur_omega.donnees.charger_archive` (archive de test, une version par match, cotes du dernier run).
- `geler` : ligne « pronostic » ajoutée quand un match à venir est retenu, ou quand un match déjà gelé change (cote, match écarté). Aucune ligne modifiée ; la **dernière ligne écrite avant le coup d'envoi** fait foi ; rien après le coup d'envoi.
- `resultats` : une ligne « resultat » par match dont la dernière décision avant le coup d'envoi est « retenu » et dont le score est connu ; jamais modifiée.
- `page` : à venir, en cours (6 h), réglés (7 jours), **bilan réel** (seulement les pronostics gelés avant le match) et l'étude, affichée à part.

Tests : `tests/test_moteur_elites.py` (règle : cas retenus et écartés, bornes, anti-fuite, fenêtre ; journal : gel avant le coup d'envoi seulement, match écarté avant le coup d'envoi, règlement unique, bilan ; +1,5 gelé puis réglé, +1,5 abandonné avant le coup d'envoi, ancienne ligne sans marché ; combiné 1X −4,5 : règle, bornes, match trop prolifique, défense, cote du combiné absente ou sous 1,26, gel, 5 buts perdu ; cote estimée ; page : onglets ; étude sur un snapshot minimal).


## Tous les marchés BetPawa à 1,26 ou plus ; onglets 1X, −3,5 buts, X2 (Patrick, 07/12/2026)

Demande : tester tous les marchés proposés par BetPawa, avec la même rigueur, cote minimale 1,26.

Méthode :
- 71 issues de marché, toutes celles que BetPawa cote assez souvent dans l'archive ARCHETYPE (1X2, double chance, plus/moins de 0,5 à 5,5 au total, pour l'équipe qui reçoit et pour celle qui se déplace, les deux marquent, pair/impair, cages inviolées, handicaps à 2 et 3 issues, combinés 1X2 ou double chance avec un total ou « les deux marquent »). Scores exacts et nombre exact de buts laissés de côté (cotes toujours hautes).
- Football-Data n'a pas ces cotes : probabilité tirée d'un modèle de Poisson ajusté aux cotes 1X2 et plus/moins de 2,5, puis cote BetPawa estimée par une droite (log cote contre log probabilité) calée sur les vraies cotes BetPawa de l'archive. Décision « 1,26 ou plus » identique à la vraie cote dans 95 % des matchs ou plus pour la plupart des marchés. Environ 8 % des cotes « double chance + total 2,5 / 3,5 » de l'archive sont incohérentes (défaut de collecte probable).
- Pour chaque issue, matchs à cote estimée 1,26 à 1,80 ; recherche gloutonne de 3 conditions au plus (statistiques des 12 derniers matchs au même lieu, cotes sans marge) maximisant la pire saison ; choix sur 21-22 à 23-24, test sur 24-25 et 25-26, puis l'inverse (choix 23-26, test 21-23).

Constat : à cote 1,26 ou plus, la réussite suit la cote (marché seul : 62 % en moyenne sur 1,26-1,80). Les règles trouvées font 82 % sur les saisons de choix et 68-71 % en moyenne sur les saisons de test : aucune n'atteint 80 % dans les deux sens à la première recherche. Les trois marchés les plus solides (1X, moins de 3,5, X2) ont été repris avec des mesures plus simples (cotes sans marge, sans probabilité du modèle) ; ce sont les trois onglets ajoutés.

Règles (`regle.evaluer_regle`, paramètres `marches_regles`, mesures `regle.mesures`, étude `etude.etude_regle`, cote estimée `cotes_estimees.CALAGE`) — choisies sur les 5 saisons ; « test » = recherche refaite sur 3 saisons puis testée sur les 2 autres, dans les deux sens (le taux à attendre) :

| Onglet | Cote BetPawa jouée | Conditions | Étude 5 saisons | Test (21-24 → 24-26 / 23-26 → 21-23) | Archive, vraies cotes |
|---|---|---|---|---|---|
| 1X | handicap +0,5 domicile, 1,26 à 1,29 | nuls de l'équipe qui reçoit, chez elle ≥ 43 % | 161 matchs, 82,0 % | 88,1 % / 81,8 % | 25 sur 25 |
| −3,5 buts (retiré) | moins de 3,5 buts, 1,26 à 1,28 | l'équipe qui se déplace marque ≥ 1,50 but par match dehors et y gagne ≤ 42 % | 152 matchs, 88,8 % | 88,6 % / 84,8 % | 14 sur 19 |
| X2 (retiré) | double chance X2, 1,26 à 1,33 | chance du nul (cote BetPawa sans marge) ≥ 30 % ; l'équipe qui reçoit marque 2 buts ou plus dans ≥ 14 % de ses matchs chez elle | 171 matchs, 86,0 % | 75,0 % / 83,8 % | 7 sur 8 |

1X joué en handicap +0,5 domicile : c'est la cote étudiée ; avec la cote de la double chance 1X (souvent un peu plus haute), la règle tenait moins bien (test 85,2 % / 72,5 %, archive 23 sur 33). Environ 30 matchs par saison et par marché sur les championnats de l'étude. Sans la cote BetPawa du marché, ou hors de l'intervalle, aucun pari.

### X2 et −3,5 buts retirés (Patrick, 07/12/2026)

Contrôle fait après la sélection de Santa Fe – Medellín en −3,5 buts : on élargit la fourchette de cote de chaque règle et on compare à la cote seule (Football-Data, cote estimée ; archive ARCHETYPE, vraies cotes BetPawa).

| Marché | Cote 1,26 à … | Cote seule (étude) | Avec la règle (étude) | Avec la règle (archive) | Cote seule (archive) |
|---|---|---|---|---|---|
| 1X | 1,29 | 76,2 % (1 569) | 82,8 % (157) | 25 sur 25 | 75,6 % |
| 1X | 1,35 | 73,4 % (4 749) | 75,6 % (553) | 89,8 % (59) | 71,6 % |
| X2 | 1,33 | 76,0 % (1 715) | 85,2 % (169) | 6 sur 7 | 79,0 % |
| X2 | 1,40 | 72,7 % (4 031) | 72,3 % (694) | 81,0 % (21) | 73,3 % |
| −3,5 | 1,28 | 76,8 % (1 803) | 88,0 % (167) | 14 sur 19 | 71,1 % |
| −3,5 | 1,35 | 73,6 % (7 522) | 75,7 % (795) | 78,9 % (57) | 72,5 % |

1X garde son avance sur les vraies cotes ; l'avance de X2 et du −3,5 ne tient que dans leur fourchette étroite (choisie par la recherche, plus fine que la précision de la cote estimée). X2 retiré.

Dernière étude du −3,5 avant de le retirer : association avec la règle du même marché de l'onglet Catégories (xG attendu du domicile < 1,381, de l'extérieur < 1,567, buts marqués domicile à domicile + extérieur à l'extérieur ≤ 3,1 ; mesures de la saison en cours reconstruites sur Football-Data, archive avec ses vraies cotes).

| Cote BetPawa | Cote seule | Élites | Catégories | Élites et Catégories | Archive, vraies cotes (Élites et Catégories) |
|---|---|---|---|---|---|
| 1,26 ou plus | 67,1 % | 65,2 % | 71,7 % | 73,3 % (442) | 23 sur 35 |
| 1,26 à 1,35 | 73,6 % | 75,7 % | 73,4 % | 74,0 % (281) | 14 sur 19 |
| 1,26 à 1,30 | 74,3 % | 79,1 % | 74,1 % | 78,4 % (139) | 8 sur 11 |
| 1,26 à 1,28 | 76,8 % | 88,0 % | 76,0 % | 90,0 % (70) | 4 sur 7 |

La règle de Catégories gagne environ 4 points sur l'ensemble des matchs mais rien à cote égale (BetPawa met déjà les buts attendus dans son prix) ; aucune association ne tient 80 % de façon stable. −3,5 buts retiré. Son seul pronostic gelé (Santa Fe – Medellín, 09/12/2026, que l'onglet Catégories aurait écarté : 1,92 + 1,58 = 3,50 > 3,1) reste écrit dans le journal, mais les lignes d'un marché retiré sont ignorées à la lecture (`suivi._lire`).

