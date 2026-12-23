"""Pat sélection — onglet « Les deux marquent » (Patrick, 23/12/2026).

Règle à trois conditions pour « les deux équipes marquent : oui », avec l'écart de points au classement demandé par Patrick comme paramètre :
1. cote BetPawa entre `cote_min` (1,26) et `cote_max` (1,40), bornes comprises ;
2. l'équipe qui reçoit a marqué dans au moins `part_min` (75 %) de ses matchs à domicile de la saison ;
3. moins de `ecart_max` (10) points d'écart entre les deux équipes au classement.
Minimum `n_min` (4) matchs au même lieu pour chaque équipe (règle de Patrick du 07/11/2026).

Écart de points : le tableau Matchendirect relevé avant le match (`data/classements_matchs.json`), sinon les points recalculés sur les matchs
de la saison (3 par victoire, 1 par nul, domicile et extérieur). Aucun match connu : pas d'écart, donc pas de pari.

Étude (`etudes/deux_marquent_2026_12/`) : seuils cherchés sur les matchs du 28/09 au 14/11/2026, vérifiés ensuite sur ceux du 15/11 au 04/12,
puis du 05/12 au 22/12. C'est une étude sur des matchs passés, choisie parmi beaucoup de règles : le bilan réel est celui des paris gelés de l'onglet.
"""
from __future__ import annotations

import json
import os
from typing import Any

from . import matrice as M

MARCHE = "btts"
CLASSEMENTS = os.path.join(M.RACINE, "data", "classements_matchs.json")


def tableaux(chemin: str | None = None) -> dict[str, dict[str, Any]]:
    """match_id -> classement affiché sur les cartes (rang, points, matchs joués), relevé avant le coup d'envoi."""
    try:
        with open(chemin or CLASSEMENTS, encoding="utf-8") as f:
            return {k: v for k, v in (json.load(f).get("matchs") or {}).items() if "dom" in v}      # sans les coupes (division seulement)
    except (OSError, ValueError):
        return {}


def _scores(x: dict[str, Any], equipe: str, domicile: bool) -> list[tuple[int, int]]:
    from moteur_moteurs.regle import matchs_au_lieu           # lecture seule : matchs de la saison, avant le match, au lieu demandé
    return [(int(m["buts_marques"]), int(m["buts_encaisses"])) for m in matchs_au_lieu(x, equipe, domicile)]


def ecart(x: dict[str, Any], T: dict[str, dict[str, Any]]) -> dict[str, Any] | None:
    """{dom: {points, joues, rang}, ext: {...}, ecart_points (domicile moins extérieur), source} ou None si un classement manque."""
    t = T.get(str(x.get("match_id")))
    if t:
        c = {k: {"rang": t[k][0], "points": t[k][1], "joues": t[k][2]} for k in ("dom", "ext")}
        source = "tableau"
    else:
        c = {}
        for k, eq in (("dom", "equipe_dom"), ("ext", "equipe_ext")):
            L = _scores(x, eq, True) + _scores(x, eq, False)
            c[k] = {"rang": None, "points": M.points(L), "joues": len(L)}
        source = "calcul"
    if not c["dom"]["joues"] or not c["ext"]["joues"]:
        return None
    return {**c, "ecart_points": c["dom"]["points"] - c["ext"]["points"], "source": source}


def evaluer(x: dict[str, Any], hist: Any, P: dict[str, Any], T: dict[str, dict[str, Any]] | None = None) -> dict[str, Any] | None:
    """Même forme de sortie que `matrice.evaluer`. None : moins de `n_min` matchs au même lieu pour l'une des équipes."""
    H, A = _scores(x, "equipe_dom", True), _scores(x, "equipe_ext", False)
    if min(len(H), len(A)) < P["n_min"]:
        return None
    C = ecart(x, tableaux() if T is None else T)
    cote = ((x.get("cotes_betpawa") or {}).get("btts") or {}).get("Oui")
    marque, part = sum(m > 0 for m, _ in H), sum(m > 0 for m, _ in H) / len(H)
    e = None if C is None else abs(C["ecart_points"])
    conditions = [
        {"cle": "cote", "valeur": cote, "passe": cote is not None and P["cote_min"] - 1e-9 <= cote <= P["cote_max"] + 1e-9},
        {"cle": "domicile_marque", "valeur": [marque, len(H)], "passe": part >= P["part_min"] - 1e-9},
        {"cle": "ecart", "valeur": e, "passe": e is not None and e < P["ecart_max"]}]
    admis = all(c["passe"] for c in conditions)
    deux = lambda L: sum(m > 0 and n > 0 for m, n in L)
    r = {"marche": MARCHE, "libelle": next(l for k, l, _, _ in M.MARCHES if k == MARCHE), "cote": cote, "reussis": marque, "matchs": len(H),
         "taux": round(part, 4), "retenu": conditions[1]["passe"] and conditions[2]["passe"], "admis": admis}
    return {"marches": [r], "paris": [MARCHE] if admis else [], "profil": None, "conditions": conditions, "matchs": 0, "n_dom": len(H), "n_ext": len(A),
            "exemples": [], "classement": C,
            "meme_lieu": {"dom": [deux(H), len(H)], "ext": [deux(A), len(A)], "ext_marque": [sum(m > 0 for m, _ in A), len(A)]}}
