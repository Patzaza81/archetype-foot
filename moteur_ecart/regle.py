"""Moteur Écart de force (idée de Patrick, 29/12/2026).

Note d'une équipe = buts marqués par match - buts encaissés par match, toute la saison avant le match (tous lieux, 5 matchs minimum).
Écart = note de l'équipe qui reçoit - note de celle qui se déplace. Deuxième mesure : moyenne de buts par match du championnat (30 matchs minimum).
Pour chaque marché, ces deux mesures donnent une chance de réussite (`parametres.json`, courbe apprise par `etude.py`, FIGÉE). Le classement des
équipes n'entre pas (Patrick, 29/12/2026 : testé, il dit la même chose que la note).

Le moteur analyse TOUS les matchs du flux et produit SES PROPRES pronostics (Patrick, 29/12/2026) : aucun pari d'un autre moteur n'est lu.
Le pourcentage est ensuite réglé marché par marché sur les matchs réels (`reelle`). Un pari par match : la plus forte chance réglée, si elle atteint `chance_min`, coté 1,26 ou plus sur BetPawa. Sinon le match est gardé au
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


def reelle(P: dict[str, Any], marche: str, q: float | None) -> float | None:
    """Le pourcentage RÉGLÉ du marché (Patrick, 29/12/2026 : « tous les marchés ne se valent pas ») : ce que valent vraiment `q` % annoncés sur ce
    marché, appris sur les matchs terminés cotés 1,26 ou plus chez BetPawa. None sous 50 % annoncés : pas réglé."""
    r = P["reglage"].get(marche)
    if q is None or r is None or q < 0.5:
        return None
    return 1 / (1 + math.exp(-(r[0] + r[1] * math.log(q / (1 - q)))))


def seuil(P: dict[str, Any], marche: str) -> float:
    """Pourcentage annoncé qu'il faut sur ce marché pour que le pourcentage réglé atteigne `chance_min`."""
    a, b = P["reglage"][marche]
    return 1 / (1 + math.exp(-(math.log(P["chance_min"] / (1 - P["chance_min"])) - a) / b))


def _n(v: float, signe: bool = False) -> str:
    t = f"{abs(v):.2f}".replace(".", ",")
    return t if not signe else ("0,00" if t == "0,00" else ("+" if v > 0 else "−") + t)


def explication(libelle: str, q: float, r: float, dom: str, ext: str, f: dict[str, float], cote_min: float) -> list[str]:
    """Le VRAI calcul du pari, et rien d'autre (Patrick, 29/12/2026) : les deux notes, l'écart, les buts du championnat, la chance, le choix."""
    e = f["ecart"]
    pour = f" pour {dom if e > 0 else ext}" if _n(e) != "0,00" else ""
    return [f"Note de {dom} : marque {_n(f['dom_marque'])}, encaisse {_n(f['dom_encaisse'])} par match, soit {_n(f['note_dom'], True)}.",
            f"Note de {ext} : marque {_n(f['ext_marque'])}, encaisse {_n(f['ext_encaisse'])} par match, soit {_n(f['note_ext'], True)}.",
            f"Écart : {_n(e)}{pour}. Buts dans ce championnat : {_n(f['championnat'])} par match.",
            f"D'après la saison 2025-26, avec cet écart et ce championnat, « {libelle} » passe environ {round(q * 100)} fois sur 100.",
            f"Réglage de ce marché, d'après les vrais matchs cotés {_n(cote_min)} ou plus : {round(r * 100)} fois sur 100.",
            f"C'est le plus fort des paris cotés {_n(cote_min)} ou plus sur ce match."]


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
        r = reelle(P, mk, q)
        if r is None or r < P["chance_min"]:
            continue
        lib = MK.libelle(mk, dom, ext)
        L.append({"marche": mk, "libelle": lib, "famille": MK.famille(mk), "cote": c, "source": SOURCE, "chance": round(r, 4), "chance_brute": round(q, 4),
                  "explication": explication(lib, q, r, dom, ext, f, P["cote_min"])})
    L.sort(key=lambda p: (-p["chance"], p["marche"]))
    return {"pari": L[0] if L else None, "autres": L[1:3], "raison": None if L else (PAS_SUR if cotes else PAS_DE_COTE)}
