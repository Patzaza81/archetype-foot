# -*- coding: utf-8 -*-
"""Apprentissage complet du sélecteur sur des pronostics réglés du passé : pénalité, modèle, référence et seuil.
Utilisé à l'identique par le rejeu saison par saison, l'évaluation sur le réel et le modèle de production expérimental."""
from __future__ import annotations

import pandas as pd

from .candidats import BIT_MOTEUR, MOTEURS
from .modele import Modele, choisir_lambda
from .selecteur import apprendre_seuil, controle_marches, plancher_moteurs, reference, seuil_productif, un_par_match


def moteurs_calibres(P: pd.DataFrame, periodes_validation: list[int]) -> list[str]:
    """Moteurs dont l'effet a pu être mesuré hors échantillon : au moins un pronostic réglé dans CHACUNE des périodes de validation.
    Les autres (sans historique, comme Omega et Sigma Europe absents du rejeu) seront neutralisés au classement."""
    P = P[P.gagne.notna()]
    return [mo for mo in MOTEURS if all(((P[P.saison == v].bm.values & BIT_MOTEUR[mo]) > 0).any() for v in periodes_validation)]


def apprendre(P: pd.DataFrame, periodes_validation: list[int]) -> dict:
    """P : pronostics réglés (colonne `saison` = période). Les périodes de validation sont prédites hors échantillon
    (apprentissage sur les périodes d'avant) pour choisir la pénalité, mesurer la référence et fixer le seuil ;
    le modèle final est ensuite appris sur tout P. Les pronostics non éligibles (moteurs neutralisés seuls) n'entrent pas dans l'apprentissage."""
    P = P[P.gagne.notna()]
    if "eligible" in P:
        P = P[P.eligible.astype(bool)]
    lam, pertes, q = choisir_lambda(P, periodes_validation)
    V = P[P.saison.isin(periodes_validation)]
    ref_nom, ref_taux, det = reference(V)
    U = un_par_match(V, q.loc[V.index].values)
    g = U.gagne.astype(float).values; plancher = plancher_moteurs(det, ref_nom)
    seuil_unitaire = apprendre_seuil(U.p.values, g, ref_taux)
    seuil = seuil_productif(U.p.values, g, ref_taux, plancher)
    ctl = controle_marches(U.canon.values, U.p.values, g, seuil, plancher, U.jour.values)
    m = Modele(lam).ajuster(P)
    return {"modele": m, "lambda": lam, "moteurs_calibres": moteurs_calibres(P, periodes_validation), "pertes": pertes, "reference": ref_nom, "reference_reussite": ref_taux,
            "moteurs_validation": det, "seuil": seuil, "regle_seuil": "ensemble+plancher", "plancher": plancher,
            "seuil_unitaire": seuil_unitaire, "controle_marches": ctl,
            "origine_controle_marches": f"périodes de validation {periodes_validation}", "retenus_validation": int((U.p >= seuil).sum()),
            "reussite_retenus_validation": float(U[U.p >= seuil].gagne.astype(float).mean()) if (U.p >= seuil).any() else None}


def vers_json(A: dict, origine: str) -> dict:
    return {"origine": origine, "moteurs_calibres": A["moteurs_calibres"], "seuil": round(A["seuil"], 4), "regle_seuil": A["regle_seuil"],
            "plancher": round(A["plancher"], 4), "seuil_unitaire": round(A["seuil_unitaire"], 4), "reference": A["reference"], "reference_reussite": round(A["reference_reussite"], 4),
            "retenus_validation": A["retenus_validation"], "reussite_retenus_validation": A["reussite_retenus_validation"],
            "pertes_validation": {str(k): round(v, 5) for k, v in A["pertes"].items()},
            "moteurs_validation": {k: {kk: round(vv, 4) for kk, vv in v.items()} for k, v in A["moteurs_validation"].items()},
            "controle_marches": A["controle_marches"], "origine_controle_marches": A["origine_controle_marches"],
            "modele": A["modele"].vers_json()}
