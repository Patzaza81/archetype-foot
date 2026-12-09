# -*- coding: utf-8 -*-
"""Apprentissage complet du sélecteur sur des pronostics réglés du passé : pénalité, modèle, référence et seuil.
Utilisé à l'identique par le rejeu saison par saison, l'évaluation sur le réel et le modèle de production expérimental."""
from __future__ import annotations

import pandas as pd

from .modele import Modele, choisir_lambda
from .selecteur import apprendre_seuil, reference, un_par_match


def apprendre(P: pd.DataFrame, periodes_validation: list[int]) -> dict:
    """P : pronostics réglés (colonne `saison` = période). Les périodes de validation sont prédites hors échantillon
    (apprentissage sur les périodes d'avant) pour choisir la pénalité, mesurer la référence et fixer le seuil ;
    le modèle final est ensuite appris sur tout P."""
    P = P[P.gagne.notna()]
    lam, pertes, q = choisir_lambda(P, periodes_validation)
    V = P[P.saison.isin(periodes_validation)]
    ref_nom, ref_taux, det = reference(V)
    U = un_par_match(V, q.loc[V.index].values)
    seuil = apprendre_seuil(U.p.values, U.gagne.values, ref_taux)
    m = Modele(lam).ajuster(P)
    return {"modele": m, "lambda": lam, "pertes": pertes, "reference": ref_nom, "reference_reussite": ref_taux,
            "moteurs_validation": det, "seuil": seuil, "retenus_validation": int((U.p >= seuil).sum()),
            "reussite_retenus_validation": float(U[U.p >= seuil].gagne.astype(float).mean()) if (U.p >= seuil).any() else None}


def vers_json(A: dict, origine: str) -> dict:
    return {"origine": origine, "seuil": round(A["seuil"], 4), "reference": A["reference"], "reference_reussite": round(A["reference_reussite"], 4),
            "retenus_validation": A["retenus_validation"], "reussite_retenus_validation": A["reussite_retenus_validation"],
            "pertes_validation": {str(k): round(v, 5) for k, v in A["pertes"].items()},
            "moteurs_validation": {k: {kk: round(vv, 4) for kk, vv in v.items()} for k, v in A["moteurs_validation"].items()},
            "modele": A["modele"].vers_json()}
