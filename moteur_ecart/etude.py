"""Étude du moteur Écart de force. Usage : python -m moteur_ecart.etude [ecrire]
Apprend une courbe par marché (régression logistique, écart et moyenne du championnat) sur la saison 2025-26 de `data/bloc_saisons`, puis mesure sur
l'archive BetPawa (matchs jamais vus). « seuls » : marchés où la méthode sans aide gagne 75 % ou plus, cote 1,26 ou plus, AVANT le 01/12/2026 ET
depuis (10 paris au moins de chaque côté). Rejoue ensuite le moteur complet jour par jour (moteurs retenus sur les jours d'avant). RECONSTITUTION, jamais comptée comme bilan réel."""
from __future__ import annotations

import gzip
import json
import os
import sys
from collections import defaultdict

import numpy as np

from moteur_moteurs import marches as MK
from moteur_moteurs import regle as RM
from . import regle as R

MARCHES = ["1", "1N", "N2", "2", "total_plus_1.5", "total_moins_2.5", "total_moins_3.5", "total_moins_4.5", "dom_plus_0.5", "dom_plus_1.5", "ext_plus_0.5",
           "ext_plus_1.5", "dom_moins_1.5", "ext_moins_1.5", "dom_moins_2.5", "ext_moins_2.5", "1N&total_plus_1.5", "N2&total_plus_1.5",
           "1N&total_moins_3.5", "N2&total_moins_3.5", "1N&total_moins_4.5", "N2&total_moins_4.5"]
COUPURE = "2026-12-01"
BASE = {"version": "2026-12-29b", "cote_min": 1.26, "chance_min": 0.70, "reussite_min": 0.75, "paris_min": 30, "n_min_lieu": 4}


def bloc() -> list[tuple[float, float, int, int, str]]:
    with gzip.open(os.path.join(RM.RACINE, "data", "bloc_saisons", "bloc_2526_2627.json.gz"), "rt", encoding="utf-8") as f:
        L = json.load(f)["liste"]
    G = defaultdict(list)
    for m in L:
        G[(m["division"], m["saison"])].append(m)
    out = []
    for (_, s), ms in G.items():
        ms.sort(key=lambda m: m["date"]); T = defaultdict(list); tot = n = i = 0
        while i < len(ms):
            j = i
            while j < len(ms) and ms[j]["date"] == ms[i]["date"]:
                j += 1
            for m in ms[i:j]:                                    # lecture AVANT d'ajouter les matchs du jour
                h, e = T[m["domicile"]], T[m["exterieur"]]
                if len(h) >= R.N_MIN_EQUIPE and len(e) >= R.N_MIN_EQUIPE and n >= R.N_MIN_CHAMPIONNAT:
                    out.append((sum(h) / len(h) - sum(e) / len(e), tot / n, m["buts_dom"], m["buts_ext"], s))
            for m in ms[i:j]:
                d = m["buts_dom"] - m["buts_ext"]
                T[m["domicile"]].append(d); T[m["exterieur"]].append(-d); tot += m["buts_dom"] + m["buts_ext"]; n += 1
            i = j
    return out


def courbe(X: np.ndarray, y: np.ndarray) -> list[float]:
    w = np.zeros(X.shape[1])
    for _ in range(50):
        p = 1 / (1 + np.exp(-X @ w)); d = np.linalg.solve(X.T @ (X * (p * (1 - p))[:, None]) + 1e-6 * np.eye(len(w)), X.T @ (y - p)); w += d
        if np.abs(d).max() < 1e-10:
            break
    return [round(float(v), 6) for v in w]


def etude() -> tuple[dict, dict]:
    import verif_pronostic as VP
    A = [r for r in bloc() if r[4] == "2526"]
    X = np.array([R.variables(r[0], r[1]) for r in A])
    P = dict(BASE); P["courbes"] = {m: courbe(X, np.array([float(MK.gagne(m, r[2], r[3])) for r in A])) for m in MARCHES}
    C = RM.contexte(); sc, arch, PM = C["scores"], C["archive"], C["P"]
    tx = VP.totaux_championnats(VP.FLUX); F = {mid: R.mesures(x, tx) for mid, x in arch.items()}
    seuls = []
    for m in MARCHES:
        if RM.exclu(m, PM):
            continue
        L = [(R.chance(P, m, F[i]["ecart"], F[i]["championnat"]), bool(MK.gagne(m, *sc[i])), x["date"] < COUPURE)
             for i, x in arch.items() if i in sc and F[i] and (R.cote(x, m) or 0) >= P["cote_min"]]
        z = [t for t in L if t[0] >= P["chance_min"]]
        ok = [[g for _, g, av in z if av is c] for c in (True, False)]
        if all(len(o) >= 10 and sum(o) / len(o) >= P["reussite_min"] for o in ok):
            seuls.append({"marche": m, "chance_min": P["chance_min"], "etude": [sum(g for _, g, _ in z), len(z)]})
    P["seuls"] = seuls
    P["etude"] = {"fait_le": "2026-12-29", "matchs_appris": len(A), "matchs_verifies": sum(1 for i in arch if i in sc and F[i])}
    return P, {"C": C, "F": F}


def rejeu(P: dict, K: dict, depuis: str = "2026-12-05") -> dict:
    C, F = K["C"], K["F"]; sc, arch, PM = C["scores"], C["archive"], C["P"]
    par = defaultdict(list)
    for p in C["paris"]:
        par[p["match_id"]].append(p)
    jours = defaultdict(list)
    for i, x in arch.items():
        if i in sc and F[i] and x["date"] >= depuis:
            jours[x["date"]].append(i)
    out = []
    for j in sorted(jours):
        B = R.retenues(R.sources(C["paris"], sc, F, P, PM, j), P)
        for i in jours[j]:
            p = R.evaluer(arch[i], F[i], par[i], B, P, PM)["pari"]
            if p:
                out.append((j, p["mode"], p["source"], p["marche"], p["cote"], bool(MK.gagne(p["marche"], *sc[i]))))
    return out


if __name__ == "__main__":
    P, K = etude()
    print("seuls :", P["seuls"], P["etude"])
    B = R.retenues(R.sources(K["C"]["paris"], K["C"]["scores"], K["F"], P, K["C"]["P"]), P)
    for k, b in sorted(B.items(), key=lambda t: -t[1]["borne"]):
        print("moteur retenu :", k, b["gagnes"], b["paris"], round(b["reussite"], 3))
    Z = rejeu(P, K)
    st = lambda L: [sum(t[5] for t in L), len(L)]
    P["etude"]["rejeu"] = {"du": Z[0][0], "au": Z[-1][0], "tout": st(Z), "moitie_1": st([t for t in Z if t[0] < "2026-12-17"]),
                           "moitie_2": st([t for t in Z if t[0] >= "2026-12-17"]), "cote_moyenne": round(float(np.mean([t[4] for t in Z])), 2),
                           "par_mode": {m: st([t for t in Z if t[1] == m]) for m in ("confirme", "seul")}}
    print("rejeu jour par jour :", P["etude"]["rejeu"])
    if "ecrire" in sys.argv:
        with open(R.FICHIER, "w", encoding="utf-8") as f:
            json.dump(P, f, ensure_ascii=False, indent=1)
