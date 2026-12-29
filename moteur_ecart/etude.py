"""Étude du moteur Écart de force. Usage : python -m moteur_ecart.etude [ecrire]
Apprend une courbe par marché (écart et moyenne du championnat) sur la saison 2025-26 de `data/bloc_saisons`, puis rejoue le moteur complet
(un pari par match) sur l'archive BetPawa, matchs jamais vus. RECONSTITUTION, jamais comptée comme bilan réel."""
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
BASE = {"version": "2026-12-29e", "cote_min": 1.26, "chance_min": 0.70, "n_min_lieu": 4}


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


def lignes_reglage(P: dict, C: dict, F: dict) -> list[tuple]:
    """(date, match, marché, chance annoncée, gagné) de tous les marchés cotés 1,26 ou plus, matchs terminés, 50 % annoncés ou plus."""
    out = []
    for i, x in C["archive"].items():
        if i not in C["scores"] or not F[i] or min(len(RM.matchs_au_lieu(x, "equipe_dom", True)), len(RM.matchs_au_lieu(x, "equipe_ext", False))) < P["n_min_lieu"]:
            continue
        for m in MARCHES:
            c = R.cote(x, m)
            if c and c >= P["cote_min"] - 1e-9 and not RM.exclu(m, C["P"]):
                q = R.chance(P, m, F[i]["ecart"], F[i]["championnat"])
                if q >= 0.5:
                    out.append((x["date"], i, m, q, bool(MK.gagne(m, *C["scores"][i]))))
    return out


def regler(L: list[tuple], freins: tuple[float, float] = (30.0, 100.0)) -> dict[str, list[float]]:
    """Réglage de chaque marché : une correction commune + une correction propre au marché, freinée quand il a peu de matchs."""
    M = sorted({r[2] for r in L}); ix = {m: i for i, m in enumerate(M)}; n = len(M)
    z = np.array([np.log(r[3] / (1 - r[3])) for r in L]) - 0.8                # 0,8 = simple recentrage du calcul
    k = np.arange(len(L)); mi = np.array([ix[r[2]] for r in L]); y = np.array([float(r[4]) for r in L])
    X = np.zeros((len(L), 2 + 2 * n)); X[:, 0] = 1; X[:, 1] = z; X[k, 2 + mi] = 1; X[k, 2 + n + mi] = z
    pen = np.r_[1e-6, 1e-6, np.full(n, freins[0]), np.full(n, freins[1])]; w = np.zeros(X.shape[1])
    for _ in range(40):
        p = 1 / (1 + np.exp(-X @ w)); w += np.linalg.solve((X * (p * (1 - p))[:, None]).T @ X + np.diag(pen), X.T @ (y - p) - pen * w)
    return {m: [round(float(w[0] + w[2 + i] - 0.8 * (w[1] + w[2 + n + i])), 5), round(float(w[1] + w[2 + n + i]), 5)] for m, i in ix.items()}


def etude() -> tuple[dict, dict]:
    import verif_pronostic as VP
    A = [r for r in bloc() if r[4] == "2526"]
    X = np.array([R.variables(r[0], r[1]) for r in A])
    P = dict(BASE); P["courbes"] = {m: courbe(X, np.array([float(MK.gagne(m, r[2], r[3])) for r in A])) for m in MARCHES}
    C = RM.contexte(); sc, arch, PM = C["scores"], C["archive"], C["P"]
    tx = VP.totaux_championnats(VP.FLUX); F = {mid: R.mesures(x, tx) for mid, x in arch.items()}
    L = lignes_reglage(P, C, F)
    P["reglage"] = regler(L)
    P["etude"] = {"fait_le": "2026-12-29", "matchs_appris": len(A), "matchs_verifies": sum(1 for i in arch if i in sc and F[i])}
    return P, {"C": C, "F": F, "L": L}


def rejeu(P: dict, K: dict) -> list[tuple]:
    """Semaine par semaine : le réglage n'est appris que sur les matchs d'avant, puis joué sur la semaine suivante."""
    from datetime import date, timedelta
    C, F, L = K["C"], K["F"], K["L"]; sc = C["scores"]
    fin = max(r[0] for r in L); d = date.fromisoformat("2026-11-09"); out = []
    while d.isoformat() <= fin:
        a, b = d.isoformat(), (d + timedelta(days=7)).isoformat(); d += timedelta(days=7)
        Q = {**P, "reglage": regler([r for r in L if r[0] < a])}
        for i, x in C["archive"].items():
            if a <= x["date"] < b and i in sc and F[i]:
                p = R.evaluer(x, F[i], Q, C["P"])["pari"]
                if p:
                    out.append((x["date"], p["marche"], p["cote"], bool(MK.gagne(p["marche"], *sc[i])), p["chance"]))
    return sorted(out)


if __name__ == "__main__":
    P, K = etude()
    Z = rejeu(P, K)
    st = lambda L: [sum(t[3] for t in L), len(L)]
    P["etude"]["rejeu"] = {"du": Z[0][0], "au": Z[-1][0], "tout": st(Z), "decembre": st([t for t in Z if t[0] >= "2026-12-01"]),
                           "cote_moyenne": round(float(np.mean([t[2] for t in Z])), 2), "annonce_moyenne": round(float(np.mean([t[4] for t in Z])), 3)}
    print(P["etude"])
    for m in sorted(P["reglage"], key=lambda m: R.seuil(P, m)):
        z = [r for r in K["L"] if r[2] == m and r[3] >= R.seuil(P, m)]
        print(m.ljust(20), "seuil annoncé", round(100 * R.seuil(P, m), 1), "| gagnés", sum(r[4] for r in z), "sur", len(z))
    if "ecrire" in sys.argv:
        with open(R.FICHIER, "w", encoding="utf-8") as f:
            json.dump(P, f, ensure_ascii=False, indent=1)
