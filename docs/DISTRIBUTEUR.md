# Distributeur central (30/12/2026)

Un seul arbitre pour le parieur : `distributeur/`, réglages `config/distributeur.json`, automatisation `.github/workflows/distribution.yml`,
tests `tests/test_distributeur.py`. Il réunit le rôle du Selector et de « Pronostics des moteurs ». Ces deux moteurs continuent de calculer
et de remplir leur journal, sans être publiés. Aucun moteur n'est modifié : le distributeur lit leurs journaux gelés.

## Tous les pronostics du tableau (Patrick, 01/01/2027, soir) — EN VIGUEUR
« Je veux qu'elle affiche chaque jour tous les meilleurs pronostics tirés des meilleurs moteurs comme sur ton tableau, rien n'est exclu. Et chaque plaque de
match doit avoir la même configuration et structure que dans les moteurs. » Réglage `tous_les_paris` :
- tous les paris des dix lignes du tableau ci-dessous sont publiés, plusieurs par match s'il y en a. Ne s'appliquent plus : un pari par match, majorité au
  même lieu, 4 matchs, suspension automatique, seconde liste. Restent : la cote minimale du marché, les marchés écartés par Patrick, et une même rencontre
  sous deux identifiants comptée une fois ;
- journal : une ligne `pari` par match ET par marché (`multi: true`), un `retrait` porte son marché, un résultat par pari (`suivi.geler_tous`,
  `suivi.paris_en_vigueur`). L'historique d'avant est lu comme avant ;
- page : une plaque par match, tous ses paris dedans, par jour et par heure. Structure de `pmCarte` (`archetype_moteurs.js`), styles de la page
  Opportunités copiés dans `site/plaque.css`. Le nom court du moteur et le rang sont montrés ;
- mesure sur les vrais paris gelés, du 25/11 au 31/12/2026 : 339 sur 421 (80,5 %, cote moyenne 1,28, il faut 78,1 % à ces cotes) ; depuis le 16/12 : 198 sur 251
  (78,9 %). Marchés choisis sur ces mêmes paris : attendre moins, environ 75 % (voir plus bas).
- **Point orange « Prudence »** (Patrick, 01/01/2027 ; `regle.prudence`) : chez une des deux équipes, pari passé dans moins de la moitié de ses matchs au même lieu
  (ou moins de 4 matchs). Vrais paris du 25/11 au 31/12 : 39 sur 54 (72,2 %) contre 300 sur 367 (81,7 %) pour les autres. Le pari reste affiché.
- *(remplacée le 02/01/2027, voir « Étoiles par marché »)* **Étoile en or** (Patrick, 01/01/2027 ; `regle.etoiles`) : les 10 meilleurs de chaque jour, jamais un pari orange ; d'abord le plus de 1,5 buts de Catégories, puis le
  mieux prouvé chez la moins favorable des deux équipes. Mesure : 156 sur 188 (83,0 %), ni étoile ni orange 144 sur 179 (80,4 %) ; écart faible, ordre choisi sur ces
  mêmes paris : à suivre. Script `etudes/distributeur_2026_12/etoiles_prudence.py`. Étoile et prudence se recalculent depuis le journal gelé (`lieu`).
- *(remplacé le 02/01/2027)* **Point vert** (Patrick, 01/01/2027) : même règle que l'étoile, à partir du 11e du jour ; donc tout pari qui n'est ni étoilé ni orange. **Onglets** de la page : Tout,
  Top 10 (étoile), Réguliers (vert), Prudence (orange) ; un onglet ne montre que les paris de son symbole.
- **Limite connue des trois symboles** : sur 23 669 paris rejoués des anciennes saisons (2005-2025, sans Selector), le passage au même lieu ne sépare pas les paris : orange 76 %,
  50-60 % 74 %, 60-70 % 75 %, 70-80 % 74 %, 80-90 % 74 %. Seule exception trouvée : victoire à domicile d'Élites sous 1,26 (1 287/1 499, 86 %). Patrick informé, symboles
  gardés sur sa décision ; à juger sur les vrais résultats, symbole par symbole.
- Le 1er passage a retiré les matchs à venir de la seconde liste ; ses résultats passés restent comptés à part.

## Étoiles par marché (Patrick, 02/01/2027), en vigueur
« +1,5 buts de Catégories est pris directement en étoile. Chaque marché doit avoir un filtre pour choisir le meilleur avec un bon seuil. Pas de règle généralisée. »
Code `distributeur/filtres.py`, filtres et notes figés `distributeur/filtres.json`, réglage `filtres` de `config/distributeur.json`, tests `tests/test_distributeur.py`.

- **Étoile** : le pari passe le filtre de SON marché (chez le seul moteur autorisé, cote de 1,26 ou plus), jamais un pari orange ; 10 au plus par jour, rangées +1,5 de
  Catégories d'abord, puis par réussite du filtre au test. **Point vert** : même filtre, à partir du 11e. **Point orange** : inchangé. **Sans symbole** : le pari reste affiché
  dans « Tout ». Donnée manquante (coupe, cotes absentes, trop peu de matchs) : pas d'étoile. Le résultat du filtre (`filtre`) est gelé au journal avec le pari.
- **Note** : chance du pari d'après les cotes BetPawa sans marge, même formule que le moteur Opportunités, apprise pour chaque marché sur 2005-2026.

| Marché (moteur) | Filtre | Test 2014-2025, avec étoile | Sans |
|---|---|---|---|
| +1,5 buts (Catégories) | aucun, étoile directe | - | - |
| Domicile gagne (Élites) | note > 75,6 ; domicile encaisse ≤ 0,737 par match chez lui | 67/69 | 355/490 |
| Domicile ou nul + moins de 4,5 (Robustes) | note > 75,5 | 38/44 | 118/165 |
| Extérieur ou nul + moins de 4,5 (Sigma) | extérieur > 1,7 point par match dehors ; matchs à 3 buts ou plus ≤ 60 % ; note > 72 | 172/224 | 565/785 |
| Moins de 3,5 (Robustes) | chance de 3 buts ou plus ≤ 48 % ; extérieur : 2 matchs de suite au plus sans victoire, ≤ 1,8 point sur ses 5 derniers | 722/935 | 1898/2633 |
| Extérieur ou nul (Sigma) | domicile > 1 but par match chez lui et > 1 point sur ses 5 derniers ; nuls du championnat > 26,3 % | 287/369 | 1700/2334 |
| Domicile moins de 2,5 (Sigma) | matchs où le domicile marquerait > 87,5 % ; extérieur ≤ 1,125 point par match | 321/417 | 944/1282 |
| Domicile marque (Sigma) | chance de victoire de l'extérieur ≤ 28,6 % | 1290/1695 | 3428/4684 |
| Extérieur marque (Selector) | domicile encaisse > 1,083 chez lui ; domicile +0,41 point par match sur l'extérieur, chacun à son lieu ; note > 72,1 | 574/735 | 2751/3740 |
| Moins de 4,5 (Selector) | chance de 3 buts ou plus ≤ 64,8 % | 238/305 | 529/743 |

**Méthode** : filtres cherchés avec les saisons d'avant seulement, joués sur la suivante ; famille de filtre choisie sur 2014-2019 puis jugée depuis 2020. Deux exceptions choisies en
voyant toutes les saisons, donc moins sûres : extérieur ou nul, domicile ou nul + moins de 4,5.
**Vrais paris gelés, 27/11 au 31/12/2026** (cote 1,26 ou plus, mesures connues) : filtre passé 77/93 (82,8 %), dont 70/82 hors paris orange ; filtre non passé 222/279 (79,6 %).
L'écart vient surtout du +1,5 buts (20/23). Échantillon petit : à suivre, marché par marché. Ancienne étoile, jours de plus de 10 paris : 63/80, les autres 144/179.
**Retour arrière** : `"filtres": false` remet l'étoile du 01/01/2027.

## Liste du 01/01/2027 (Patrick) : les dix marchés, en vigueur (le choix d'un seul pari par match et la seconde liste ne le sont plus)
« La page les pronostics du jour doit entrer cette nouvelle configuration, avec un tableau de classement par moteur et par rang de réussite. »
Dix marchés, chacun chez son meilleur moteur en vrais résultats, et seulement si la règle a passé 70 % sur d'anciennes saisons. Ordre de choix fixe :

| Ordre | Marché | Moteur | Anciennes saisons |
|---|---|---|---|
| 1 | plus de 1,5 buts (pris tel quel, 4 matchs au même lieu) | Catégories | 764/1017 |
| 2 | moins de 3,5 buts | Robustes | 3092/4232 |
| 3 | domicile ou nul + moins de 4,5 | Robustes | 176/233 |
| 4 | extérieur ou nul + moins de 4,5 | Sigma | 725/1013 |
| 5 | victoire à domicile (toute cote) | Élites | 1287/1499 sous 1,26 ; 615/834 au-dessus |
| 6 | extérieur ou nul | Sigma | 2226/3038 |
| 7 | l'extérieur marque | Selector | 4172/5610 |
| 8 | domicile moins de 2,5 | Sigma | 1765/2398 |
| 9 | moins de 4,5 buts | Selector | 937/1276 |
| 10 | le domicile marque | Sigma | 6988/9405 |

Selector : `data/selector/modele.json`, `controle_marches`, paris retenus hors échantillon (2011-2025 ; « l'extérieur marque » = `cage_dom_non`). Les lignes 3 et 4
n'étaient pas admises par la règle du 30/12 (borne basse 69,6 % et 68,7 %, sous 70 %) : ajoutées sur décision de Patrick, à surveiller en premier.

- **Seconde liste** : les paris d'Analyse Verdict hors Catégories n'y entrent plus (réglage retiré le soir même avec la seconde liste) : rejouée sur 20 saisons, sa règle ne fait
  pas mieux que les paris qu'elle refuse (`docs/ETUDE_REJEU_20_SAISONS.md`).
- **Tableau** (`suivi.classement`, clé `classement` de `site/donnees/pronostics.json`) : vrais paris gelés et terminés de chaque ligne, du meilleur au moins
  bon, recalculé à chaque passage ; le nombre est toujours montré, personne n'est écarté pour un petit nombre. Le moteur est nommé là, pas sur les cartes.
- **Cartes** : première liste par rang du tableau puis par heure ; seconde liste par heure. Le journal porte la configuration (`config`).
- **Mesure** (scripts `configuration_2027_01_01*.py`), vrais paris gelés du 25/11 au 31/12/2026 : première liste 251/307 (81,8 %) contre 417/555 (75,1 %) avant ;
  les deux listes 612/807 (75,8 %) contre 1002/1349 (74,3 %). **Ces marchés ont été choisis sur ces mêmes paris.** Choisir chaque jour les
  meilleurs marchés avec le passé seulement donne 72 à 74 % du 16 au 31/12, comme avant (73,9 %) : attendre environ 75 %, pas 82 %.
- Retour arrière : remettre `tests/fixtures/distributeur_2026_12_30.json` à la place de `config/distributeur.json`.

Le reste de ce document décrit la mécanique (inchangée) et la liste du 30/12/2026.

## Choix du pari
1. Liste fixe de spécialistes (une source sur UN marché), dans l'ordre de `config/distributeur.json`.
2. Cote de 1,26 ou plus (1,24 pour plus de 1,5 buts), sauf la victoire à domicile validée par Élites : aucune cote minimale (Patrick, 30/12/2026). Marchés écartés par Patrick bloqués : pas de match nul, plus de 2,5 buts, les deux
   marquent, handicaps, seuls ou combinés.
3. Pari passé dans la majorité des matchs de chaque équipe à son lieu, 4 matchs au moins (règle de Patrick du 20/12/2026).
4. Un pari par match : le spécialiste le mieux classé. Le même pari chez plusieurs moteurs compte une fois. Une rencontre (date, deux équipes)
   n'a jamais deux paris, même sous deux identifiants ; si un doublon arrive quand même, la page d'avant est gardée (`regle.doublons`).

## Pourquoi ces spécialistes
Étude `etudes/distributeur_2026_12/validation.py`, résultats `resultats.json` : 156 549 matchs de 2005 à 2026, règles de production rejouées
avec les seuls matchs passés. Chaque source est jugée sur deux périodes que ses règles n'avaient jamais vues. Admis : plus de 70 % sur les deux,
et borne basse de Wilson au-dessus de 70 % sur l'ensemble. Exception à connaître : les limites de Robustes ont été fixées en décembre 2026 au vu
de toute la période, il n'a donc pas de saisons vierges.

- Écarté : « domicile ou nul + moins de 4,5 » de Catégories (8 055 sur 11 467, 70,2 %, borne basse 69,4 %).
- Un pari par match, 2017-2020 : 8 099 sur 11 001, 73,6 %. Cotes reconstruites, moyenne 1,29. Réussite nécessaire à ces cotes : 77,7 %.
  Solde : −5,2 pour 100 misés.
- Vrais paris gelés des quatre sources réunis avec la même règle, 25/11 au 29/12/2026 : 411 sur 549, 74,9 %, solde −1,8 pour 100
  (`data/distribution/avant_ouverture.json`, réunis après coup, jamais publiés ensemble).

**Ce que ces chiffres permettent de dire** : 73,6 % sur 2017-2020, 74,9 % sur les vrais paris gelés de cinq semaines. **Ce qu'ils interdisent de dire** : que suivre tous les
paris fait gagner de l'argent. Les pages ne doivent jamais le promettre.

## Principe et contrôles (30/12/2026)
Critère : la fiabilité. L'ordre des spécialistes ne lit ni cote ni gain ; la cote sert seulement de minimum (point 2) et d'information.
Le parieur décide seul de jouer, de sa mise et de ses combinaisons. Un taux est toujours montré avec son nombre de paris et sa période.
Script : `etudes/distributeur_2026_12/controle_fiabilite.py`.
- Règlement : la même fonction (`moteur_moteurs.marches.gagne`) redonne les 71 264 paris anciens et les 549 paris gelés, aucun écart.
- Matchs 2017-2020 avec plusieurs paris possibles (2 326) : le choisi 75,3 %, le moins bien classé 72,5 %, la plus grosse cote 72,7 %.
  Le classement a été établi en partie sur ces saisons.
- Comparabilité : avec le mélange de marchés d'aujourd'hui, les anciennes saisons donnent 73,2 %. Les paris gelés couvrent beaucoup de
  compétitions absentes des anciennes saisons.

## Élites : victoire à domicile sous 1,26 (Patrick, 30/12/2026)
Seuil : aucune cote minimale. Toutes les tranches de cote dépassent 81 % (2005-2020). Les critères d'Élites ne changent pas
(`moteur_elites/parametres.json` : 12 derniers matchs au même lieu, 5 minimum ; +1,1 but marqué ; −0,5 encaissé ; 65 % de victoires à domicile ;
cote sous 1,40). Restent aussi : majorité au même lieu, 4 matchs, suspension automatique. Aucun autre marché ni moteur n'est concerné.
| Saisons | Gagnés | Réussite |
|---|---|---|
| 2005-2008 | 236 sur 277 | 85,2 % |
| 2009-2012 | 280 sur 332 | 84,3 % |
| 2013-2016 | 416 sur 484 | 86,0 % |
| 2017-2020 | 355 sur 406 | 87,4 % |
| 2021-2025 (saisons de réglage d'Élites, non comptées dans la preuve) | 416 sur 502 | 82,9 % |

- Paris gelés par Élites : 18 sur 23. Après les contrôles du distributeur : 16 sur 19, du 11 au 28/12/2026. Échantillon encore petit.
- La tranche est jugée, classée (première), affichée et suspendue à part des victoires cotées 1,26 ou plus (615 sur 834, 73,7 %).
- 2017-2020 : sur 134 matchs elle remplace un autre pari ; elle gagne 119 fois, le pari remplacé 103 fois.

## Seconde liste, « Plus de pronostics » (Patrick, 30/12/2026 : trop peu de pronostics)
La première liste et ses règles ne changent pas. Un match sans pari dans la première liste reçoit au plus un pari de la seconde
(`regle.second_choix`), même cote minimale, mêmes marchés écartés, 4 matchs au même lieu :
1. le pari du spécialiste écarté par la seule règle de la majorité au même lieu ;
2. sinon le pari du moteur dont les vrais paris gelés sur ce marché dépassent 70 % (30 paris au moins ; 20 ou 50 donnent le même résultat),
   le mieux prouvé d'abord.
Cote sous 1,40 (`autres_cote_max_exclue`, Patrick, 30/12/2026) : au-dessus, les paris de cette liste ne passaient que 167 fois sur 258 (64,7 %),
contre 524 sur 707 (74,1 %) en dessous. Un autre pari du match, sous 1,40, prend la place s'il existe. La première liste n'est pas concernée
(54 sur 72 à 1,40 et plus). La limite a été choisie sur ces mêmes jours : à revérifier sur les résultats suivants.
Ligne de journal `niveau: 2`, bilan à part (`resultats.json`, `autres`), affichée sous la première liste.
Vraie réussite, jour par jour avec les seuls paris déjà terminés (`etudes/distributeur_2026_12/seconde_liste.py`), 25/11 au 29/12/2026 :
première liste 411 sur 549 (74,9 %, 15,7 par jour), seconde 570 sur 772 (73,8 %, 22,1 par jour), les deux 981 sur 1 321 (74,3 %, 37,7 par jour).

## Fichiers
| Fichier | Contenu |
|---|---|
| `data/distribution/journal_AAAA-MM.jsonl` | paris, retraits, résultats ; ajout seul, chaque ligne liée à la précédente (`python -m distributeur.suivi verifier`) |
| `data/distribution/abonnes.json` | paris à venir complets, hors du site |
| `site/donnees/pronostics.json` | ce que tout visiteur peut lire ; en accès « abonnes », les paris réservés y sont SANS le pari |
| `site/donnees/resultats.json` | tous les résultats, gagnés et perdus |
| `site/donnees/offre.json` | accès, offres, moyens de paiement (`config/commercial.json`) |

## Ajouter un moteur
Son journal gelé → un lecteur dans `moteur_moteurs/sources.py` → l'étude sur des saisons qu'il n'a jamais vues → une ligne dans la configuration.
Ni la page ni la publication ne changent.

## Retour arrière
Annuler la fusion suffit : aucun fichier existant n'est modifié par ce lot, sauf une ligne ajoutée à `CLAUDE.md`.
