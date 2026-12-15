"""Étude « écart au classement » (Patrick, 15/12/2026) — analyse de la table construite par construire.py.

Volet 1 : écart de points au classement entre les deux équipes, avant le match (brut et par match joué).
Volet 2 : profil de la carte (buts marqués / encaissés / points par match au même lieu, 10 derniers, 5 minimum) ; l'écart au
classement apporte-t-il quelque chose EN PLUS du profil ? et en plus des cotes du marché ?

Périodes : apprentissage 2005-06 → 2015-16, vérification 2016-17 → 2026-27 (jamais vue pendant l'apprentissage).
Cotes Football-Data (clôture moyenne, sans marge) = ÉVALUATION seulement (décision du 19/10/2026).
Usage : python etudes/ecart_classement_2026_12/analyse.py <table.csv.gz> <sortie.json>
"""
import json
import sys

import numpy as np
import pandas as pd

MARCHES = {
    "victoire_dom": lambda h, a: h > a,
    "nul": lambda h, a: h == a,
    "victoire_ext": lambda h, a: h < a,
    "x1": lambda h, a: h >= a,
    "x2": lambda h, a: h <= a,
    "12": lambda h, a: h != a,
    "plus15": lambda h, a: h + a >= 2,
    "plus25": lambda h, a: h + a >= 3,
    "moins25": lambda h, a: h + a <= 2,
    "moins35": lambda h, a: h + a <= 3,
    "btts": lambda h, a: (h > 0) & (a > 0),
    "dom_marque": lambda h, a: h > 0,
    "ext_marque": lambda h, a: a > 0,
    "x1_plus15": lambda h, a: (h >= a) & (h + a >= 2),
    "x1_moins45": lambda h, a: (h >= a) & (h + a <= 4),
}
J_MIN = 6        # au moins 6 matchs joués par chaque équipe pour que le classement ait un sens
N_MIN = 5        # profil de la carte : 5 matchs minimum au même lieu


def charger(chemin):
    t = pd.read_csv(chemin)
    h, a = t["bd"].values, t["be"].values
    for k, f in MARCHES.items():
        t[k] = f(h, a).astype(int)
    t["ecart"] = t["pts_d"] - t["pts_e"]
    t["ecart_ppm"] = t["pts_d"] / t["j_d"].replace(0, np.nan) - t["pts_e"] / t["j_e"].replace(0, np.nan)
    t["ecart_dif_pm"] = t["dif_d"] / t["j_d"].replace(0, np.nan) - t["dif_e"] / t["j_e"].replace(0, np.nan)
    t["ecart_rang_rel"] = (t["rang_e"] - t["rang_d"]) / t["nb_eq"]            # > 0 : l'équipe qui reçoit est mieux classée
    t["journee"] = t[["j_d", "j_e"]].min(axis=1)
    t["periode"] = np.where(t["saison"].astype(str).str.zfill(4) <= "1516", "apprentissage", "verification")
    t["saison"] = t["saison"].astype(str).str.zfill(4)
    # cotes sans marge
    inv = 1 / t[["oH", "oD", "oA"]]
    s = inv.sum(axis=1)
    t["pH"], t["pD"], t["pA"] = inv["oH"] / s, inv["oD"] / s, inv["oA"] / s
    inv25 = 1 / t[["oP25", "oM25"]]
    t["pP25"] = inv25["oP25"] / inv25.sum(axis=1, min_count=2)
    for c in ("pH", "pD", "pA"):
        t.loc[t[["oH", "oD", "oA"]].isna().any(axis=1), c] = np.nan
    t["profil"] = (t["n_d"] >= N_MIN) & (t["n_e"] >= N_MIN)
    t["force_profil"] = (t["dm"] - t["de"]) - (t["em"] - t["ee"])           # écart de différence de buts au lieu du match
    return t


def taux(df, col, bornes, marches):
    out = []
    lab = pd.cut(df[col], bornes, right=False)
    for k, g in df.groupby(lab, observed=True):
        r = {"tranche": str(k), "matchs": int(len(g))}
        for m in marches:
            r[m] = round(100 * g[m].mean(), 1)
        out.append(r)
    return out


# ---------- régression logistique (Newton), sans dépendance ----------
def _logit_fit(X, y, l2=1e-4, it=50):
    X = np.column_stack([np.ones(len(X)), X])
    w = np.zeros(X.shape[1])
    for _ in range(it):
        p = 1 / (1 + np.exp(-np.clip(X @ w, -30, 30)))
        g = X.T @ (p - y) + l2 * np.r_[0, w[1:]]
        H = (X * (p * (1 - p))[:, None]).T @ X + l2 * np.diag(np.r_[0, np.ones(len(w) - 1)])
        dw = np.linalg.solve(H, g)
        w -= dw
        if np.abs(dw).max() < 1e-8:
            break
    return w


def _pred(w, X):
    X = np.column_stack([np.ones(len(X)), X])
    return 1 / (1 + np.exp(-np.clip(X @ w, -30, 30)))


def _logloss(p, y):
    p = np.clip(p, 1e-9, 1 - 1e-9)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def gain_information(df, marche, base_cols, ajout_cols):
    """Perte logarithmique sur la vérification : modèle de base contre base + ajout (appris sur l'apprentissage seul)."""
    d = df.dropna(subset=base_cols + ajout_cols + [marche])
    A, V = d[d.periode == "apprentissage"], d[d.periode == "verification"]
    mu, sd = A[base_cols + ajout_cols].mean(), A[base_cols + ajout_cols].std().replace(0, 1)
    z = lambda D, c: ((D[c] - mu[c]) / sd[c]).values
    yA, yV = A[marche].values, V[marche].values
    w0 = _logit_fit(z(A, base_cols), yA)
    w1 = _logit_fit(z(A, base_cols + ajout_cols), yA)
    l0, l1 = _logloss(_pred(w0, z(V, base_cols)), yV), _logloss(_pred(w1, z(V, base_cols + ajout_cols)), yV)
    # bootstrap par saison-division pour l'incertitude du gain
    p0, p1 = _pred(w0, z(V, base_cols)), _pred(w1, z(V, base_cols + ajout_cols))
    e = np.clip
    ll0 = -(yV * np.log(e(p0, 1e-9, 1)) + (1 - yV) * np.log(e(1 - p0, 1e-9, 1)))
    ll1 = -(yV * np.log(e(p1, 1e-9, 1)) + (1 - yV) * np.log(e(1 - p1, 1e-9, 1)))
    diff = ll0 - ll1
    grp = (V["saison"] + V["div"]).values
    cles = np.unique(grp)
    idx = {c: np.where(grp == c)[0] for c in cles}
    rng = np.random.default_rng(0)
    boots = []
    for _ in range(300):
        tir = rng.choice(cles, len(cles))
        ii = np.concatenate([idx[c] for c in tir])
        boots.append(diff[ii].mean())
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return {"matchs_verification": int(len(V)), "perte_base": round(l0, 5), "perte_avec": round(l1, 5),
            "gain_pour_mille": round(1000 * (l0 - l1) / l0, 2), "ic95_gain_absolu": [round(float(lo), 5), round(float(hi), 5)],
            "coef_ajout": [round(float(c), 3) for c in w1[1 + len(base_cols):]]}


def main():
    t = charger(sys.argv[1])
    R = {"matchs_total": int(len(t)), "periode": [t.date.min(), t.date.max()]}
    E = t[(t.j_d >= J_MIN) & (t.j_e >= J_MIN)].copy()
    R["matchs_classement"] = int(len(E))
    M = list(MARCHES)

    # ---- Volet 1a : taux par écart de points brut, par phase de saison
    bornes_brut = [-200, -20, -12, -7, -3, 3, 7, 12, 20, 200]
    R["v1_brut"] = {}
    for nom, (j0, j1) in {"journees_6_12": (6, 12), "journees_13_24": (13, 24), "journees_25_plus": (25, 99)}.items():
        g = E[(E.journee >= j0) & (E.journee <= j1)]
        R["v1_brut"][nom] = taux(g, "ecart", bornes_brut, M)
    # ---- Volet 1b : écart de points PAR MATCH (comparable toute la saison), par période
    bornes_ppm = [-9, -1.0, -0.6, -0.3, -0.1, 0.1, 0.3, 0.6, 1.0, 9]
    R["v1_ppm"] = {p: taux(E[E.periode == p], "ecart_ppm", bornes_ppm, M) for p in ("apprentissage", "verification")}
    R["v1_ppm_tout"] = taux(E, "ecart_ppm", bornes_ppm, M)

    # ---- Volet 1c : la cote sait-elle déjà ? réel − probabilité de la cote, par tranche d'écart
    C = E.dropna(subset=["pH", "pD", "pA"]).copy()
    C["px1"], C["px2"] = C.pH + C.pD, C.pA + C.pD
    comp = []
    for p in ("apprentissage", "verification"):
        g = C[C.periode == p]
        for k, s in g.groupby(pd.cut(g.ecart_ppm, bornes_ppm, right=False), observed=True):
            comp.append({"periode": p, "tranche": str(k), "matchs": int(len(s)),
                         "dom_reel": round(100 * s.victoire_dom.mean(), 1), "dom_cote": round(100 * s.pH.mean(), 1),
                         "nul_reel": round(100 * s.nul.mean(), 1), "nul_cote": round(100 * s.pD.mean(), 1),
                         "ext_reel": round(100 * s.victoire_ext.mean(), 1), "ext_cote": round(100 * s.pA.mean(), 1)})
    R["v1_contre_cote"] = comp

    # ---- Volet 1d : à cote égale (cote domicile 1,26-1,60 / 1,60-2,10 ; X1 en cote estimée), l'écart change-t-il la réussite ?
    pratique = []
    for (lo, hi) in [(1.26, 1.45), (1.45, 1.70), (1.70, 2.10), (2.10, 2.80)]:
        g = C[(C.oH >= lo) & (C.oH < hi)]
        for k, s in g.groupby(pd.cut(g.ecart_ppm, [-9, -0.3, 0.3, 0.8, 9], right=False), observed=True):
            for p in ("apprentissage", "verification"):
                ss = s[s.periode == p]
                if len(ss) >= 100:
                    pratique.append({"cote_dom": f"{lo}-{hi}", "ecart_ppm": str(k), "periode": p, "matchs": int(len(ss)),
                                     "victoire_dom": round(100 * ss.victoire_dom.mean(), 1), "prob_cote": round(100 * ss.pH.mean(), 1),
                                     "x1": round(100 * ss.x1.mean(), 1), "prob_x1": round(100 * (ss.pH + ss.pD).mean(), 1)})
    R["v1_a_cote_egale"] = pratique
    # même chose côté extérieur
    prat_ext = []
    for (lo, hi) in [(1.26, 1.70), (1.70, 2.40)]:
        g = C[(C.oA >= lo) & (C.oA < hi)]
        for k, s in g.groupby(pd.cut(g.ecart_ppm, [-9, -0.8, -0.3, 0.3, 9], right=False), observed=True):
            for p in ("apprentissage", "verification"):
                ss = s[s.periode == p]
                if len(ss) >= 100:
                    prat_ext.append({"cote_ext": f"{lo}-{hi}", "ecart_ppm": str(k), "periode": p, "matchs": int(len(ss)),
                                     "victoire_ext": round(100 * ss.victoire_ext.mean(), 1), "prob_cote": round(100 * ss.pA.mean(), 1),
                                     "x2": round(100 * ss.x2.mean(), 1), "prob_x2": round(100 * (ss.pA + ss.pD).mean(), 1)})
    R["v1_a_cote_egale_ext"] = prat_ext

    # ---- Volet 2 : profil seul vs profil + classement (régression, apprise 2005-2016, jugée 2016-2026)
    P = E[E.profil].copy()
    prof = ["dm", "de", "dp", "em", "ee", "ep"]
    clas = ["ecart_ppm", "ecart_dif_pm", "ecart_rang_rel"]
    R["v2_info_en_plus_du_profil"] = {m: gain_information(P, m, prof, clas) for m in
                                      ["victoire_dom", "nul", "victoire_ext", "x1", "x2", "plus15", "plus25", "moins35", "btts"]}
    R["v2_info_en_plus_de_la_cote"] = {}
    PC = P.dropna(subset=["pH", "pD", "pA", "pP25"]).copy()
    PC["lH"], PC["lD"], PC["lA"] = [np.log(PC[c] / (1 - PC[c])) for c in ("pH", "pD", "pA")]
    PC["lP25"] = np.log(PC.pP25 / (1 - PC.pP25))
    cote = ["lH", "lD", "lA", "lP25"]
    for m in ["victoire_dom", "nul", "victoire_ext", "x1", "x2", "plus15", "plus25", "moins35", "btts"]:
        R["v2_info_en_plus_de_la_cote"][m] = {"classement": gain_information(PC, m, cote, clas),
                                              "profil": gain_information(PC, m, cote, prof),
                                              "profil_et_classement": gain_information(PC, m, cote, prof + clas)}

    # ---- Volet 2b : à profil égal, l'écart au classement change-t-il la réussite ? (force du profil × écart par match)
    tab2 = []
    for k1, s1 in P.groupby(pd.cut(P.force_profil, [-9, -1.0, -0.4, 0.4, 1.0, 1.8, 9], right=False), observed=True):
        for k2, s2 in s1.groupby(pd.cut(s1.ecart_ppm, [-9, -0.5, -0.1, 0.1, 0.5, 9], right=False), observed=True):
            if len(s2) >= 200:
                tab2.append({"force_profil": str(k1), "ecart_ppm": str(k2), "matchs": int(len(s2)),
                             **{m: round(100 * s2[m].mean(), 1) for m in ["victoire_dom", "nul", "victoire_ext", "x1", "x2", "plus15", "moins35"]}})
    R["v2_profil_x_classement"] = tab2

    # ---- Volet 2c : signaux contraires (profil favorable au domicile, classement favorable à l'extérieur, et l'inverse)
    contra = {}
    for nom, msk in {"profil_dom_fort_classement_dom_devant": (P.force_profil >= 1.0) & (P.ecart_ppm >= 0.3),
                     "profil_dom_fort_classement_ext_devant": (P.force_profil >= 1.0) & (P.ecart_ppm <= -0.1),
                     "profil_ext_fort_classement_ext_devant": (P.force_profil <= -0.4) & (P.ecart_ppm <= -0.3),
                     "profil_ext_fort_classement_dom_devant": (P.force_profil <= -0.4) & (P.ecart_ppm >= 0.1)}.items():
        s = P[msk]
        contra[nom] = {"matchs": int(len(s)), **{p: {m: round(100 * s[s.periode == p][m].mean(), 1) for m in ["victoire_dom", "x1", "x2", "victoire_ext", "nul"]} for p in ("apprentissage", "verification")}}
        sc = s.dropna(subset=["pH"])
        contra[nom]["prob_cote"] = {"victoire_dom": round(100 * sc.pH.mean(), 1), "x1": round(100 * (sc.pH + sc.pD).mean(), 1),
                                    "x2": round(100 * (sc.pA + sc.pD).mean(), 1), "victoire_ext": round(100 * sc.pA.mean(), 1)}
    R["v2_signaux_contraires"] = contra

    # ---- Volet 2d : simulation à la manière d'Analyse Verdict — profil favorable au pari, cote estimée d'au moins 1,26
    #      (cote Football-Data moyenne de clôture ; X1 = 1 / (pH + pD) avec 5 % de marge), réussite selon l'écart au classement
    S = P.dropna(subset=["pH"]).copy()
    S["cote_x1"] = 0.95 / (S.pH + S.pD)
    S["cote_x2"] = 0.95 / (S.pA + S.pD)
    sim = []
    cas = {"victoire_dom": ((S.force_profil >= 1.0) & (S.oH >= 1.26), "pH", 1),
           "x1": ((S.force_profil >= 0.4) & (S.cote_x1 >= 1.26), None, 1),
           "victoire_ext": ((S.force_profil <= -0.4) & (S.oA >= 1.26), "pA", -1),
           "x2": ((S.force_profil <= -0.4) & (S.cote_x2 >= 1.26), None, -1)}
    for m, (msk, pc, sens) in cas.items():
        g = S[msk]
        for k, s in g.groupby(pd.cut(sens * g.ecart_ppm, [-9, -0.3, 0.0, 0.3, 0.6, 1.0, 9], right=False), observed=True):
            for p in ("apprentissage", "verification"):
                ss = s[s.periode == p]
                if len(ss) < 100:
                    continue
                prob = ss[pc] if pc else (ss.pH + ss.pD if m == "x1" else ss.pA + ss.pD)
                sim.append({"marche": m, "ecart_ppm_en_faveur_du_pari": str(k), "periode": p, "matchs": int(len(ss)),
                            "reussite": round(100 * ss[m].mean(), 1), "prob_cote": round(100 * prob.mean(), 1)})
    R["v2_simulation_verdict"] = sim
    json.dump(R, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("ok", R["matchs_total"], R["matchs_classement"])


if __name__ == "__main__":
    main()
