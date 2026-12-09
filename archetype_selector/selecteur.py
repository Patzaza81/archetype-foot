# -*- coding: utf-8 -*-
"""Sélection : classement quotidien global de tous les pronostics jouables, un seul par match, et seuil de fiabilité appris.

Seuil (aucun chiffre fixé à la main) : sur des saisons passées prédites hors échantillon, on mesure la réussite de chaque moteur seul ;
la référence est celle du moteur le plus sûr (plus haute borne basse de Wilson, pour ne pas se fier à un petit échantillon chanceux).
Le seuil est la probabilité estimée la plus basse à partir de laquelle la réussite réelle observée (calibration isotonique, sans
paramètre) atteint cette référence. Autrement dit : chaque pronostic retenu, pris seul, est au moins aussi fiable que le meilleur
moteur seul ; sous cette condition, le sélecteur retient tout ce qui la remplit, sans nombre fixé. Un jour sans pronostic au-dessus du seuil : « aucune sélection retenue »."""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

from .candidats import presence
from .modele import Modele, wilson

AUCUNE = "Aucune sélection retenue : aucun pronostic du jour n'atteint la fiabilité du meilleur moteur seul."


def un_par_match(P: pd.DataFrame, p: np.ndarray, seuils: np.ndarray | None = None) -> pd.DataFrame:
    """Le pronostic le plus probable de chaque match (à égalité, la meilleure cote). Avec des seuils par pronostic (seuils par marché),
    un pronostic au-dessus du seuil de son marché passe avant ceux qui sont en dessous du leur."""
    Q = P.assign(p=p)
    if seuils is None:
        return Q.sort_values(["p", "cote"], ascending=False).drop_duplicates("match")
    Q = Q.assign(seuil_ligne=seuils, _passe=(Q.p.values >= seuils))
    return Q.sort_values(["_passe", "p", "cote"], ascending=False).drop_duplicates("match").drop(columns="_passe")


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


# ------------------------------------------------------------ calibration par marché
def n_min_calibration(ecart: float = 0.02, p: float = 0.75, z: float = 1.96) -> int:
    """Pronostics réglés qu'il faut à un marché pour mesurer sa réussite à ± `ecart` près (IC 95 %) autour de p : écart par défaut
    de 2 points, l'ordre de grandeur des différences de réussite observées entre marchés (73,4 à 77,8 % en rejeu)."""
    return math.ceil(z * z * p * (1 - p) / (ecart * ecart))


N_MIN_MARCHE = n_min_calibration()          # 1 801


def _paliers(p: np.ndarray, y: np.ndarray) -> list[list[float]]:
    """Courbe isotonique résumée en paliers [probabilité estimée à partir de laquelle, réussite réelle]."""
    x, cal = isotone(p, y)
    out = []
    for xi, ci in zip(x, cal):
        if not out or abs(ci - out[-1][1]) > 1e-12:
            out.append([round(float(xi), 6), round(float(ci), 6)])
    return out


def taux_calibre(p: float, paliers: list[list[float]]) -> float | None:
    """Réussite réelle passée (courbe isotonique d'un marché) pour une probabilité estimée p."""
    if p is None or (isinstance(p, float) and np.isnan(p)) or not paliers:
        return None
    v = paliers[0][1]
    for x, c in paliers:
        if p >= x:
            v = c
        else:
            break
    return v


def calibration_par_marche(canon, p, gagne, cible: float, n_min: int = N_MIN_MARCHE) -> dict:
    """Pour chaque marché (paris équivalents réunis sous leur nom canonique) : nombre de pronostics réglés prédits hors échantillon,
    réussite, borne basse de Wilson, courbe de calibration isotonique PROPRE au marché, et seuil propre : la plus petite probabilité
    estimée dont la réussite réelle du marché atteint la cible. Sous `n_min` pronostics, la calibration du marché est déclarée
    insuffisante : aucun taux fiable ne lui est attribué. Clé « * » : tous marchés réunis (calibration globale)."""
    D = pd.DataFrame({"canon": np.asarray(canon), "p": np.asarray(p, float), "g": np.asarray(gagne, float)}).dropna()
    out = {}
    for m, x in [("*", D)] + list(D.groupby("canon")):
        n = len(x); k = float(x.g.sum())
        r = {"n": n, "reussite": round(k / n, 4) if n else None, "wilson": round(wilson(k, n), 4), "p_moyenne": round(float(x.p.mean()), 4) if n else None}
        if n < n_min:
            out[m] = {**r, "statut": "insuffisante"}
            continue
        s = apprendre_seuil(x.p.values, x.g.values, cible); a = x[x.p >= s]
        out[m] = {**r, "statut": "suffisante", "seuil": round(s, 6), "retenus": len(a),
                  "reussite_retenus": round(float(a.g.mean()), 4) if len(a) else None, "paliers": _paliers(x.p.values, x.g.values)}
    return out


def seuils_lignes(canon, table: dict | None, seuil_global: float, insuffisant: str = "exclure") -> np.ndarray:
    """Seuil applicable à chaque pronostic : celui de son marché si sa calibration est suffisante ; sinon, selon `insuffisant`,
    jamais retenu (« exclure », seuil infini) ou seuil global (« global »). Sans table : seuil global partout."""
    if not table:
        return np.full(len(canon), seuil_global)
    autre = np.inf if insuffisant == "exclure" else seuil_global
    return np.array([table[c]["seuil"] if c in table and table[c]["statut"] == "suffisante" else autre for c in canon], float)


def controle_marches(canon, p, gagne, seuil: float, cible: float, n_min: int = N_MIN_MARCHE) -> dict:
    """Contrôle par marché sur un historique de pronostics prédits hors échantillon (un par match) :
    - n, réussite et borne basse de Wilson du marché ; statut de calibration « suffisante » (au moins n_min pronostics réglés) ou
      « insuffisante » (aucun taux fiable n'est alors annoncé pour le marché) ;
    - retenus passés du marché (probabilité >= seuil) : n, réussite, bornes de Wilson ;
    - `suspendu` : la borne HAUTE à 95 % de la réussite de ses retenus passés est sous la cible. Ce marché, nettement moins fiable que
      la référence malgré la probabilité annoncée, n'est plus retenu. Un marché sans historique n'apparaît pas dans la table."""
    D = pd.DataFrame({"canon": np.asarray(canon), "p": np.asarray(p, float), "g": np.asarray(gagne, float)}).dropna()
    out = {}
    for m, x in D.groupby("canon"):
        n, k = len(x), float(x.g.sum()); r = x[x.p >= seuil]; nr, kr = len(r), float(r.g.sum())
        haut = 1 - wilson(nr - kr, nr) if nr else 1.0
        out[m] = {"n": n, "reussite": round(k / n, 4), "wilson": round(wilson(k, n), 4), "statut": "suffisante" if n >= n_min else "insuffisante",
                  "retenus": nr, "reussite_retenus": round(kr / nr, 4) if nr else None, "wilson_retenus": round(wilson(kr, nr), 4) if nr else None,
                  "borne_haute_retenus": round(haut, 4), "suspendu": bool(nr and haut < cible)}
    return out


def avis_marche(canon: str, table: dict | None) -> tuple[dict | None, str | None]:
    """-> (résumé de la calibration du marché à afficher, motif d'exclusion ou None)."""
    if table is None:
        return None, None
    t = table.get(canon)
    if t is None:
        return {"statut": "sans historique"}, "marché sans historique de calibration : aucune réussite connue, jamais retenu"
    info = {k: t[k] for k in ("statut", "n", "reussite", "wilson", "retenus", "reussite_retenus", "borne_haute_retenus")}
    if t["suspendu"]:
        return info, (f"marché suspendu : ses retenus passés gagnent {t['reussite_retenus'] * 100:.1f} % (borne haute {t['borne_haute_retenus'] * 100:.1f} %), "
                      "nettement sous la référence")
    return info, None


def classement(P: pd.DataFrame, modele: Modele, seuil: float) -> pd.DataFrame:
    """Classement global (tous jours confondus de P) : un pronostic par match ; `retenu` si p >= seuil (ou, avec une colonne `seuil_ligne`,
    si p atteint le seuil propre à son marché). Les retenus d'abord, puis du plus au moins probable.
    Les pronostics non éligibles sont classés après les autres, sans probabilité, et jamais retenus."""
    if P.empty:
        return P.assign(p=[], retenu=[])
    if "seuil_ligne" in P:                                  # seuils par marché déjà posés sur chaque pronostic
        Q = un_par_match(P.drop(columns="seuil_ligne"), probas(P, modele), P.seuil_ligne.values)
        Q["retenu"] = (Q.p >= Q.seuil_ligne).fillna(False).astype(bool)
    else:
        Q = un_par_match(P, probas(P, modele))
        Q["retenu"] = (Q.p >= seuil).fillna(False).astype(bool)
    Q["rang"] = Q.assign(_q=Q.p.fillna(-1)).sort_values(["retenu", "_q", "cote"], ascending=False).groupby("jour").cumcount().reindex(Q.index) + 1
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
        for c in ("calibration_marche", "non_calibres", "motif", "cote_betpawa", "entrees"):
            v = getattr(r, c, None)
            if v is not None and not (isinstance(v, float) and np.isnan(v)) and v != "":
                d[c] = v
        lignes.append(d)
    return {"jour": jour, "seuil": round(seuil, 4), "reference": reference_txt, "retenus": int(len(ret)),
            "message": None if len(ret) else AUCUNE, "classement": lignes}
