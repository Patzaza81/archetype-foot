"""Moteur Scénarios (Patrick, 21/12/2026) : profils de match qui « amènent » un pari.

Profil d'un match = six mesures au même lieu, sur les 10 derniers matchs de la saison à ce lieu (5 minimum, comme Pat sélection) :
  hM / hE = buts marqués / encaissés par match de l'équipe qui reçoit, à domicile ;
  aM / aE = buts marqués / encaissés par match de l'équipe qui se déplace, à l'extérieur ;
  hP / aP = points par match (3 par victoire, 1 par nul) de chacune à ce lieu.
Un scénario = une ou deux conditions sur ces mesures + un pari (`scenarios.json`, fait par `etude.py`, FIGÉ : le refaire = décision de
Patrick). Pour un match à venir : tous les scénarios remplis dont le pari est coté 1,26 ou plus sur BetPawa
(1,23 pour le plus de 1,5 buts et « l'équipe marque », Patrick 21/12/2026, `cote_min_marche`) ; un pari par match, celui du
scénario le plus sûr (plus haute borne de Wilson sur le contrôle 2018-2026)."""
from __future__ import annotations

import json
import os
from math import sqrt
from typing import Any

from moteur_moteurs import marches as MK
from moteur_moteurs import regle as RM

ICI = os.path.dirname(os.path.abspath(__file__))
FICHIER = os.path.join(ICI, "scenarios.json")
MESURES = {"hM": "l'équipe qui reçoit marque", "hE": "l'équipe qui reçoit encaisse", "aM": "l'équipe qui se déplace marque",
           "aE": "l'équipe qui se déplace encaisse", "hP": "l'équipe qui reçoit prend", "aP": "l'équipe qui se déplace prend"}
N_DERNIERS, N_MIN = 10, 5


def wilson(g: int, n: int, z: float = 1.96) -> float:
    if not n:
        return 0.0
    p = g / n
    return (p + z * z / (2 * n) - z * sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / (1 + z * z / n)


def charger() -> dict[str, Any]:
    with open(FICHIER, encoding="utf-8") as f:
        return json.load(f)


def _pts(L: list[dict]) -> float:
    return sum(3 if m["buts_marques"] > m["buts_encaisses"] else (1 if m["buts_marques"] == m["buts_encaisses"] else 0) for m in L) / len(L)


def profil_listes(H: list[dict], A: list[dict]) -> dict[str, float] | None:
    """Les six mesures à partir des matchs au même lieu (du plus ancien au plus récent) ; None s'il en manque."""
    H, A = H[-N_DERNIERS:], A[-N_DERNIERS:]
    if len(H) < N_MIN or len(A) < N_MIN:
        return None
    moy = lambda L, k: sum(m[k] for m in L) / len(L)
    return {"hM": moy(H, "buts_marques"), "hE": moy(H, "buts_encaisses"), "aM": moy(A, "buts_marques"), "aE": moy(A, "buts_encaisses"),
            "hP": _pts(H), "aP": _pts(A), "nh": len(H), "na": len(A)}


def profil(x: dict[str, Any]) -> dict[str, float] | None:
    return profil_listes(RM.matchs_au_lieu(x, "equipe_dom", True), RM.matchs_au_lieu(x, "equipe_ext", False))


def remplit(f: dict[str, float], conds: list[list]) -> bool:
    return all(f[k] <= v + 1e-9 if op == "<=" else f[k] >= v - 1e-9 for k, op, v in conds)


def texte_condition(conds: list[list]) -> str:
    unite = lambda k, v: ("point" if k in ("hP", "aP") else "but") + ("s" if v >= 2 else "")
    fr = lambda v: f"{v:g}".replace(".", ",")
    return " et ".join(f"{MESURES[k]} {fr(v)} {unite(k, v)} ou {'moins' if op == '<=' else 'plus'} par match" for k, op, v in conds)


def cote(x: dict[str, Any], b: str) -> float | None:
    """Cote BetPawa du pari b dans la fiche du match (`cotes_betpawa`)."""
    c = x.get("cotes_betpawa") or {}
    try:
        if b in ("1", "N", "2"):
            return c["1x2"][b]
        if b in ("1N", "N2", "12"):
            return c["double_chance"][b]
        if b in ("btts_oui", "btts_non"):
            return c["btts"]["Oui" if b == "btts_oui" else "Non"]
        if "&" in b:
            dc, t = b.split("&")
            _, s, l = t.split("_")
            return c[f"dc_total_{l}"][f"{dc}|{s}"]
        q, s, l = b.split("_")
        return c[{"total": "over_under_", "dom": "over_under_domicile_", "ext": "over_under_exterieur_"}[q] + l][s]
    except (KeyError, TypeError, ValueError):
        return None


def cote_min(S: dict[str, Any], marche: str) -> float:
    """Cote BetPawa minimum du pari : 1,23 pour le plus de 1,5 buts et « l'équipe marque » (Patrick, 21/12/2026), 1,26 pour les autres."""
    return float((S.get("cote_min_marche") or {}).get(marche, S["cote_min"]))


def evaluer(x: dict[str, Any], S: dict[str, Any] | None = None) -> dict[str, Any]:
    """-> {"pari": le pari du scénario le plus sûr ou None, "autres": autres scénarios remplis et cotés, "profil": les six mesures}."""
    S = S or charger()
    f = profil(x)
    if f is None:
        return {"pari": None, "autres": [], "profil": None}
    dom, ext = x["domicile"], x["exterieur"]
    H, A = RM.matchs_au_lieu(x, "equipe_dom", True), RM.matchs_au_lieu(x, "equipe_ext", False)
    cands = []
    for s in S["scenarios"]:
        if not remplit(f, s["conditions"]):
            continue
        c = cote(x, s["marche"])
        if c is None or c < cote_min(S, s["marche"]) - 1e-9:
            continue
        v = MK.au_meme_lieu(s["marche"], H[-N_DERNIERS:], A[-N_DERNIERS:])
        cands.append({"marche": s["marche"], "libelle": MK.libelle(s["marche"], dom, ext), "famille": MK.famille(s["marche"]), "cote": c,
                      "source": "Scénarios", "scenario": s["id"], "condition": texte_condition(s["conditions"]),
                      "historique": s["controle"], "saison": s["saison"], "borne": s["borne_controle"], "meme_lieu": v})
    par_marche: dict[str, dict] = {}
    for p in cands:
        if p["marche"] not in par_marche or p["borne"] > par_marche[p["marche"]]["borne"]:
            par_marche[p["marche"]] = p
    L = sorted(par_marche.values(), key=lambda p: -p["borne"])
    return {"pari": L[0] if L else None, "autres": L[1:3], "profil": {k: round(v, 2) for k, v in f.items()}}
