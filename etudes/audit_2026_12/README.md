# Audit du Ticket Accord (09/12/2026)

But : savoir si la réussite du Ticket Accord tient sur un test chronologique **sans fuite** (règles gelées avant les matchs testés), **sans doublons** et **sans chevauchement** entre échantillons. Rapport : `docs/AUDIT_TICKET_ACCORD.md`.

## Données (non versionnées, trop lourdes)

Dossier `donnees/` (ou variable d'environnement `AUDIT_DONNEES`) :

| Fichier | Origine | SHA-256 |
|---|---|---|
| `Matches.csv` | github.com/xgabora/Club-Football-Match-Data-2000-2025, `data/Matches.csv` | `ef224cf2c252f07a842b3bcfd4ba5c718c25cedd8937ffa174a74b86b5ba4221` |
| `base.pkl` | `base.py` (156 549 matchs, 2005-07-29 → 2026-09-03) | `0d5d68c584c54ae6043701c6ac85e3f1d7a5d3815e0aa504f5a8e378e63f94d7` |

Versionnés ici : `prix_betpawa.json` (prix BetPawa par marché appris sur l'archive, pour reconstruire les cotes), `marches_sigma.json` (les 80 marchés de la recherche d'origine de Sigma).

## Ordre d'exécution (depuis la racine du dépôt)

1. `base.py` : la base de rejeu (historique de chaque équipe, même saison et championnat ; cotes de type BetPawa par `cotes.py`).
2. `rejeu_es.py` : Sigma et Élites avec leurs **paramètres actuels** → `p_es.pkl`.
3. `rejeu_verdict.py` : Analyse Verdict (sa propre fonction `constat`) → `p_verdict.pkl`.
4. `accord.py` puis `audit_accord.py` : Ticket Accord avec les paramètres actuels (doublons, périodes, IC par jours).
5. `feats.py` : mesures de Sigma (fonction de production `moteur_sigma.regle.mesures`) pour chaque match → `F.pkl`.
6. `wf_sigma.py` : **Sigma en walk-forward**. Pour chaque saison Y de 2011-12 à 2025-26, la recherche d'origine (millions → choisir → portefeuille, mêmes seuils) est relancée avec seulement Y-6..Y-2 (recherche) et Y-1 (validation, rôle de l'archive) ; le portefeuille obtenu est gelé et joué sur Y.
7. `accord_wf.py` : Ticket Accord rejoué avec ce Sigma gelé ; variantes, par saison, par marché, comparaison aux moteurs seuls.

Code des moteurs : celui du commit indiqué dans le rapport.
