# Onglet « −3,5 buts » d'Analyse Verdict : juste prix du moins de 3,5 buts (Patrick, 12/12/2026)

## Règle

L'onglet montre le marché « moins de 3,5 buts » d'un match **seulement si** :

1. sa cote BetPawa est de **1,26 ou plus** (cote minimale de la page) ;
2. cette cote est **au-dessus de son juste prix** : probabilité juste × cote BetPawa > 1 ;
3. la cote BetPawa et la référence décrivent le même match au même moment : chances 1X2 sans marge de BetPawa et de la référence à **15 points au plus** (contrôle de qualité `verif_juste_prix.comparable` ; au-delà, la cote BetPawa a été prise pendant le match ou le rapprochement s'est trompé).

Aucun autre onglet, moteur ni ticket n'est modifié ; rien ne lit ce juste prix en dehors de l'onglet.

## Juste prix

- **Référence** : les cotes de la bourse **Betfair** (colonnes `BFE`) publiées par Football-Data dans son fichier des matchs à venir (`https://www.football-data.co.uk/fixtures.csv`), ligne plus / moins de 2,5 buts et 1X2, marge retirée.
- Football-Data ne publie pas de cote « moins de 3,5 ». Sa probabilité est déduite des deux marchés publiés par un modèle **figé** (`data/verif_pronostics/juste_prix_moins35.json`, clé `modele`) :
  P(total ≤ 3) = sigmoïde(b0 + b1·l + b2·l² + b3·e + b4·e² + b5·l·e), avec l = logit(P moins de 2,5) et e = |P(1) − P(2)|.
- **Calibrage** : 161 949 matchs joués de 2005-06 à 2025-26 (22 divisions de Football-Data, cotes moyennes des bookmakers). Annoncé contre observé : 56,5 % / 56,5 %, 66,2 % / 66,2 %, 72,7 % / 72,9 %, 77,3 % / 77,0 %, 82,0 % / 82,3 %. La saison 2026-27 n'y entre pas.
  Script : `python etudes/juste_prix_moins35_2026_12/calibrer.py [--historique DOSSIER]`.
- **Périmètre** : seulement les championnats couverts par Football-Data et reliés par `data/correspondances/equipes.json` (même jour à un jour près, mêmes équipes ; deux lignes sur la même clé = doute, aucune n'est prise).

## Registre et gel

- `python verif_pronostic.py page` télécharge le fichier des matchs à venir, puis ajoute au registre `data/verif_pronostics/juste_prix_moins35.jsonl` (ajout seulement, empreintes chaînées, `verif_juste_prix.verifier_registre`) le juste prix des matchs **à venir**, seulement quand les cotes de référence changent. Réseau indisponible : rien n'est écrit, la page garde les relevés déjà enregistrés.
- La fiche lit le **dernier relevé écrit avant le coup d'envoi** ; un relevé postérieur n'est jamais pris.
- Sélection gelée **« moins35 »** dans `journal_selections.jsonl` (avant le coup d'envoi, comme les autres onglets), avec la cote BetPawa, la probabilité juste, la cote juste, l'écart et l'heure du relevé. Le bilan réel (`bilan_selections`, qui donne aussi le rapport par mise pour toutes les sélections) est affiché sous l'onglet.

## Étude (rejeu sur l'archive, pas un résultat réel)

Script : `python etudes/juste_prix_moins35_2026_12/etude_archive.py` → clé `etude` du fichier de paramètres. Règle exacte de l'onglet sur l'archive BetPawa (une version par match, la plus récente, comme la page), cotes Betfair de Football-Data 2026-27 (jamais vues par le calibrage) :

| | Paris | Réussite | Cote moyenne | Rapport |
|---|---|---|---|---|
| Tous les moins de 3,5 reliés (29/09 → 09/12/2026) | 1 351 | 67,7 % | 1,47 | −2,5 % |
| **Règle de l'onglet** (03/10 → 08/12/2026) | **66** | **65,2 %** | 1,61 | **+1,5 %** |
| 1re moitié (avant le 04/11) | 49 | 61,2 % | 1,62 | −2,4 % |
| 2e moitié (à partir du 04/11) | 17 | 76,5 % | 1,58 | +12,7 % |

Échantillon petit et résultat instable d'une moitié à l'autre : **rien n'est prouvé**. L'idée vient du grand échantillon de Football-Data (15 saisons) : les paris Bet365 au-dessus du juste prix Pinnacle de clôture rapportent +4,8 % (78 945 paris), ceux en dessous −9,2 % (319 026). Le résultat réel de la sélection gelée « moins35 » est le seul juge.

Ce que l'étude du 11-12/12/2026 a écarté (même archive, deux moitiés) : filtre Catégories rejoué (830 paris, −5,3 %), taux de réussite des équipes, verdict, tranches de cote, cohérence entre marchés BetPawa, ligues, modèle sur les mesures de la fiche : aucun ne tient sur les deux moitiés. Dans les championnats de Football-Data, les moins de 3,5 de Catégories ne sont presque jamais au-dessus du juste prix (6 à 8 sur 259).

## Code et tests

- `verif_juste_prix.py` ; bloc « −3,5 buts » de `verif_pronostic.fiche_match`, `selections_page`, commande `page` ; `archetype_verif.js` (onglet `moins35`, `noteMoins35`, `phraseMoins35`).
- Tests : `tests/test_verif_juste_prix.py`.
