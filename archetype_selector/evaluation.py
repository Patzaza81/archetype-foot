# -*- coding: utf-8 -*-
"""Mesures communes : réussite, borne basse de Wilson, intervalle par journées (bootstrap), volume, cote, écart au témoin ;
comparaisons du sélecteur et de chaque moteur seul sur les mêmes matchs ; stabilité par saison, championnat et marché."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .modele import wilson
from .selecteur import moteurs_seuls, un_par_match


def ic_jours(g: pd.Series, jours: pd.Series, B: int = 1000, graine: int = 0) -> tuple[float, float]:
    """Intervalle à 95 % en tirant des journées entières (les paris d'un même jour ne sont pas indépendants)."""
    u = pd.DataFrame({"g": g.astype(float).values, "j": jours.values}).groupby("j").g.agg(["sum", "size"])
    if len(u) < 2:
        return float("nan"), float("nan")
    s, n = u["sum"].values, u["size"].values; rng = np.random.default_rng(graine)
    r = [s[k].sum() / n[k].sum() for k in (rng.integers(0, len(s), len(s)) for _ in range(B))]
    return float(np.percentile(r, 2.5)), float(np.percentile(r, 97.5))


def resume(x: pd.DataFrame, avec_ic: bool = True) -> dict:
    x = x[x.gagne.notna()]
    n = len(x)
    if not n:
        return {"n": 0}
    k = float(x.gagne.astype(float).sum()); jours = x.jour.nunique()
    out = {"n": n, "jours": int(jours), "par_jour": round(n / max(jours, 1), 2), "reussite": round(k / n, 4), "wilson": round(wilson(k, n), 4),
           "cote_moyenne": round(float(x.cote.mean()), 3)}
    if "temoin" in x:
        out["temoin"] = round(float(x.temoin.mean()), 4); out["ecart_temoin"] = round(k / n - float(x.temoin.mean()), 4)
    if avec_ic:
        lo, hi = ic_jours(x.gagne, x.jour); out["ic95_jours"] = [round(lo, 4), round(hi, 4)]
    return out


def retenus(T: pd.DataFrame) -> pd.DataFrame:
    """Pronostics retenus par le sélecteur (un par match, probabilité >= seuil gelé de la période)."""
    u = un_par_match(T, T.p.values)
    return u[u.p >= u.seuil]


def comparer(T: pd.DataFrame) -> dict:
    """Sélecteur contre chaque moteur seul, sur la même période ; puis sur les mêmes matchs ; puis à volume égal chaque jour."""
    S = retenus(T); res = {"Sélecteur": resume(S)}
    seuls = moteurs_seuls(T)
    for e, x in seuls.items():
        res[e] = resume(x)
    memes, volume = {}, {}
    U = un_par_match(T, T.p.values)                      # classement complet, sans seuil
    U["rang"] = U.groupby("jour").p.rank(ascending=False, method="first")
    for e, x in seuls.items():
        m = set(x.match) & set(S.match)
        memes[e] = {"matchs_communs": len(m), "moteur": resume(x[x.match.isin(m)], False), "selecteur": resume(S[S.match.isin(m)], False),
                    "part_des_matchs_du_moteur_retenus": round(len(m) / max(x.match.nunique(), 1), 4)}
        nj = x.groupby("jour").match.nunique()
        top = U[U.rang <= U.jour.map(nj).fillna(0)]
        volume[e] = {"moteur": resume(x, False), "selecteur_meme_volume": resume(top, False)}
    return {"seuls": res, "memes_matchs": memes, "meme_volume_par_jour": volume}


def combinaisons(T: pd.DataFrame, min_n: int = 200) -> list[dict]:
    """Chaque combinaison de moteurs qui proposent le même pari : réussite, témoin, écart, et nombre de saisons où l'écart est positif."""
    out = []
    for prof, x in T.groupby("moteurs"):
        if len(x) < min_n:
            continue
        r = resume(x, False)
        par = x.groupby("saison").apply(lambda y: y.gagne.astype(float).mean() - y.temoin.mean())
        r.update({"combinaison": prof, "saisons_ecart_positif": int((par > 0).sum()), "saisons": int(len(par))})
        out.append(r)
    return sorted(out, key=lambda r: -r["n"])


def stabilite(x: pd.DataFrame, col: str, min_n: int = 100) -> list[dict]:
    out = []
    for k, y in x.groupby(col):
        if len(y) >= min_n:
            out.append({col: k if not isinstance(k, (np.integer,)) else int(k), **resume(y, False)})
    return sorted(out, key=lambda r: -r["n"])
