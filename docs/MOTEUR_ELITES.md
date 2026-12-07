# Moteur Élites (06/12/2026, demande de Patrick)

Un marché par onglet, chacun avec sa propre règle à seuils (sans probabilité estimée). Onglets de la page : **Tout** (une carte par match, un bandeau par marché retenu), **Victoire domicile**, **+1,5 buts**, **1X +1,5 buts**, **1X −4,5 buts** (07/12/2026).

- Victoire domicile : l'équipe qui reçoit domine nettement l'équipe qui se déplace, et la cote BetPawa le confirme (règle ci-dessous).
- 1X +1,5 buts : combiné « l'équipe qui reçoit ne perd pas ET 2 buts ou plus », règle propre à Élites trouvée par une étude semblable à celle de la victoire à domicile (section dédiée).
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

## Onglet 1X +1,5 buts (combiné, demande de Patrick du 07/12/2026)

Règle (`regle.evaluer_1x15`, paramètres `un_x_plus15` de `parametres.json`, version `elites-1x15-1`) : les **4 conditions de la victoire à domicile** (mêmes paramètres), plus
- au moins **80 %** des 12 derniers matchs de l'équipe qui reçoit, chez elle, avec **2 buts ou plus au total** (5 matchs minimum, borne incluse) ;
- cote BetPawa du **plus de 2,5 buts sous 1,60** (1,60 exclu ; sans cote, aucun pari).
Gagné si l'équipe qui reçoit ne perd pas ET s'il y a 2 buts ou plus. Cote affichée : celle du combiné BetPawa (`dc_total_1.5`, « 1N|plus »). **La cote BetPawa du combiné doit valoir 1,26 ou plus** (Patrick, 07/12/2026 ; sans elle, aucun pari ; `regle.exiger_cote_combine`, paramètre `cote_combine_min`, version `elites-1x15-3`).

Étude (mêmes 28 350 matchs Football-Data, `etude.py` → `un_x_plus15` de `docs/elites_etude.json`) :

| Étape | Matchs | 1X et +1,5 réussi |
|---|---|---|
| Tous les matchs jugeables | 28 350 | 52,3 % |
| Profil (écart marqués ≥ +1,1, encaissés ≤ −0,5) | 1 755 | 73,1 % |
| + victoires à domicile ≥ 65 % | 1 224 | 75,2 % |
| + cote victoire domicile < 1,40 (= Élites victoire domicile) | 766 | 83,3 % |
| + cote plus de 2,5 buts < 1,60 | 607 | 85,2 % |
| + matchs à 2 buts ou plus à domicile ≥ 80 % | **476** | **87,6 %** |

Par saison : 85,7 / 89,4 / 86,5 / 87,6 / 89,2 % ; 21-22 à 23-24 : 87,2 % sur 304 ; 24-25 et 25-26 : 88,4 % sur 172. Pire série : 2 échecs d'affilée. Environ 95 matchs par saison.
Ce qu'avaient en commun les matchs perdus à l'étape 607 : surtout des victoires 1-0 (44, un seul but) et des défaites (35) ; l'équipe qui reçoit jouait chez elle des matchs moins riches en buts (84 % de matchs à 2 buts ou plus contre 88 % pour les gagnés ; 76 % de réussite dans le quart le plus bas) et sa cote était plus haute. D'où la dernière condition. Sur les 476 : 32 victoires 1-0, 7 nuls 0-0, 20 défaites.
Rejeu sur l'archive ARCHETYPE avec les cotes BetPawa (`python -m moteur_elites.suivi rejeu`) : 23 sur 25 (92,0 %) du 25/10 au 05/12/2026 avec la cote du combiné exigée, cote moyenne 1,21 (37 sur 42 sans exiger cette cote). Rejeu, pas un bilan réel.
Limites : cotes Football-Data (moyenne du marché), pas BetPawa ; championnats européens seulement ; seuils choisis en regardant toutes les saisons. Tout match retenu ici est aussi retenu en victoire à domicile.

## Cote minimale des combinés : 1,26 (Patrick, 07/12/2026)

Pour les deux combinés, la cote BetPawa du combiné doit valoir **1,26 ou plus** (`cote_combine_min` dans `un_x_plus15` et `un_x_moins45`). En production, c'est la vraie cote BetPawa. Dans l'étude, Football-Data n'a pas ces combinés : `cotes_estimees.py` estime la cote BetPawa à partir des cotes 1X2 et plus/moins de 2,5 (modèle de Poisson ajusté, puis facteur calé sur l'archive ARCHETYPE : 0,9098 et 0,9204 ; la décision « 1,26 ou plus » est la même que sur la vraie cote dans 97,5 % et 98,3 % des matchs de l'archive).

Conséquences mesurées (07/12/2026) :
- **1X +1,5** : sa règle retient des matchs à cote du combiné d'environ 1,10-1,12 ; avec 1,26 minimum, il ne reste que 3 matchs en 5 saisons. Recherche refaite parmi les matchs à cote estimée de 1,26 à 1,50 (4 260 matchs, 67,5 %) : rien de stable au-dessus d'environ 71-73 % (une cote de 1,26 veut déjà dire environ 72-75 % pour le marché). La règle est gardée, la cote minimale appliquée : l'onglet sera presque toujours vide. Une version 2 (cote domicile sous 1,25 : 342 matchs, 90,3 %) a été abandonnée pour cette raison.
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

Journal : une ligne par match ET par marché (`marche` = `victoire_domicile`, `plus_1_5`, `dc_plus_1_5` ou `dc_moins_4_5` ; une ancienne ligne sans `marche` vaut victoire domicile). Un +1,5 déjà gelé qui n'est plus retenu avant le coup d'envoi reçoit une ligne « ecarte ». Gagné : victoire domicile si buts domicile > buts extérieur ; +1,5 si 2 buts ou plus ; 1X +1,5 si buts domicile ≥ buts extérieur et 2 buts ou plus ; 1X −4,5 si buts domicile ≥ buts extérieur et 4 buts ou moins. Bilan réel par onglet (`tout`, `victoire_domicile`, `plus_1_5`, `dc_plus_1_5`, `dc_moins_4_5`).

## Cartes (données d'Analyse Verdict)

`plus15.selection` passe chaque match à venir par `verif_pronostic.fiche_match` ; pour chacun il garde la carte d'Analyse Verdict (`equipes`, `buts_attendus`, `xg_source`, `derniers_matchs` avec H2H) et la ligne de pari au format d'Analyse Verdict (`constat`) pour la victoire à domicile (`1`) et le combiné (`1N&total_plus_1.5`) ; le +1,5 reprend la ligne de l'onglet Catégories. Ces données sont gelées dans la fiche (`vf`, `pari`). Une fiche déjà gelée sans carte reçoit UNE ligne de plus quand la carte arrive (même décision) ; la décision ne dépend jamais de la carte.

## Production : journal gelé (`data/elites/journal.jsonl`)

Étape « Moteur Élites » de `pipeline.yml` (`continue-on-error`, après Megapower) : `python -m moteur_elites.suivi pipeline`.
- Matchs : `moteur_omega.donnees.charger_archive` (archive de test, une version par match, cotes du dernier run).
- `geler` : ligne « pronostic » ajoutée quand un match à venir est retenu, ou quand un match déjà gelé change (cote, match écarté). Aucune ligne modifiée ; la **dernière ligne écrite avant le coup d'envoi** fait foi ; rien après le coup d'envoi.
- `resultats` : une ligne « resultat » par match dont la dernière décision avant le coup d'envoi est « retenu » et dont le score est connu ; jamais modifiée.
- `page` : à venir, en cours (6 h), réglés (7 jours), **bilan réel** (seulement les pronostics gelés avant le match) et l'étude, affichée à part.

Tests : `tests/test_moteur_elites.py` (règle : cas retenus et écartés, bornes, anti-fuite, fenêtre ; journal : gel avant le coup d'envoi seulement, match écarté avant le coup d'envoi, règlement unique, bilan ; +1,5 gelé puis réglé, +1,5 abandonné avant le coup d'envoi, ancienne ligne sans marché ; combiné 1X +1,5 : règle, bornes, gel, sortie avant le coup d'envoi, 1-0 perdu ; combiné 1X −4,5 : règle, bornes, match trop prolifique, défense, gel, 5 buts perdu ; page : onglets ; étude sur un snapshot minimal).
