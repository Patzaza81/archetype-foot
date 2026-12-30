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

**Ce que ces chiffres permettent de dire** : la réussite est stable, autour de 73 à 75 %. **Ce qu'ils interdisent de dire** : que suivre tous les
paris fait gagner de l'argent. Les pages ne doivent jamais le promettre.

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
