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

AUCUNE = "Aucune sélection retenue : aucun pronostic du jour n'atteint le seuil de fiabilité du sélecteur."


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


def seuil_ensemble(p: np.ndarray, gagne: np.ndarray, cible: float) -> float:
    """Plus petit seuil s dont la réussite D'ENSEMBLE des pronostics passés (p >= s) atteint encore la cible : le plus grand volume,
    donc le plus de gagnants, sans que la fiabilité de l'ensemble passe sous celle du meilleur moteur seul. -> 1.0 si aucun."""
    p = np.asarray(p, float); g = np.asarray(gagne, float)
    if not len(p):
        return 1.0
    o = np.argsort(-p, kind="stable"); ps, gs = p[o], g[o]
    taux = np.cumsum(gs) / np.arange(1, len(gs) + 1)
    ok = np.where(taux >= cible)[0]
    if not len(ok):
        return 1.0
    i = ok.max()
    while i + 1 < len(ps) and ps[i + 1] == ps[i]:       # ne pas couper entre deux probabilités égales
        i -= 1
        if i < 0:
            return 1.0
    return float(ps[i])


def seuil_plancher(p: np.ndarray, gagne: np.ndarray, plancher: float) -> float:
    """Plus petite probabilité estimée dont la réussite réelle passée (calibration isotonique) atteint le plancher."""
    return apprendre_seuil(p, gagne, plancher)


N_MIN_PLANCHER = 1000       # pronostics en validation pour qu'un moteur compte comme moteur « en volume » pour le plancher


def plancher_moteurs(det: dict, reference_nom: str, n_min: int = N_MIN_PLANCHER) -> float:
    """Plancher de fiabilité unitaire : la réussite du meilleur moteur, autre que la référence, qui propose un vrai volume
    (au moins n_min pronostics réglés en validation). Aucun retenu ne doit être moins fiable que ce qu'un moteur propose déjà seul.
    Sans autre moteur en volume, pas de repère plus bas : le plancher est la référence elle-même (règle unitaire, prudente)."""
    v = [x["reussite"] for k, x in det.items() if k != reference_nom and x["n"] >= n_min]
    return max(v) if v else (det.get(reference_nom) or {}).get("reussite", 1.0)


def seuil_productif(p: np.ndarray, gagne: np.ndarray, cible: float, plancher: float) -> float:
    """Règle de seuil du sélecteur (objectif : le plus de gagnants par jour sans dégrader la fiabilité) :
    le plus grand volume dont la réussite d'ensemble passée atteint la cible (meilleur moteur seul), sans aucun pronostic dont la
    réussite réelle passée, à sa probabilité, est sous le plancher."""
    return max(seuil_ensemble(p, gagne, cible), seuil_plancher(p, gagne, plancher))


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


N_MIN_SUSPENSION = 100       # retenus réglés au minimum avant de pouvoir suspendre un marché
PERIODES_CONFIRMATION = 2    # périodes chronologiques successives où le déficit doit se répéter


def _periodes(r: pd.DataFrame, k: int) -> list[pd.DataFrame]:
    """Les retenus d'un marché coupés en k périodes chronologiques successives de taille égale."""
    r = r.sort_values("jour", kind="stable")
    bornes = np.linspace(0, len(r), k + 1).round().astype(int)
    return [r.iloc[a:b] for a, b in zip(bornes[:-1], bornes[1:])]


def controle_marches(canon, p, gagne, seuil: float, cible: float, jours=None, n_min: int = N_MIN_MARCHE,
                     n_min_suspension: int = N_MIN_SUSPENSION, periodes: int = PERIODES_CONFIRMATION) -> dict:
    """Contrôle par marché sur un historique de pronostics prédits hors échantillon (un par match).

    Statistiques (toujours fournies) : n, réussite et borne basse de Wilson du marché ; retenus passés (probabilité >= seuil) : n, réussite,
    bornes de Wilson, et réussite par période chronologique. Statut de CALIBRATION : « suffisante » (au moins n_min pronostics réglés) ou
    « insuffisante » (historique trop court pour mesurer la réussite propre du marché à ± 2 points). Une calibration insuffisante ne dit
    RIEN de la qualité du marché : il reste sélectionnable selon le modèle global.

    Suspension (marché réellement faible), seulement si les trois conditions sont réunies :
      1. au moins `n_min_suspension` retenus réglés ;
      2. borne HAUTE à 95 % de leur réussite sous la cible (déficit significatif) ;
      3. confirmation chronologique : coupés en `periodes` périodes successives, les retenus sont sous la cible dans CHACUNE.
    Sans dates (`jours`), aucune confirmation n'est possible : aucune suspension. Un marché sans historique n'apparaît pas dans la table."""
    D = pd.DataFrame({"canon": np.asarray(canon), "p": np.asarray(p, float), "g": np.asarray(gagne, float),
                      "jour": np.asarray(jours) if jours is not None else np.full(len(np.asarray(canon)), "")})
    D = D.dropna(subset=["p", "g"])
    out = {}
    for m, x in D.groupby("canon"):
        n, k = len(x), float(x.g.sum()); r = x[x.p >= seuil]; nr, kr = len(r), float(r.g.sum())
        haut = 1 - wilson(nr - kr, nr) if nr else 1.0
        per = [{"du": str(y.jour.iloc[0]), "au": str(y.jour.iloc[-1]), "n": len(y), "reussite": round(float(y.g.mean()), 4)}
               for y in _periodes(r, periodes)] if jours is not None and nr >= periodes else []
        if nr < n_min_suspension:
            raison = f"pas de suspension possible : {nr} retenus réglés, il en faut au moins {n_min_suspension}"
        elif haut >= cible:
            raison = "réussite des retenus compatible avec la cible"
        elif not per:
            raison = "pas de suspension possible : aucune date pour confirmer sur plusieurs périodes"
        elif any(q["reussite"] >= cible for q in per):
            raison = "déficit non confirmé : au moins une période chronologique atteint la cible"
        else:
            raison = None
        out[m] = {"n": n, "reussite": round(k / n, 4), "wilson": round(wilson(k, n), 4), "statut": "suffisante" if n >= n_min else "insuffisante",
                  "retenus": nr, "reussite_retenus": round(kr / nr, 4) if nr else None, "wilson_retenus": round(wilson(kr, nr), 4) if nr else None,
                  "borne_haute_retenus": round(haut, 4), "periodes_retenus": per, "suspendu": raison is None,
                  "controle": raison or f"suspendu : déficit significatif et répété sur {periodes} périodes chronologiques"}
    return out


def avis_marche(canon: str, table: dict | None, suspension_active: bool = True) -> tuple[dict | None, str | None]:
    """-> (résumé de la calibration du marché à afficher, motif d'exclusion ou None). Un marché qui remplit les conditions de suspension
    n'est écarté que si `suspension_active` ; sinon il reste sélectionnable, avec une alerte."""
    if table is None:
        return None, None
    t = table.get(canon)
    if t is None:   # aucun historique : calibration insuffisante à l'extrême, ce n'est pas un défaut du marché
        return {"statut": "sans historique", "note": "aucun pronostic passé sur ce marché : réussite propre inconnue ; il reste sélectionnable selon le modèle global"}, None
    info = {k: t.get(k) for k in ("statut", "n", "reussite", "wilson", "retenus", "reussite_retenus", "borne_haute_retenus", "periodes_retenus", "controle")}
    if t["statut"] == "insuffisante":
        info["note"] = "historique trop court pour mesurer la réussite propre du marché ; ce n'est pas un jugement sur le marché, il reste sélectionnable"
    if t["suspendu"]:
        per = ", ".join(f"{q['reussite'] * 100:.1f} %" for q in t.get("periodes_retenus") or [])
        txt = (f"ses {t['retenus']} retenus passés gagnent {t['reussite_retenus'] * 100:.1f} % (borne haute {t['borne_haute_retenus'] * 100:.1f} %), "
               f"sous la référence sur chaque période ({per})")
        if suspension_active:
            return info, "marché suspendu : " + txt
        info["alerte"] = "déficit significatif et répété (suspension désactivée) : " + txt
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
