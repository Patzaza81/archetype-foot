"""Moteur Opportunités (Patrick, 01/01/2027) : moteur AUTONOME, les scénarios de l'étude du 01/01/2027 et rien d'autre.

Sept scénarios FIGÉS (`scenarios.json`) : des conditions sur les cotes et les deux équipes, un marché, une bande de cote. Aucun pari, aucune sélection
ni aucune donnée d'un autre moteur n'est lu. Un pari par match : la plus forte chance, calculée sur les cotes BetPawa du match sans leur marge
(`chances.json`). Hors tickets. Voir docs/MOTEUR_OPPORTUNITES.md."""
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
SOURCE = "Opportunités"
TROP_PEU = "Trop peu de matchs joués par les deux équipes ou dans le championnat"
PAS_DE_COTE = "Cotes BetPawa manquantes"
AUCUN = "Aucun des sept scénarios n'est rempli"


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
def note(q: float) -> int:
    """La note affichée sur la carte : la chance sur 100, arrondie."""
    return math.floor(100 * round(q, 4) + 0.5)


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


def cote_sure(x: dict[str, Any], s: dict[str, Any], q: float) -> float | None:
    """Cote BetPawa du pari. Pour un combiné, le relevé est parfois celui d'une autre ligne : il doit être cohérent avec les cotes « 1 et total » et
    « nul et total » du match (à 10 % près) ; si elles manquent, cote x chance doit rester dans la plage vue sur les relevés vérifiés (`plage_cote`)."""
    c = cote(x, s["marche"])
    if c is None or "&" not in s["marche"]:
        return c
    dc, t = s["marche"].split("&"); _, sens, ligne = t.split("_")
    k = (x["cotes_betpawa"].get(f"1x2_total_{ligne}") or {}); P = [k.get(f"{i}|{sens}") for i in dc]
    ok = 0.9 <= c * sum(1 / v for v in P) <= 1.1 if all(P) else s["plage_cote"][0] <= c * q <= s["plage_cote"][1]
    return c if ok else None


def explication(s: dict[str, Any], q: float, c: float, x: dict[str, Any], f: dict[str, float], lieu: dict[str, Any], leger: dict[str, Any] | None = None) -> list[str]:
    """`leger` : étude du marché à deux conditions sur trois (filtre léger)."""
    dom, ext = x["domicile"], x["exterieur"]; d, e = lieu["dom"], lieu["ext"]; pc = lambda g: f"{g[0]} fois sur {g[1]}"
    dit = lambda K: " ; ".join(phrase(k, dom, ext, f) for k in K)
    oui = [k for k in s["conditions"] if rempli({"conditions": [k]}, f)]; non = [k for k in s["conditions"] if k not in oui]
    return [f"Scénario {s['id']}" + (f", {len(oui)} conditions sur {len(s['conditions'])} : {dit(oui)}. Il manque : {dit(non)}." if leger else f" : {dit(oui)}."),
            f"Au même lieu cette saison, ce pari est passé {d['passe']} fois sur {d['joues']} pour {dom} à domicile et {e['passe']} fois sur {e['joues']} pour {ext} à l'extérieur.",
            f"Chance estimée : {round(q * 100)} sur 100, cote {_fr(c, 2)}.",
            f"Dans l'étude, {'ce pari avec deux conditions' if leger else 'ce scénario'} a gagné {pc((leger or s)['recent'])} de 2019 à 2026, et {pc((leger or s)['betpawa'])} sur BetPawa fin 2026."]


def evaluer(x: dict[str, Any], C: dict[str, Any], S: dict[str, Any]) -> dict[str, Any]:
    """-> pari retenu (un par match), autres paris possibles, et tous les scénarios remplis (suivis au journal) ; `leger` : sans pari retenu, le
    pari du filtre léger (deux conditions sur trois, quatre marchés, note de 72 ou plus ; Patrick, 01/01/2027), jamais mélangé aux sept scénarios."""
    f, raison = mesures(x, C, S)
    if f is None:
        return {"pari": None, "autres": [], "scenarios": [], "leger": None, "raison": raison}
    R, L, leger = [], [], S.get("leger") or {"conditions": 0, "marches": {}}
    for s in S["scenarios"]:
        m = s["marche"]; q = chance(S, m, f); c = cote_sure(x, s, q)
        if c is None or not s["cote_de"] - 1e-9 <= c < s["cote_a"] - 1e-9:
            continue
        plein = rempli(s, f); etude = None if plein else leger["marches"].get(m)
        if not plein and (etude is None or sum(rempli({"conditions": [k]}, f) for k in s["conditions"]) != leger["conditions"] or note(q) < leger.get("note_min", 0)):
            continue
        G = lambda eq, dom: [z for z in x["assemblage"][eq]["matchs"] if z["date"] < x["date"] and bool(z.get("domicile")) == dom and z.get("buts_marques") is not None]
        lieu = MK.au_meme_lieu(m, G("equipe_dom", True), G("equipe_ext", False))
        (R if plein else L).append({"marche": m, "libelle": MK.libelle(m, x["domicile"], x["exterieur"]), "famille": MK.famille(m), "cote": c, "source": SOURCE,
                  "scenario_id": s["id"], "chance": round(q, 4), "explication": explication(s, q, c, x, f, lieu, etude)})
    for P in (R, L):
        P.sort(key=lambda p: (-p["chance"], p["scenario_id"]))
    return {"pari": R[0] if R else None, "autres": R[1:], "scenarios": [{"id": p["scenario_id"], "marche": p["marche"], "cote": p["cote"], "chance": p["chance"]} for p in R],
            "leger": L[0] if L and not R else None, "raison": None if R else AUCUN}


def bilan_scenarios(paris: list[dict[str, Any]], S: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Vrais résultats de chaque scénario, et ce que les cotes promettaient (somme des chances)."""
    out = {}
    for s in S["scenarios"]:
        L = [p for p in paris if p["id"] == s["id"] and p.get("gagne") is not None]
        out[str(s["id"])] = {"paris": len(L), "gagnes": sum(bool(p["gagne"]) for p in L), "attendus": round(sum(p["chance"] for p in L), 1)}
    return out
