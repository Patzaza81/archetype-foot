"""Moteur Écart de force (idée de Patrick, 29/12/2026).

Note d'une équipe = buts marqués par match - buts encaissés par match, toute la saison avant le match (tous lieux, 5 matchs minimum).
Écart = note de l'équipe qui reçoit - note de celle qui se déplace. Deuxième mesure : moyenne de buts par match du championnat (30 matchs minimum).
Pour chaque marché, ces deux mesures donnent une chance de réussite (`parametres.json`, courbe apprise par `etude.py`, FIGÉE). Le classement des
équipes n'entre pas (Patrick, 29/12/2026 : testé, il dit la même chose que la note).

Deux façons de donner un pari, un seul par match (le plus sûr) :
  1. CONFIRMÉ : un pari gelé d'un autre moteur ou onglet, auquel la méthode donne `chance_min` ou plus, si ce moteur a gagné 75 % ou plus de ses
     vrais paris gelés, terminés et confirmés de la même façon (30 au moins). Appris chaque nuit sur les résultats réels ;
  2. SEUL : le seul marché où la méthode sans aide a tenu avant ET pendant décembre 2026 (`seuls`).
Marchés écartés par Patrick le 20/12 exclus. Autonome, hors tickets, lit les autres moteurs sans les modifier."""
from __future__ import annotations

import json
import math
import os
from typing import Any

from moteur_moteurs import marches as MK
from moteur_moteurs import regle as RM
from moteur_scenarios.regle import cote

ICI = os.path.dirname(os.path.abspath(__file__))
FICHIER = os.path.join(ICI, "parametres.json")
N_MIN_EQUIPE, N_MIN_CHAMPIONNAT = 5, 30
SOURCE = "Écart de force"


def charger() -> dict[str, Any]:
    with open(FICHIER, encoding="utf-8") as f:
        return json.load(f)


def variables(ecart: float, championnat: float) -> list[float]:
    e, c = ecart, championnat - 2.7            # 2,7 = simple recentrage du calcul, sans effet sur le résultat
    return [1.0, e, c, e * e, e * c, c * c]


def chance(P: dict[str, Any], marche: str, ecart: float, championnat: float) -> float | None:
    w = P["courbes"].get(marche)
    if w is None:
        return None
    z = sum(a * b for a, b in zip(w, variables(ecart, championnat)))
    return 1 / (1 + math.exp(-max(-30.0, min(30.0, z))))


def mesures(x: dict[str, Any], totaux: dict[str, Any]) -> dict[str, float] | None:
    """Notes des deux équipes, écart et moyenne de buts du championnat ; None si trop peu de matchs."""
    import verif_pronostic as VP
    a, b = VP.saison_complete(x, "equipe_dom"), VP.saison_complete(x, "equipe_ext")
    if not a or not b or (a.get("n") or 0) < N_MIN_EQUIPE or (b.get("n") or 0) < N_MIN_EQUIPE or a.get("buts_marques") is None or b.get("buts_marques") is None:
        return None
    t, n = VP.championnat_total_avant(x, totaux)
    if n < N_MIN_CHAMPIONNAT:
        return None
    nd, ne = a["buts_marques"] - a["buts_encaisses"], b["buts_marques"] - b["buts_encaisses"]
    return {"note_dom": nd, "note_ext": ne, "ecart": nd - ne, "championnat": t / n, "n_dom": a["n"], "n_ext": b["n"],
            "dom_marque": a["buts_marques"], "dom_encaisse": a["buts_encaisses"], "ext_marque": b["buts_marques"], "ext_encaisse": b["buts_encaisses"]}


def sources(paris: list[dict[str, Any]], sc: dict[str, tuple[int, int]], F: dict[str, dict | None], P: dict[str, Any], PM: dict[str, Any],
            avant: str | None = None) -> dict[str, dict[str, Any]]:
    """Bilan réel de chaque moteur sur ses paris gelés terminés CONFIRMÉS par la méthode. `avant` : jours strictement avant cette date."""
    T: dict[str, list] = {}
    for p in paris:
        mk, mid, jour = p["marche"], p["match_id"], p["coup_d_envoi_utc"][:10]
        if mid not in sc or not F.get(mid) or mk not in P["courbes"] or RM.exclu(mk, PM) or (p["cote"] or 0) < P["cote_min"] - 1e-9 or (avant and jour >= avant):
            continue
        if chance(P, mk, F[mid]["ecart"], F[mid]["championnat"]) < P["chance_min"]:
            continue
        T.setdefault(p["source"], []).append((bool(MK.gagne(mk, *sc[mid])), jour))
    out = {}
    for k, L in T.items():
        g, n = sum(a for a, _ in L), len(L)
        out[k] = {"gagnes": g, "paris": n, "reussite": g / n, "borne": RM.wilson(g, n), "du": min(j for _, j in L), "au": max(j for _, j in L)}
    return out


def retenues(B: dict[str, dict[str, Any]], P: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {k: b for k, b in B.items() if b["paris"] >= P["paris_min"] and b["reussite"] >= P["reussite_min"]}


def evaluer(x: dict[str, Any], f: dict[str, float] | None, candidats: list[dict[str, Any]], C: dict[str, dict[str, Any]],
            P: dict[str, Any], PM: dict[str, Any]) -> dict[str, Any]:
    """-> {"pari": le plus sûr ou None, "autres": les suivants (un par marché)}."""
    if f is None:
        return {"pari": None, "autres": []}
    dom, ext = x["domicile"], x["exterieur"]
    H, A = RM.matchs_au_lieu(x, "equipe_dom", True), RM.matchs_au_lieu(x, "equipe_ext", False)
    L = []

    def ajoute(mk: str, c: float | None, mode: str, source: str, b: dict[str, Any]) -> None:
        if c is None or c < P["cote_min"] - 1e-9 or RM.exclu(mk, PM):
            return
        v = MK.au_meme_lieu(mk, H, A)
        if not v["dom"]["joues"] or not v["ext"]["joues"] or min(v["dom"]["joues"], v["ext"]["joues"]) < P["n_min_lieu"]:
            return
        L.append({"marche": mk, "libelle": MK.libelle(mk, dom, ext), "famille": MK.famille(mk), "cote": c, "source": source, "mode": mode,
                  "chance": round(chance(P, mk, f["ecart"], f["championnat"]), 4), "bilan_source": b, "meme_lieu": v})
    for s in P["seuls"]:
        if chance(P, s["marche"], f["ecart"], f["championnat"]) >= s["chance_min"]:
            g, n = s["etude"]
            ajoute(s["marche"], cote(x, s["marche"]), "seul", SOURCE, {"gagnes": g, "paris": n, "reussite": g / n, "borne": RM.wilson(g, n)})
    for c in candidats:
        b = C.get(c["source"])
        if b and c["marche"] in P["courbes"] and chance(P, c["marche"], f["ecart"], f["championnat"]) >= P["chance_min"]:
            ajoute(c["marche"], c["cote"], "confirme", c["source"], b)
    par: dict[str, dict] = {}
    for p in sorted(L, key=lambda p: (-p["bilan_source"]["borne"], -p["chance"], p["source"])):
        par.setdefault(p["marche"], p)
    L = list(par.values())
    return {"pari": L[0] if L else None, "autres": L[1:3]}
