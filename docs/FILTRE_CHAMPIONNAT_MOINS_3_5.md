# Filtre du championnat sur le moins de 3,5 buts (Patrick, 14/12/2026) — ACTIF depuis le 18/12/2026

Code : `filtre_championnat.py` · réglages : `config/filtre_championnat.json` · données : `data/filtre_championnat/` · tests : `tests/test_filtre_championnat.py`

## La règle

Pour chaque match où un **moins de 3,5 buts** est proposé (combinés compris, comme « X1 + moins de 3,5 »), on prend la **moyenne de buts par
match de son championnat, saison en cours, avec seulement les matchs déjà joués avant le jour du match** :

- moins de **3,0** buts par match : ✅ gardé ;
- **3,0** ou plus : ⚠️ écarté ;
- moins de **30** matchs joués dans la saison : moyenne inconnue, non évaluable.

La moyenne est la même que celle de l'onglet « +2,5 buts » d'Analyse Verdict (`verif_pronostic.totaux_championnats` et
`championnat_total_avant` : rien de recopié). Elle est lue dans les historiques d'équipes du flux commun (`data/archive_test`) :
elle peut différer de quelques centièmes du fichier Football-Data, toutes les équipes d'un championnat n'étant pas dans le flux.

## Mode test (mesure) : rien n'est retiré

- **Partout où le moins de 3,5 est proposé**, la décision est affichée à côté du pari :
  - Analyse Verdict, tous les onglets (Tous, Top 20, Règles, Étude, −3,5 buts, Catégories, Best sélection) : ligne
    « Championnat : 2,67 buts par match ✅ gardé par le filtre (test) » et icône sur les étiquettes de Catégories ; note de la règle et
    bilan réel sous les onglets ;
  - Pat sélection, onglet Robustes (moins de 3,5 de l'onglet Catégories filtré) : phrase sous le pari et icône sur l'étiquette.
- **Gel avant le coup d'envoi** : `data/filtre_championnat/journal.jsonl`, en ajout seulement, empreintes chaînées
  (`verifier_journal`). Une ligne par match quand la moyenne, la décision ou les paris changent ; jamais sans heure de coup d'envoi ni
  après. Chaque ligne liste les paris moins de 3,5 du match : page (verdict, pat), marché, cote, onglets.
- **Bilan réel** : `data/filtre_championnat/bilan.json` (dernier gel avant le coup d'envoi, matchs terminés) : gardés contre écartés,
  par page (`verdict`, `pat`), par onglet (`verdict/categories`…) et `toutes` (chaque match et marché compté une fois), moins de 3,5
  seul (`seul`) et combinés (`combine`) à part.
- Aucun moteur, aucune sélection, aucun ticket ne lit cette décision.

Déroulement : la commande `python verif_pronostic.py page` (workflow `calibration_parallele.yml`, après le pipeline) gèle, écrit le bilan
puis annote la page Verdict ; `python -m pat_selection.suivi pipeline` annote la page de Pat sélection. À la main :
`python filtre_championnat.py geler | bilan | match <match_id>`.

## Pourquoi (étude du 14/12/2026)

Football-Data 2005-2026, 22 championnats, 149 639 matchs, moyenne du championnat calculée avec les matchs joués avant chaque match :

| Moyenne du championnat | Moins de 3,5 réussi |
|---|---|
| moins de 3,0 buts par match | 73,3 % (135 160 matchs) |
| 3,0 ou plus | 64,0 % (14 724 matchs) |

L'écart est de 8 à 10 points dans chaque période de 5 ans (2005-10, 2010-15, 2015-20, 2020-26).
Limite connue : à cote égale (juste prix déduit des cotes moyennes), l'écart disparaît ; la cote tient déjà compte du championnat.
Sur les paris gelés d'Analyse Verdict du 13/11 au 13/12/2026 (un mois) : moins de 3,5 à 3,0 buts ou plus 58,8 % (34 paris), ailleurs
74,6 % (284 paris) : période courte.

## Décision : ACTIF depuis le 18/12/2026 (Patrick)

« Applique le filtre de la moyenne de buts à tous les marchés −3,5 buts d'Analyse Verdict et ses onglets ; vérifie avant sur l'impact
des résultats passés. » Réglage `mode` = `actif` (`config/filtre_championnat.json`).

- `filtre_championnat.retirer_match`, appelé par `verif_pronostic.page_donnees` pour chaque match : un moins de 3,5 écarté (seul ou combiné)
  est RETIRÉ de tous les onglets (Tous, Top 20, Règles, Étude, −3,5 buts, Catégories) ; Best sélection et l'onglet Robustes de Pat sélection,
  qui lisent l'onglet Catégories, ne le voient donc plus. Gardé ou non évaluable : rien ne change. Les autres marchés du match restent.
- Les retirés sont gardés dans `filtre_championnat_retires` (données de la page) : le registre et le bilan « gardés contre écartés »
  continuent de les compter, pour juger le filtre sur la suite.

### Vérification du seuil sur les vrais paris gelés (18/12/2026, `etudes/filtre_championnat_2026_12/seuil.py`)
334 moins de 3,5 distincts d'Analyse Verdict, tous onglets, gelés avant le coup d'envoi, 14/11-17/12/2026 :

| Seuil | Gardés | Écartés |
|---|---|---|
| 2,8 | 162/222 (73 %) | 81/109 (74 %) |
| 2,9 | 200/268 (75 %) | 43/63 (68 %) |
| **3,0** | **221/296 (75 %)** | **22/35 (63 %)** |
| 3,1 | 237/317 (75 %) | 6/14 (43 %) |

En dessous de 2,9 le filtre retirerait des paris aussi bons que les autres ; 3,0 retire des paris nettement moins bons et c'est le seuil
de l'étude Football-Data (149 639 matchs) : gardé. Échantillon court (un mois) : à suivre dans le bilan réel.
