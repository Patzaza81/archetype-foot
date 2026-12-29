"""Moteur Écart de force (idée de Patrick, 29/12/2026).

Note d'une équipe = buts marqués par match - buts encaissés par match, toute la saison avant le match (tous lieux, 5 matchs minimum).
Écart = note de l'équipe qui reçoit - note de celle qui se déplace. Deuxième mesure : moyenne de buts par match du championnat (30 matchs minimum).
Pour chaque marché, ces deux mesures donnent une chance de réussite (`parametres.json`, courbe apprise par `etude.py`, FIGÉE). Le classement des
équipes n'entre pas (Patrick, 29/12/2026 : testé, il dit la même chose que la note).

Le moteur analyse TOUS les matchs du flux et produit SES PROPRES pronostics (Patrick, 29/12/2026) : aucun pari d'un autre moteur n'est lu.
Un pari par match : le marché à la plus forte chance, si elle atteint `chance_min`, coté 1,26 ou plus sur BetPawa. Sinon le match est gardé au
journal avec la raison. Chaque pari porte son explication en mots simples. Marchés écartés par Patrick le 20/12 exclus. Hors tickets."""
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
TROP_PEU = "Trop peu de matchs joués pour noter les deux équipes"
PAS_DE_COTE = "Aucun marché coté assez haut sur BetPawa"
PAS_SUR = "Aucun marché assez sûr"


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


def _n(v: float) -> str:
    return f"{v:.1f}".replace(".", ",")


def constat(marche: str, dom: str, ext: str, f: dict[str, float]) -> str:
    """Ce qui fait gagner ou perdre le pari. Buts attendus d'une équipe = moyenne de ce qu'elle marque et de ce que l'autre encaisse."""
    bd, be = (f["dom_marque"] + f["ext_encaisse"]) / 2, (f["ext_marque"] + f["dom_encaisse"]) / 2
    issues = {"1": f"{dom} doit gagner le match", "2": f"{ext} doit gagner le match",
              "1N": f"seule une défaite de {dom} fait perdre ce pari", "N2": f"seule une défaite de {ext} fait perdre ce pari"}
    L = []
    for c in marche.split("&"):
        if c in issues:
            L.append(issues[c]); continue
        qui, sens, ligne = c.split("_")
        n = int(float(ligne)) + 1
        b, nom = {"total": (bd + be, "dans le match"), "dom": (bd, f"pour {dom}"), "ext": (be, f"pour {ext}")}[qui]
        L.append(f"on attend environ {_n(b)} but{'s' if b >= 2 else ''} {nom}, " + (f"il en faut {n} pour gagner" if sens == "plus" else f"il en faut {n} pour perdre"))
    t = " ; ".join(L)
    return t[0].upper() + t[1:] + "."


def explication(marche: str, dom: str, ext: str, f: dict[str, float], v: dict[str, dict]) -> list[str]:
    """Le pourquoi du pari, en phrases simples, avec les chiffres réels du match."""
    e = f["ecart"]
    fort, faible = (dom, ext) if e >= 0 else (ext, dom)
    L = [f"{dom} marque {_n(f['dom_marque'])} but par match et en encaisse {_n(f['dom_encaisse'])}.",
         f"{ext} marque {_n(f['ext_marque'])} but par match et en encaisse {_n(f['ext_encaisse'])}."]
    niveau = "Les deux équipes sont de force proche" if abs(e) < 0.3 else f"{fort} est {'nettement ' if abs(e) >= 1 else ''}plus fort que {faible}"
    total = f"dans ce championnat, il y a {_n(f['championnat'])} buts par match"
    L.append(f"{niveau} ; {total}.")
    L.append(f"Ce pari est passé {v['dom']['passe']} fois sur {v['dom']['joues']} chez {dom} à domicile, "
             f"et {v['ext']['passe']} fois sur {v['ext']['joues']} chez {ext} à l'extérieur.")
    L.append(constat(marche, dom, ext, f))
    return L


def evaluer(x: dict[str, Any], f: dict[str, float] | None, P: dict[str, Any], PM: dict[str, Any]) -> dict[str, Any]:
    """-> {"pari": le plus sûr ou None, "autres": les deux suivants, "raison": pourquoi aucun pari}."""
    if f is None:
        return {"pari": None, "autres": [], "raison": TROP_PEU}
    dom, ext = x["domicile"], x["exterieur"]
    H, A = RM.matchs_au_lieu(x, "equipe_dom", True), RM.matchs_au_lieu(x, "equipe_ext", False)
    if min(len(H), len(A)) < P["n_min_lieu"]:
        return {"pari": None, "autres": [], "raison": TROP_PEU}
    L, cotes = [], 0
    for mk in P["courbes"]:
        c = cote(x, mk)
        if c is None or c < P["cote_min"] - 1e-9 or RM.exclu(mk, PM):
            continue
        cotes += 1
        q = chance(P, mk, f["ecart"], f["championnat"])
        if q < P["chance_min"]:
            continue
        v = MK.au_meme_lieu(mk, H, A)
        L.append({"marche": mk, "libelle": MK.libelle(mk, dom, ext), "famille": MK.famille(mk), "cote": c, "source": SOURCE, "chance": round(q, 4),
                  "meme_lieu": v, "explication": explication(mk, dom, ext, f, v)})
    L.sort(key=lambda p: (-p["chance"], p["marche"]))
    return {"pari": L[0] if L else None, "autres": L[1:3], "raison": None if L else (PAS_SUR if cotes else PAS_DE_COTE)}
