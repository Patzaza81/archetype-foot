"""Avance minimum au classement par marché, pour l'onglet « Classement » de Pat sélection (Patrick, 15/12/2026).

Rejeu de la matrice « Buts » de Pat sélection sur Football-Data (table de construire.py), match par match, avec les seuls matchs joués
avant lui : profil de la carte (4 moyennes de buts, une décimale, 5 matchs minimum au même lieu), matchs passés au profil au moins aussi
marqué (sens donné par les médianes de data/pat_selection/parametres.json), marché retenu si sa réussite DÉPASSE 70 %.
Pour chaque pronostic retenu : écart au classement (points par match de l'équipe qui reçoit − de celle qui se déplace, une décimale ;
chaque équipe a joué au moins 6 matchs), gagné ou non, cote moyenne Football-Data (évaluation seulement, décision du 19/10/2026).

Paris joués = cote d'au moins 1,26 (victoire domicile : cote 1 ; X1 / X2 : cote estimée 0,95 / (probabilité sans marge)) ; les combinés
n'ont pas de cote dans Football-Data : tous leurs pronostics comptent.
Pourcentage de Patrick (15/12/2026) : 70 % pour chaque marché. Avance minimum = la plus petite (pas de 0,1) telle que les paris joués
d'apprentissage (01/07/2008 → 30/06/2016, au moins 30 paris) avec au moins cette avance atteignent le pourcentage ; vérification sur
01/07/2016 → fin (jamais vue). X2 : avance en faveur de l'équipe qui se déplace.
Usage : python etudes/ecart_classement_2026_12/seuils.py <table.csv.gz> <sortie.json> [<paris.csv.gz>]
"""
import json
import os
import sys

import numpy as np
import pandas as pd

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
POURCENTAGE = {"victoire_dom": 0.70, "dc_x1": 0.70, "dc_x2": 0.70, "x1_plus15": 0.70, "x1_moins45": 0.70}
SEUIL_MATRICE = 0.70
COTE_MIN = 1.26
DEBUT, COUPURE = "2008-07-01", "2016-07-01"
J_MIN, N_MIN, PARIS_MIN = 6, 5, 30


def r1(x):
    return np.floor(np.asarray(x, dtype=float) * 10 + 0.5 + 1e-9) / 10


def rejeu(t, med):
    t = t[(t.n_d >= N_MIN) & (t.n_e >= N_MIN)].sort_values("date").reset_index(drop=True)
    V = {c: r1(t[c]) for c in ("dm", "de", "em", "ee")}
    j_ok = (t.j_d.values >= J_MIN) & (t.j_e.values >= J_MIN)
    g = r1(np.where(j_ok, t.pts_d / t.j_d.clip(lower=1) - t.pts_e / t.j_e.clip(lower=1), 0))
    h, a = t.bd.values, t.be.values
    OK = {"victoire_dom": h > a, "dc_x1": h >= a, "dc_x2": h <= a, "x1_plus15": (h >= a) & (h + a >= 2), "x1_moins45": (h >= a) & (h + a <= 4)}
    inv = 1 / t[["oH", "oD", "oA"]]
    s = inv.sum(axis=1, min_count=3)
    cote = {"victoire_dom": t.oH.values, "dc_x1": (0.95 / ((inv.oH + inv.oD) / s)).values, "dc_x2": (0.95 / ((inv.oA + inv.oD) / s)).values}
    dates = t.date.values.astype(str)
    cle = {"dm": "dom_marque", "de": "dom_encaisse", "em": "ext_marque", "ee": "ext_encaisse"}
    paris = []
    for i in np.flatnonzero((dates >= DEBUT) & j_ok):
        mk = dates < dates[i]
        for c in V:
            mk &= (V[c] >= V[c][i] - 1e-9) if V[c][i] >= med[cle[c]] else (V[c] <= V[c][i] + 1e-9)
        if not mk.any():
            continue
        for m, okv in OK.items():
            if okv[mk].mean() > SEUIL_MATRICE:
                c = cote.get(m)
                joue = True if c is None else bool(c[i] == c[i] and c[i] >= COTE_MIN)
                paris.append((dates[i], m, float(-g[i] if m == "dc_x2" else g[i]), int(okv[i]), joue))
    return pd.DataFrame(paris, columns=["date", "marche", "avance", "gagne", "joue"])


def seuils(p):
    out = {}
    for m, cible in POURCENTAGE.items():
        q = p[(p.marche == m) & p.joue]
        A, V = q[q.date < COUPURE], q[q.date >= COUPURE]
        E = next((e for e in np.round(np.arange(-1.5, 2.51, 0.1), 1)
                  if (A.avance >= e - 1e-9).sum() >= PARIS_MIN and A[A.avance >= e - 1e-9].gagne.mean() >= cible), None)
        f = lambda D, e: D if e is None else D[D.avance >= e - 1e-9]
        st = lambda D: {"paris": int(len(D)), "reussite": round(float(D.gagne.mean()), 4) if len(D) else None}
        out[m] = {"pourcentage": cible, "avance_min": None if E is None else float(E),
                  "apprentissage": {"sans_classement": st(A), "avec": st(f(A, E))},
                  "verification": {"sans_classement": st(V), "avec": st(f(V, E))}}
    return out


def main():
    med = json.load(open(os.path.join(RACINE, "data", "pat_selection", "parametres.json"), encoding="utf-8"))["medianes"]
    p = rejeu(pd.read_csv(sys.argv[1]), med)
    if len(sys.argv) > 3:                                   # paris du rejeu, pour relire les courbes sans tout refaire
        p.to_csv(sys.argv[3], index=False)
    R = {"regle": __doc__.split("\n\n")[0], "periodes": {"apprentissage": [DEBUT, COUPURE], "verification": [COUPURE, str(p.date.max())]},
         "marches": seuils(p)}
    json.dump(R, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    for m, v in R["marches"].items():
        print(m, v["avance_min"], v["apprentissage"], v["verification"])


if __name__ == "__main__":
    main()
