"""Courbes du moteur Écart de force. Usage : python -m moteur_ecart.etude [ecrire]
Apprend une courbe par marché (écart et moyenne du championnat) sur la saison 2025-26 de `data/bloc_saisons`, puis rejoue la règle sur l'archive
BetPawa (vraies cotes, matchs jamais vus). RECONSTITUTION, jamais comptée comme bilan réel. Choix des marchés : `etude_saisons.py`."""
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
BASE = {"version": "2026-12-29g", "cote_min": 1.26, "cote_max": 1.30, "chance_min": 0.70, "n_min_lieu": 4,
        "marches": {"N2": [298, 373], "1N": [1133, 1466], "1N&total_moins_4.5": [342, 444]},
        # étoile : les 10 % les plus hauts sur 4 saisons ; bilan = [gagnés, joués] de ces paris (l'étoile signale, elle ne rend pas le pari plus sûr)
        "etoiles": {"ecart": {"min": 1.6, "bilan": [144, 202]}, "chance": {"min": 0.80, "bilan": [184, 238]}}}      # [gagnés, joués] sur 4 saisons, etude_saisons.py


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
    P["etude"] = {"fait_le": "2026-12-29", "matchs_appris": len(A), "matchs_verifies": sum(1 for i in arch if i in sc and F[i])}
    return P, {"C": C, "F": F}


def rejeu(P: dict, K: dict) -> list[tuple]:
    C, F = K["C"], K["F"]; out = []
    for i, x in C["archive"].items():
        if i in C["scores"] and F[i]:
            p = R.evaluer(x, F[i], P, C["P"])["pari"]
            if p:
                out.append((x["date"], p["marche"], p["cote"], bool(MK.gagne(p["marche"], *C["scores"][i]))))
    return sorted(out)


if __name__ == "__main__":
    P, K = etude()
    Z = rejeu(P, K); st = lambda L: [sum(t[3] for t in L), len(L)]
    P["etude"]["rejeu"] = {"du": Z[0][0], "au": Z[-1][0], "tout": st(Z), "decembre": st([t for t in Z if t[0] >= "2026-12-01"]),
                           "cote_moyenne": round(float(np.mean([t[2] for t in Z])), 3), "par_marche": {m: st([t for t in Z if t[1] == m]) for m in P["marches"]}}
    P["etude"]["saisons"] = {"matchs": 24397, "du": "2021-22", "au": "2024-25", "tout": [1773, 2283]}
    print(P["etude"])
    if "ecrire" in sys.argv:
        with open(R.FICHIER, "w", encoding="utf-8") as f:
            json.dump(P, f, ensure_ascii=False, indent=1)
