"""Moteur Écart de force (idée de Patrick, 29/12/2026).

Note d'une équipe = buts marqués par match - buts encaissés par match, toute la saison avant le match (tous lieux, 5 matchs minimum).
Écart = note de l'équipe qui reçoit - note de celle qui se déplace. Deuxième mesure : moyenne de buts par match du championnat (30 matchs minimum).
Pour chaque marché, ces deux mesures donnent une chance de réussite (`parametres.json`, courbe apprise par `etude.py`, FIGÉE). Le classement des
équipes n'entre pas (Patrick, 29/12/2026 : testé, il dit la même chose que la note).

Le moteur analyse TOUS les matchs du flux et produit SES PROPRES pronostics (Patrick, 29/12/2026) : aucun pari d'un autre moteur n'est lu.
Trois marchés seulement (`marches`, Patrick, 29/12/2026), choisis sur 4 saisons jamais vues (`etude_saisons.py`) : chance `chance_min` ou plus ET
cote BetPawa de `cote_min` à `cote_max`. Un pari par match : la plus forte chance. Sinon le match est gardé au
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
PAS_DE_COTE = "Aucun des trois marchés n'est coté entre 1,26 et 1,30"
PAS_SUR = "L'écart de force n'est pas assez favorable"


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


def _n(v: float, signe: bool = False) -> str:
    t = f"{abs(v):.2f}".replace(".", ",")
    return t if not signe else ("0,00" if t == "0,00" else ("+" if v > 0 else "−") + t)


def explication(libelle: str, q: float, c: float, bilan: list[int], dom: str, ext: str, f: dict[str, float], P: dict[str, Any]) -> list[str]:
    """Le VRAI calcul du pari, et rien d'autre (Patrick, 29/12/2026) : les deux notes, l'écart, les buts du championnat, la chance, le choix."""
    e = f["ecart"]
    pour = f" pour {dom if e > 0 else ext}" if _n(e) != "0,00" else ""
    return [f"Note de {dom} : marque {_n(f['dom_marque'])}, encaisse {_n(f['dom_encaisse'])} par match, soit {_n(f['note_dom'], True)}.",
            f"Note de {ext} : marque {_n(f['ext_marque'])}, encaisse {_n(f['ext_encaisse'])} par match, soit {_n(f['note_ext'], True)}.",
            f"Écart : {_n(e)}{pour}. Buts dans ce championnat : {_n(f['championnat'])} par match.",
            f"D'après la saison 2025-26, avec cet écart et ce championnat, « {libelle} » passe environ {round(q * 100)} fois sur 100.",
            f"Il en faut {round(P['chance_min'] * 100)} ou plus, avec une cote de {_n(P['cote_min'])} à {_n(P['cote_max'])}. Ici la cote est {_n(c)}.",
            f"Avec cette règle, ce marché a gagné {bilan[0]} fois sur {bilan[1]} sur 4 saisons passées."]


def etoiles(marche: str, q: float, f: dict[str, float], P: dict[str, Any]) -> list[dict[str, Any]]:
    """Étoiles du pari (Patrick, 29/12/2026) : écart très élevé EN FAVEUR de l'équipe du pari, chance très élevée ; avec le vrai bilan de ces paris."""
    e = f["ecart"] if marche.startswith("1") else -f["ecart"]
    L = []
    for cle, v, texte in (("ecart", e, f"Écart très élevé ({_n(e)})"), ("chance", q, f"Chance très élevée ({int(q * 100)} sur 100)")):
        r = P["etoiles"][cle]
        if v >= r["min"] - 1e-9:
            L.append({"cle": cle, "texte": texte, "bilan": r["bilan"]})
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
    for mk, bilan in P["marches"].items():
        c = cote(x, mk)
        if c is None or c < P["cote_min"] - 1e-9 or c > P["cote_max"] + 1e-9 or RM.exclu(mk, PM):
            continue
        cotes += 1
        q = chance(P, mk, f["ecart"], f["championnat"])
        if q < P["chance_min"]:
            continue
        lib = MK.libelle(mk, dom, ext)
        L.append({"marche": mk, "libelle": lib, "famille": MK.famille(mk), "cote": c, "source": SOURCE, "chance": round(q, 4),
                  "etoiles": etoiles(mk, q, f, P),
                  "explication": explication(lib, q, c, bilan, dom, ext, f, P)})
    L.sort(key=lambda p: (-p["chance"], p["marche"]))
    return {"pari": L[0] if L else None, "autres": L[1:3], "raison": None if L else (PAS_SUR if cotes else PAS_DE_COTE)}
