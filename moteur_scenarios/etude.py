"""Étude qui fixe les scénarios du moteur Scénarios (Patrick, 21/12/2026). Usage : python -m moteur_scenarios.etude

1. Base Football-Data figée de Pat sélection (`data/pat_selection/base_historique.csv.gz`, 2005-2026) : pour chaque match, les six mesures
   au même lieu (10 derniers matchs de la saison à ce lieu, 5 minimum) et le score.
2. Scénarios essayés : chaque mesure seule ou deux mesures ensemble, seuils de buts 0,6 à 2,4 et de points 0,8 à 2,4, « ou moins » et
   « ou plus » (4 608 profils) × les marchés BetPawa (hors marchés écartés par Patrick : plus de 2,5, les deux équipes marquent, pas de nul,
   handicaps).
3. Gardés si : découverte 2005-2017 ET contrôle 2018-2026 à 80 % ou plus, au moins 300 matchs chacun, et 8 points ou plus au-dessus de la
   fréquence normale du marché sur le contrôle ; puis saison en cours (archive ARCHETYPE, vraies cotes BetPawa 1,26 ou plus) : 20 matchs
   au moins et 80 % ou plus.
Résultat : `moteur_scenarios/scenarios.json` (FIGÉ ensuite)."""
from __future__ import annotations

import itertools
import json
from datetime import date

import numpy as np
import pandas as pd

from moteur_moteurs import marches as MK
from moteur_moteurs import regle as RM
from . import regle as R

BASE = f"{RM.RACINE}/data/pat_selection/base_historique.csv.gz"
SEUILS_BUTS = [0.6, 0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.4]
SEUILS_PTS = [0.8, 1.0, 1.2, 1.5, 1.8, 2.0, 2.2, 2.4]
# Cote minimum du pari d'un match à venir, par marché (Patrick, 21/12/2026) ; la vérification sur la saison reste à 1,26.
COTE_MIN_MARCHE = {"total_plus_1.5": 1.23, "dom_plus_0.5": 1.23, "ext_plus_0.5": 1.23}
PARAMS = {"cote_min": 1.26, "reussite_min": 0.80, "ecart_min": 0.08, "n_min_hist": 300, "n_min_saison": 20, "derniere_saison_decouverte": 2017}


def marches() -> list[str]:
    B = ["1", "N", "2", "1N", "N2", "btts_non"]
    for l in (1.5, 3.5, 4.5):
        B += [f"total_plus_{l}", f"total_moins_{l}"]
    B += ["total_moins_2.5"]
    for l in (0.5, 1.5, 2.5):
        B += [f"dom_plus_{l}", f"dom_moins_{l}", f"ext_plus_{l}", f"ext_moins_{l}"]
    for dc in ("1N", "N2"):
        for l in (1.5, 2.5, 3.5, 4.5):
            B += [f"{dc}&total_plus_{l}", f"{dc}&total_moins_{l}"]
    P = RM.charger()
    return [b for b in B if not RM.exclu(b, P)]


def etude() -> dict:
    df = pd.read_csv(BASE)
    df = df[(df.nh >= R.N_MIN) & (df.na >= R.N_MIN)].copy()
    df["hM"], df["hE"] = df.hbm / df.nh, df.hbe / df.nh
    df["aM"], df["aE"] = df.abm / df.na, df.abe / df.na
    df["hP"], df["aP"] = df.hpts / df.nh, df.apts / df.na
    df["saison"] = df.date.str[:4].astype(int) + (df.date.str[5:7].astype(int) >= 7)
    B = marches()
    G = {b: np.array([bool(MK.gagne(b, int(h), int(a))) for h, a in zip(df.bd, df.be)]) for b in B}
    conds = [(f, op, s) for f in ("hM", "hE", "aM", "aE") for s in SEUILS_BUTS for op in ("<=", ">=")]
    conds += [(f, op, s) for f in ("hP", "aP") for s in SEUILS_PTS for op in ("<=", ">=")]
    M = {c: (df[c[0]].values <= c[2] + 1e-9) if c[1] == "<=" else (df[c[0]].values >= c[2] - 1e-9) for c in conds}
    dec = df.saison.values <= PARAMS["derniere_saison_decouverte"]
    ctl = ~dec
    base = {b: float(G[b][ctl].mean()) for b in B}
    profils = [(c,) for c in conds] + [p for p in itertools.combinations(conds, 2) if p[0][0] != p[1][0]]
    hist = []
    for p in profils:
        m = M[p[0]] if len(p) == 1 else M[p[0]] & M[p[1]]
        md, mc = m & dec, m & ctl
        nd, nc = int(md.sum()), int(mc.sum())
        if nd < PARAMS["n_min_hist"] or nc < PARAMS["n_min_hist"]:
            continue
        for b in B:
            gd, gc = int(G[b][md].sum()), int(G[b][mc].sum())
            if gd / nd >= PARAMS["reussite_min"] and gc / nc >= PARAMS["reussite_min"] and gc / nc - base[b] >= PARAMS["ecart_min"]:
                hist.append({"conditions": [list(c) for c in p], "marche": b, "decouverte": [gd, nd], "controle": [gc, nc],
                             "frequence_normale": round(base[b], 4)})
    # saison en cours : archive ARCHETYPE, vraies cotes BetPawa
    from pat_selection.suivi import charger_archive
    A = charger_archive(); sc = RM.scores()
    lignes = []
    for mid, x in A.items():
        if mid not in sc or str(x.get("date", "")) < "2026-07-01":
            continue
        f = R.profil(x)
        if f:
            lignes.append((x, f, sc[mid]))
    gardes = []
    for s in hist:
        L = [(MK.gagne(s["marche"], *score), R.cote(x, s["marche"]), x["date"]) for x, f, score in lignes if R.remplit(f, s["conditions"])]
        L = [t for t in L if t[0] is not None and t[1] is not None and t[1] >= PARAMS["cote_min"]]
        if len(L) < PARAMS["n_min_saison"]:
            continue
        g = sum(t[0] for t in L)
        if g / len(L) < PARAMS["reussite_min"]:
            continue
        s.update(saison=[g, len(L)], saison_du=min(t[2] for t in L), saison_au=max(t[2] for t in L),
                 cote_moyenne_saison=round(sum(t[1] for t in L) / len(L), 3), borne_controle=round(R.wilson(*s["controle"]), 4))
        gardes.append(s)
    gardes.sort(key=lambda s: -s["borne_controle"])
    for i, s in enumerate(gardes, 1):
        s["id"] = f"S{i:02d}"
    out = {"version": "2026-12-21", "fait_le": date.today().isoformat(), "parametres": PARAMS, "cote_min": PARAMS["cote_min"], "cote_min_marche": COTE_MIN_MARCHE,
           "matchs_historiques": int(len(df)), "profils_essayes": len(profils), "marches_essayes": B,
           "scenarios_historiques": len(hist), "scenarios": gardes}
    with open(R.FICHIER, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    return out


if __name__ == "__main__":
    o = etude()
    print(o["matchs_historiques"], o["profils_essayes"], len(o["marches_essayes"]), o["scenarios_historiques"], len(o["scenarios"]))
