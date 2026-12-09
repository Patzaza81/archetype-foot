# -*- coding: utf-8 -*-
"""Sélection : classement quotidien global de tous les pronostics jouables, un seul par match, et seuil de fiabilité appris.

Seuil (aucun chiffre fixé à la main) : sur des saisons passées prédites hors échantillon, on mesure la réussite de chaque moteur seul ;
la référence est celle du moteur le plus sûr (plus haute borne basse de Wilson, pour ne pas se fier à un petit échantillon chanceux).
Le seuil est la probabilité estimée la plus basse à partir de laquelle la réussite réelle observée (calibration isotonique, sans
paramètre) atteint cette référence. Autrement dit : chaque pronostic retenu, pris seul, est au moins aussi fiable que le meilleur
moteur seul ; sous cette condition, le sélecteur retient tout ce qui la remplit, sans nombre fixé. Un jour sans pronostic au-dessus du seuil : « aucune sélection retenue »."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .candidats import presence
from .modele import Modele, wilson

AUCUNE = "Aucune sélection retenue : aucun pronostic du jour n'atteint la fiabilité du meilleur moteur seul."


def un_par_match(P: pd.DataFrame, p: np.ndarray) -> pd.DataFrame:
    """Le pronostic le plus probable de chaque match (à égalité, la meilleure cote)."""
    Q = P.assign(p=p)
    return Q.sort_values(["p", "cote"], ascending=False).drop_duplicates("match")


def moteurs_seuls(P: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Les pronostics de chaque moteur seul (Verdict seul = ses paris « TIENT »)."""
    pr = presence(P)
    return {e: P[pr[e]] for e in pr if e != "Verdict RÉSERVE" and pr[e].any()}


def reference(P: pd.DataFrame) -> tuple[str, float, dict]:
    """Moteur seul le plus sûr sur P (pronostics réglés) : -> (nom, réussite, détail de tous les moteurs)."""
    det = {}
    for e, x in moteurs_seuls(P[P.gagne.notna()]).items():
        k, n = float(x.gagne.astype(float).sum()), len(x)
        det[e] = {"n": n, "reussite": k / n, "wilson": wilson(k, n)}
    if not det:
        return "", 1.0, det
    e = max(det, key=lambda m: det[m]["wilson"])
    return e, det[e]["reussite"], det


def isotone(p: np.ndarray, y: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Calibration isotonique (algorithme PAV, sans paramètre) : réussite réelle en fonction de la probabilité estimée,
    forcée croissante. -> (probabilités triées, réussite calibrée correspondante)."""
    o = np.argsort(p, kind="stable"); x, v = p[o], y[o].astype(float)
    moy, poids, fin = [], [], []
    for i in range(len(v)):
        moy.append(v[i]); poids.append(1.0); fin.append(i)
        while len(moy) > 1 and moy[-2] > moy[-1]:
            w = poids[-2] + poids[-1]; m = (moy[-2] * poids[-2] + moy[-1] * poids[-1]) / w
            moy[-2:] = [m]; poids[-2:] = [w]; fin[-2:] = [fin[-1]]
    cal = np.empty(len(v)); debut = 0
    for m, f in zip(moy, fin):
        cal[debut:f + 1] = m; debut = f + 1
    return x, cal


def apprendre_seuil(p: np.ndarray, gagne: np.ndarray, cible: float) -> float:
    """Plus petite probabilité estimée dont la réussite RÉELLE (calibration isotonique sur le passé) atteint `cible` :
    chaque pronostic retenu, pris seul, est au moins aussi fiable que la référence. -> 1.0 si aucun n'y arrive."""
    if not len(p):
        return 1.0
    x, cal = isotone(np.asarray(p, float), np.asarray(gagne, float))
    ok = np.where(cal >= cible)[0]
    return float(x[ok.min()]) if len(ok) else 1.0


def probas(P: pd.DataFrame, modele: Modele) -> np.ndarray:
    """Probabilité estimée de chaque pronostic ; vide (NaN) pour un pronostic non éligible (moteur non calibré seul, cote non vérifiée)."""
    p = modele.proba(P) if len(P) else np.array([])
    return np.where(P.eligible.values.astype(bool), p, np.nan) if "eligible" in P else p


def classement(P: pd.DataFrame, modele: Modele, seuil: float) -> pd.DataFrame:
    """Classement global (tous jours confondus de P) : un pronostic par match, du plus au moins probable ; `retenu` si p >= seuil.
    Les pronostics non éligibles sont classés après les autres, sans probabilité, et jamais retenus."""
    if P.empty:
        return P.assign(p=[], retenu=[])
    Q = un_par_match(P, probas(P, modele))
    Q["retenu"] = (Q.p >= seuil).fillna(False).astype(bool)
    Q["rang"] = Q.assign(_q=Q.p.fillna(-1)).sort_values(["_q", "cote"], ascending=False).groupby("jour").cumcount().reindex(Q.index) + 1
    return Q.sort_values(["jour", "rang"])


def sortie_jour(Q: pd.DataFrame, jour: str, seuil: float, reference_txt: str) -> dict:
    """Le classement d'un jour au format JSON (page ou fichier) ; message explicite si rien n'est retenu."""
    x = Q[Q.jour == jour]
    ret = x[x.retenu]
    lignes = []
    for r in x.itertuples():
        d = {"rang": int(r.rang), "match": r.match, "competition": r.competition, "domicile": getattr(r, "domicile", None),
             "exterieur": getattr(r, "exterieur", None), "coup_d_envoi_utc": getattr(r, "coup_d_envoi_utc", None), "marche": r.canon,
             "sig": str(int(r.sig)),
             "cote": round(float(r.cote), 2), "probabilite": None if pd.isna(r.p) else round(float(r.p), 4),
             "moteurs": r.moteurs, "accord": int(r.n_moteurs), "opposes": int(r.n_opposes), "verdict_contre": bool(r.contre_verdict),
             "retenu": bool(r.retenu)}
        for c in ("non_calibres", "motif", "cote_betpawa", "entrees"):
            v = getattr(r, c, None)
            if v is not None and not (isinstance(v, float) and np.isnan(v)) and v != "":
                d[c] = v
        lignes.append(d)
    return {"jour": jour, "seuil": round(seuil, 4), "reference": reference_txt, "retenus": int(len(ret)),
            "message": None if len(ret) else AUCUNE, "classement": lignes}
