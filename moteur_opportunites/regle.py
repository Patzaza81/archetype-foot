"""Moteur Opportunités (Patrick, 01/01/2027) : les paris au meilleur taux de réussite pour une cote qui vaut le coup (1,26 à 1,50).

Une bibliothèque FIGÉE de scénarios (`scenarios.json`) : un scénario = deux ou trois conditions sur les cotes et les deux équipes, un marché, une
bande de cote. Chacun a été trouvé sur 2005-2018 puis revérifié sur 2019-2026 (Football-Data). Les matchs BetPawa de fin 2026 n'ont servi qu'au contrôle.
La chance d'un pari est calculée sur les cotes BetPawa du match sans la marge (`chances.json`, appris sur 121 847 matchs) : mesuré sur des matchs
jamais vus, c'est elle qui dit le vrai taux, pas le taux passé du scénario (docs/MOTEUR_OPPORTUNITES.md).
Le plus de 1,5 buts de l'onglet Catégories est pris tel quel et prioritaire (Patrick). Autonome, hors tickets de la note."""
from __future__ import annotations

import json
import math
import os
from bisect import bisect_left
from datetime import date
from typing import Any

from moteur_moteurs import marches as MK
from moteur_scenarios.regle import cote

ICI = os.path.dirname(os.path.abspath(__file__))
CATEGORIES = "Onglet Catégories"
SOURCE = "Opportunités"
TROP_PEU = "Trop peu de matchs joués par les deux équipes ou dans le championnat"
PAS_DE_COTE = "Cotes BetPawa manquantes"
AUCUN = "Aucun scénario rempli à une cote de 1,26 à 1,50"


def charger() -> dict[str, Any]:
    lire = lambda n: json.load(open(os.path.join(ICI, n), encoding="utf-8"))       # noqa: SIM115
    return {**lire("scenarios.json"), "chances": lire("chances.json")}


# ---------- mesures ----------
def _jour(d: str) -> int:
    return date.fromisoformat(d[:10]).toordinal()


def _serie(L: list[bool]) -> int:
    n = 0
    for v in reversed(L):
        if not v:
            break
        n += 1
    return n


def _points(m: int, e: int) -> int:
    return 3 if m > e else 1 if m == e else 0


def equipe(matchs: list[dict[str, Any]], jour: str, domicile: bool, S: dict[str, Any]) -> dict[str, float] | None:
    """Mesures d'une équipe avant le match : au même lieu, sur toute la saison, et sur ses 5 derniers matchs."""
    H = sorted({(m["date"], bool(m.get("domicile")), int(m["buts_marques"]), int(m["buts_encaisses"])) for m in matchs
                if m.get("date") and m["date"] < jour and m.get("buts_marques") is not None and m.get("buts_encaisses") is not None})
    V = [x for x in H if x[1] == domicile]
    if len(V) < S["n_min_lieu"] or len(H) < S["n_min_equipe"]:
        return None
    moy = lambda L: sum(L) / len(L)
    return {"vM": moy([m for *_, m, e in V]), "vC": moy([e for *_, m, e in V]), "vP": moy([_points(m, e) for *_, m, e in V]),
            "v15": moy([m + e > 1 for *_, m, e in V]), "v25": moy([m + e > 2 for *_, m, e in V]), "v35": moy([m + e > 3 for *_, m, e in V]),
            "vmk": moy([m > 0 for *_, m, e in V]), "vcc": moy([e > 0 for *_, m, e in V]),
            "vnl": moy([m >= e for *_, m, e in V]), "vnw": moy([m <= e for *_, m, e in V]),
            "P": moy([_points(m, e) for *_, m, e in H]), "P5": moy([_points(m, e) for *_, m, e in H[-5:]]),
            "sInv": _serie([m >= e for *_, m, e in H]), "sSsV": _serie([m <= e for *_, m, e in H]), "n_lieu": len(V), "n": len(H)}


def championnats(archive: dict[str, dict[str, Any]]) -> dict[str, dict[str, list]]:
    """Par championnat : matchs joués connus (une fois chacun, par adresse), triés par date, avec les cumuls de buts et de nuls."""
    L: dict[str, dict[str, tuple]] = {}
    for x in archive.values():
        for eq in ("equipe_dom", "equipe_ext"):
            for m in ((x.get("assemblage") or {}).get(eq) or {}).get("matchs") or []:
                if m.get("domicile") and m.get("buts_marques") is not None and m.get("buts_encaisses") is not None and m.get("date"):
                    cle = m.get("url_match") or f"{m['date']}|{m.get('adversaire')}"
                    L.setdefault(x["competition"], {})[cle] = (m["date"], int(m["buts_marques"]), int(m["buts_encaisses"]))
    out = {}
    for c, d in L.items():
        q = sorted(d.values()); buts, nuls = [0], [0]
        for _, h, a in q:
            buts.append(buts[-1] + h + a); nuls.append(nuls[-1] + (h == a))
        out[c] = {"dates": [v[0] for v in q], "buts": buts, "nuls": nuls}
    return out


def chances_cotes(x: dict[str, Any]) -> dict[str, float] | None:
    """Chances des trois issues et du plus de 2,5 buts, d'après les cotes BetPawa sans leur marge."""
    c = [cote(x, k) for k in ("1", "N", "2")]; t = [cote(x, "total_plus_2.5"), cote(x, "total_moins_2.5")]
    if any(not v or v <= 1 for v in c + t):
        return None
    s, u = sum(1 / v for v in c), sum(1 / v for v in t)
    return {"p1": 1 / c[0] / s, "pN": 1 / c[1] / s, "p2": 1 / c[2] / s, "po": 1 / t[0] / u}


def mesures(x: dict[str, Any], C: dict[str, Any], S: dict[str, Any]) -> tuple[dict[str, float] | None, str | None]:
    """Toutes les variables des scénarios pour ce match, ou (None, raison)."""
    p = chances_cotes(x)
    if p is None:
        return None, PAS_DE_COTE
    A = x.get("assemblage") or {}
    h, a = (equipe((A.get(eq) or {}).get("matchs") or [], x["date"], dom, S) for eq, dom in (("equipe_dom", True), ("equipe_ext", False)))
    L = C.get(x["competition"]); n = bisect_left(L["dates"], x["date"]) if L else 0
    if h is None or a is None or n < S["n_min_championnat"]:
        return None, TROP_PEU
    f = {**p, "lT": L["buts"][n] / n, "lX": L["nuls"][n] / n, **{f"h_{k}": v for k, v in h.items()}, **{f"a_{k}": v for k, v in a.items()}}
    f.update(SM=h["vM"] + a["vM"], SC=h["vC"] + a["vC"], dP=h["P"] - a["P"], dVP=h["vP"] - a["vP"], F15=(h["v15"] + a["v15"]) / 2,
             F25=(h["v25"] + a["v25"]) / 2, F35=(h["v35"] + a["v35"]) / 2, FX1=(h["vnl"] + a["vnw"]) / 2, FX2=(h["vnw"] + a["vnl"]) / 2,
             FH=(h["vmk"] + a["vcc"]) / 2, FA=(a["vmk"] + h["vcc"]) / 2)
    return f, None


def chance(S: dict[str, Any], marche: str, f: dict[str, float]) -> float:
    """Chance du pari d'après les cotes du match : logistique sur les produits (degré 3) des quatre chances sans marge."""
    lg = lambda p: math.log(p / (1 - p))
    v = [lg(f["p1"]), lg(f["p2"]), lg(min(max(f["pN"], 0.02), 0.6)), lg(f["po"])]
    M = S["chances"]["marches"][marche]; z = M["constante"]
    for e, c, s, w in zip(S["chances"]["puissances"], M["centre"], M["echelle"], M["poids"]):
        z += w * ((v[0] ** e[0] * v[1] ** e[1] * v[2] ** e[2] * v[3] ** e[3] - c) / s)
    return 1 / (1 + math.exp(-max(-30.0, min(30.0, z))))


# ---------- phrases ----------
def _fr(v: float, d: int = 1) -> str:
    return f"{v:.{d}f}".replace(".", ",")


POURCENT = {"F15": "matchs à 2 buts ou plus", "F25": "matchs à 3 buts ou plus", "F35": "matchs à 4 buts ou plus", "FX1": "matchs où « domicile ou nul » passe",
            "FX2": "matchs où « extérieur ou nul » passe", "FH": "matchs où l'équipe qui reçoit marquerait", "FA": "matchs où l'équipe qui se déplace marquerait"}
NOMBRES = {"SM": "buts marqués par les deux équipes, chacune à son lieu", "SC": "buts encaissés par les deux équipes, chacune à son lieu",
           "h_vM": "buts marqués par {dom} chez elle", "h_vC": "buts encaissés par {dom} chez elle", "a_vM": "buts marqués par {ext} dehors",
           "a_vC": "buts encaissés par {ext} dehors", "h_vP": "points par match de {dom} chez elle", "a_vP": "points par match de {ext} dehors",
           "h_P": "points par match de {dom} sur la saison", "a_P": "points par match de {ext} sur la saison",
           "h_P5": "points par match de {dom} sur ses 5 derniers matchs", "a_P5": "points par match de {ext} sur ses 5 derniers matchs",
           "dP": "avance de {dom} en points par match, sur la saison", "dVP": "avance de {dom} en points par match, chacune à son lieu",
           "h_sInv": "matchs de suite sans défaite pour {dom}", "a_sSsV": "matchs de suite sans victoire pour {ext}",
           "lT": "buts par match dans le championnat"}
COTES = {"p1": "victoire de {dom}", "p2": "victoire de {ext}", "po": "plus de 2,5 buts"}


def phrase(cond: list, dom: str = "l'équipe qui reçoit", ext: str = "l'équipe qui se déplace", f: dict[str, float] | None = None) -> str:
    """Une condition en mots simples, avec la valeur du match si elle est connue."""
    v, sens, seuil = cond; ici = None if f is None else f[v]
    nom = (COTES.get(v) or NOMBRES.get(v) or POURCENT.get(v) or "matchs nuls du championnat").format(dom=dom, ext=ext)
    nom = nom.replace("chez elle", "à domicile").replace("dehors", "à l'extérieur")
    if v in COTES:                                            # une chance se dit en chance, sans jargon de marge
        borne, val = f"{round(seuil * 100)} % de chances", None if ici is None else f"{round(ici * 100)} %"
        nom = f"{nom}, d'après les cotes"
    elif v in POURCENT or v == "lX":
        borne, val = f"{round(seuil * 100)} %", None if ici is None else f"{round(ici * 100)} %"
    elif v in ("h_sInv", "a_sSsV"):
        borne, val = str(int(seuil) + (sens == ">")), None if ici is None else str(int(ici))
    else:
        borne, val = _fr(seuil, 2), None if ici is None else _fr(ici, 2)
    regle = f"{borne} au plus" if sens == "<=" else f"{borne} ou plus" if v in ("h_sInv", "a_sSsV") else f"plus de {borne}"
    return f"{nom[0].upper()}{nom[1:]} : {regle}" + (f" (ici {val})" if val else "")


def rempli(s: dict[str, Any], f: dict[str, float]) -> bool:
    return all(f[v] <= k if sens == "<=" else f[v] > k for v, sens, k in s["conditions"])


def explication(s: dict[str, Any], q: float, c: float, x: dict[str, Any], f: dict[str, float], lieu: dict[str, Any], attendus: list | None) -> list[str]:
    dom, ext = x["domicile"], x["exterieur"]; d, e = lieu["dom"], lieu["ext"]
    L = [f"Scénario {s['id']} : " + " ; ".join(phrase(k, dom, ext, f) for k in s["conditions"]) + ".",
         f"Au même lieu cette saison, ce pari est passé {d['passe']} fois sur {d['joues']} pour {dom} à domicile et {e['passe']} fois sur {e['joues']} pour {ext} à l'extérieur.",
         f"Chance estimée : {round(q * 100)} sur 100, cote {_fr(c, 2)}.",
         f"Matchs passés qui remplissent ce scénario : gagné {s['recent'][0]} fois sur {s['recent'][1]} de 2019 à 2026, {s['avant'][0]} sur {s['avant'][1]} avant."]
    if attendus and attendus[1]:
        L.append(f"Depuis le lancement du moteur : gagné {attendus[0]} fois sur {attendus[1]}.")
    return L


def evaluer(x: dict[str, Any], C: dict[str, Any], S: dict[str, Any], statuts: dict[str, dict] | None = None,
            categories: dict[str, dict] | None = None) -> dict[str, Any]:
    """-> pari retenu (un par match), autres paris possibles, et TOUS les scénarios remplis (suivis au journal, même ceux qui sont écartés)."""
    statuts = statuts or {}
    f, raison = mesures(x, C, S)
    R, T = [], []
    if f is not None:
        lieu = {}
        for s in S["scenarios"]:
            c = cote(x, s["marche"])
            if c is None or not s["cote_de"] - 1e-9 <= c < s["cote_a"] - 1e-9 or not rempli(s, f):
                continue
            m = s["marche"]; q = chance(S, m, f); st = statuts.get(str(s["id"])) or {}
            T.append({"id": s["id"], "marche": m, "cote": c, "chance": round(q, 4)})
            if st.get("statut") == "ecarte":
                continue
            if m not in lieu:
                G = lambda eq, dom: [z for z in x["assemblage"][eq]["matchs"] if z["date"] < x["date"] and bool(z.get("domicile")) == dom and z.get("buts_marques") is not None]
                lieu[m] = MK.au_meme_lieu(m, G("equipe_dom", True), G("equipe_ext", False))
            R.append({"marche": m, "libelle": MK.libelle(m, x["domicile"], x["exterieur"]), "famille": MK.famille(m), "cote": c, "source": SOURCE,
                      "scenario_id": s["id"], "chance": round(q, 4), "plancher": s["plancher"],
                      "explication": explication(s, q, c, x, f, lieu[m], [st.get("gagnes"), st.get("paris")])})
    R.sort(key=lambda p: (-p["chance"], -p["plancher"], p["scenario_id"]))
    cat = (categories or {}).get(str(x.get("match_id")))
    if cat:                                                   # pris tel quel ; sa chance vient de ses cotes, comme les autres (jamais d'un bilan court)
        m = [cote(x, "total_plus_1.5"), cote(x, "total_moins_1.5")]
        q = chance(S, "total_plus_1.5", f) if f is not None else (1 / m[0]) / (1 / m[0] + 1 / m[1]) if all(m) else 1 / cat["cote"]
        E = cat["explication"]
        cat = {**cat, "chance": round(q, 4), "explication": [*E[:2], f"Chance estimée : {round(q * 100)} sur 100, cote {_fr(cat['cote'], 2)}.", *E[2:]]}
        R = [cat] + [p for p in R if p["marche"] != cat["marche"]]
    vus, U = set(), []
    for p in R:                                               # le même marché n'est montré qu'une fois
        if p["marche"] not in vus:
            vus.add(p["marche"]); U.append(p)
    return {"pari": U[0] if U else None, "autres": U[1:4], "scenarios": T, "raison": None if U else (raison or AUCUN)}


# ---------- le juge des scénarios ----------
def juger(paris: list[dict[str, Any]], S: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Statut de chaque scénario sur ses VRAIS résultats, face à ce que la cote promettait (somme des chances) :
    « confirme » s'il gagne nettement plus que prévu, « ecarte » s'il gagne nettement moins, « test » sinon.
    Nettement = écart de plus de 1,645 écart-type (95 %), lu seulement quand le calcul est valable (5 pertes et 5 gains attendus au moins).
    Refait à chaque passage : un scénario écarté reste suivi et peut revenir."""
    out = {}
    for s in S["scenarios"]:
        L = [p for p in paris if p["id"] == s["id"] and p.get("gagne") is not None]
        n, k, att = len(L), sum(bool(p["gagne"]) for p in L), sum(p["chance"] for p in L)
        var = sum(p["chance"] * (1 - p["chance"]) for p in L); st = "test"
        if min(att, n - att) >= 5:
            z = (k - att) / math.sqrt(var); st = "confirme" if z > 1.645 else "ecarte" if z < -1.645 else "test"
        out[str(s["id"])] = {"paris": n, "gagnes": k, "attendus": round(att, 1), "statut": st}
    return out


def tickets(fiches: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    """Tickets d'un jour : les 3 et les 5 paris aux plus fortes chances, 2 du même championnat au plus, le plus de 1,5 de Catégories d'abord."""
    F = sorted((f for f in fiches if f["paris"]), key=lambda f: (-bool(f["paris"][0].get("tel_quel")), -f["paris"][0]["chance"], f["match_id"]))
    L, vus = [], {}
    for f in F:
        if vus.get(f["competition"], 0) < 2:
            vus[f["competition"]] = vus.get(f["competition"], 0) + 1; L.append(f)
    return {nom: L[:n] for nom, n in (("trois", 3), ("cinq", 5)) if len(L) >= n}
