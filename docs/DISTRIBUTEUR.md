# Distributeur central (30/12/2026)

Un seul arbitre pour le parieur : `distributeur/`, réglages `config/distributeur.json`, automatisation `.github/workflows/distribution.yml`,
tests `tests/test_distributeur.py`. Il réunit le rôle du Selector et de « Pronostics des moteurs ». Ces deux moteurs continuent de calculer
et de remplir leur journal, sans être publiés. Aucun moteur n'est modifié : le distributeur lit leurs journaux gelés.

## Choix du pari
1. Liste fixe de spécialistes (une source sur UN marché), dans l'ordre de `config/distributeur.json`.
2. Cote de 1,26 ou plus (1,24 pour plus de 1,5 buts). Marchés écartés par Patrick bloqués : pas de match nul, plus de 2,5 buts, les deux
   marquent, handicaps, seuls ou combinés.
3. Pari passé dans la majorité des matchs de chaque équipe à son lieu, 4 matchs au moins (règle de Patrick du 20/12/2026).
4. Un pari par match : le spécialiste le mieux classé. Le même pari chez plusieurs moteurs compte une fois.
5. Un spécialiste est suspendu tout seul si ses vrais résultats prouvent qu'il est sous 70 % (borne haute de Wilson à 95 %).

## Pourquoi ces spécialistes
Étude `etudes/distributeur_2026_12/validation.py`, résultats `resultats.json` : 156 549 matchs de 2005 à 2026, règles de production rejouées
avec les seuls matchs passés. Chaque source est jugée sur deux périodes que ses règles n'avaient jamais vues. Admis : plus de 70 % sur les deux,
et borne basse de Wilson au-dessus de 70 % sur l'ensemble. Exception à connaître : les limites de Robustes ont été fixées en décembre 2026 au vu
de toute la période, il n'a donc pas de saisons vierges.

- Écarté : « domicile ou nul + moins de 4,5 » de Catégories (8 055 sur 11 467, 70,2 %, borne basse 69,4 %).
- Un pari par match, 2017-2020 : 7 847 sur 10 729, 73,1 % ; par saison 73,7 / 72,6 / 73,1 / 73,2 %. Cotes reconstruites, moyenne 1,30.
  Réussite nécessaire à ces cotes : 77,3 %. Solde : −5,4 pour 100 misés.
- Vrais paris gelés des quatre sources réunis avec la même règle, 25/11 au 28/12/2026 : 382 sur 506, 75,5 %, solde −0,3 pour 100
  (`data/distribution/avant_ouverture.json`, réunis après coup, jamais publiés ensemble).

**Ce que ces chiffres permettent de dire** : réussite entre 72,6 et 73,7 % sur chacune des quatre saisons 2017-2020, 75,5 % sur les vrais paris gelés d'un seul mois. **Ce qu'ils interdisent de dire** : que suivre tous les
paris fait gagner de l'argent. Les pages ne doivent jamais le promettre.

## Principe et contrôles (30/12/2026)
Critère : la fiabilité. L'ordre des spécialistes ne lit ni cote ni gain ; la cote sert seulement de minimum (point 2) et d'information.
Le parieur décide seul de jouer, de sa mise et de ses combinaisons. Un taux est toujours montré avec son nombre de paris et sa période.
Script : `etudes/distributeur_2026_12/controle_fiabilite.py`.
- Règlement : la même fonction (`moteur_moteurs.marches.gagne`) redonne les 71 264 paris anciens et les 506 paris gelés, aucun écart.
- Matchs 2017-2020 avec plusieurs paris possibles (2 200) : le choisi 74,5 %, le moins bien classé 72,3 %, la plus grosse cote 72,4 %.
  Le classement a été établi en partie sur ces saisons. Appris avant 2017 seulement : 91 matchs, trop peu pour conclure.
  Vrais paris gelés : 51 matchs, choisi 38, plus grosse cote 39 : pas de différence visible.
- Comparabilité : le moins de 3,5 buts fait 52 % des paris gelés contre 29 % en 2017-2020. Avec le mélange de marchés d'aujourd'hui, les anciennes
  saisons donnent 72,8 %. Les paris gelés couvrent 94 compétitions, dont beaucoup sont absentes des anciennes saisons.
- Cote minimale : elle écarte des paris fiables. Élites, victoire à domicile sous 1,26 : 1 287 sur 1 499 (85,9 %), saisons 2005-2006 à 2020-2021 ;
  vrais paris gelés 18 sur 23. La changer = décision de Patrick.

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
