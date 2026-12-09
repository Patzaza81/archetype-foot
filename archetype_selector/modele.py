# -*- coding: utf-8 -*-
"""Probabilité de réussite d'un pronostic, apprise sur le passé seulement.

    logit P(gagné) = a + b · logit(1/cote)                  le prix BetPawa (témoin « la cote seule »)
                     + effet du marché                      (marge et biais propres à chaque marché)
                     + effet de chaque moteur qui le propose (Verdict : TIENT et RÉSERVE séparés)
                     + effet du nombre de moteurs d'accord
                     + effet des moteurs qui proposent un pari incompatible, et de l'avis « ne tient pas » de Verdict

Régression logistique pénalisée (L2) écrite en numpy (aucune dépendance nouvelle). Tous les effets sauf le prix sont tirés vers 0 :
un effet ne compte que s'il est assez net. La force de la pénalité n'est pas fixée à la main : elle est choisie par validation
chronologique (on apprend sur les saisons d'avant, on mesure sur la saison suivante, plusieurs fois de suite). Un effet qui ne se
répète pas d'une période à l'autre fait perdre ces validations : la pénalité choisie l'efface. C'est ainsi que les performances
répétées pèsent plus que les accords ponctuels."""
from __future__ import annotations

import json
import math

import numpy as np
import pandas as pd

from .candidats import CODES, presence

GRILLE_LAMBDA = [0.3, 3.0, 30.0, 300.0, 3000.0, 30000.0, 300000.0]   # balayée par validation chronologique, jamais choisie à la main
ENTREES_MOTEURS = ["Sigma", "Élites", "Verdict TIENT", "Verdict RÉSERVE", "Catégories", "Best sélection", "Omega", "Sigma Europe"]


def _logit(p):
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return np.log(p / (1 - p))


class Modele:
    def __init__(self, lam: float = 30.0, marches: list[str] | None = None, avec_moteurs: bool = True):
        self.lam, self.marches, self.avec_moteurs = lam, marches, avec_moteurs
        self.coef: np.ndarray | None = None
        self.noms: list[str] = []

    # ------------------------------------------------------------ variables
    def variables(self, P: pd.DataFrame) -> tuple[np.ndarray, list[str], np.ndarray]:
        """-> X, noms des colonnes, masque des colonnes pénalisées."""
        cols, noms, pen = [np.ones(len(P)), _logit(1 / P.cote.values)], ["constante", "prix (logit 1/cote)"], [False, False]
        for m in self.marches or []:
            cols.append((P.canon.values == m).astype(float)); noms.append(f"marché {m}"); pen.append(True)
        if self.avec_moteurs:
            pr = presence(P)
            for e in ENTREES_MOTEURS:
                cols.append(pr[e].astype(float)); noms.append(f"moteur {e}"); pen.append(True)
            cols.append(np.minimum(P.n_moteurs.values - 1, 3).astype(float)); noms.append("accord (moteurs en plus)"); pen.append(True)
            cols.append(np.minimum(P.n_opposes.values, 3).astype(float)); noms.append("désaccord (moteurs opposés)"); pen.append(True)
            cols.append(P.contre_verdict.values.astype(float)); noms.append("Verdict : ne tient pas"); pen.append(True)
        return np.column_stack(cols), noms, np.array(pen)

    # ------------------------------------------------------------ apprentissage
    def ajuster(self, P: pd.DataFrame) -> "Modele":
        P = P[P.gagne.notna()]
        if self.marches is None:
            self.marches = sorted(P.canon.unique())
        X, self.noms, pen = self.variables(P)
        y = P.gagne.astype(float).values
        # agrégation des lignes identiques (cotes au centime, variables discrètes) : mêmes estimations, calcul bien plus rapide
        U, inv = np.unique(np.round(X, 6), axis=0, return_inverse=True)
        inv = inv.ravel(); n = np.bincount(inv, minlength=len(U)).astype(float); k = np.bincount(inv, weights=y, minlength=len(U))
        D = np.diag(np.where(pen, self.lam, 1e-6))
        b = np.zeros(U.shape[1]); b[1] = 1.0
        for _ in range(50):
            p = 1 / (1 + np.exp(-(U @ b)))
            g = U.T @ (k - n * p) - D @ b
            H = (U * (n * p * (1 - p))[:, None]).T @ U + D
            pas = np.linalg.solve(H, g); b += pas
            if np.abs(pas).max() < 1e-8:
                break
        self.coef = b
        return self

    def proba(self, P: pd.DataFrame) -> np.ndarray:
        X, _, _ = self.variables(P)
        return 1 / (1 + np.exp(-(X @ self.coef)))

    # ------------------------------------------------------------ lecture et sauvegarde
    def effets(self) -> dict[str, float]:
        return {n: round(float(c), 4) for n, c in zip(self.noms, self.coef)}

    def vers_json(self) -> dict:
        return {"lambda": self.lam, "marches": self.marches, "avec_moteurs": self.avec_moteurs, "coefficients": self.effets()}

    @classmethod
    def depuis_json(cls, d: dict) -> "Modele":
        m = cls(d["lambda"], d["marches"], d["avec_moteurs"])
        m.noms = list(d["coefficients"]); m.coef = np.array([d["coefficients"][n] for n in m.noms])
        return m


def perte_log(p: np.ndarray, y: np.ndarray) -> float:
    p = np.clip(p, 1e-9, 1 - 1e-9)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def validation_chronologique(P: pd.DataFrame, saisons_val: list[int], lam: float, avec_moteurs: bool = True) -> pd.Series:
    """Pour chaque saison de validation v : apprendre sur les saisons < v, prédire v. -> probabilités hors échantillon (index de P)."""
    out = pd.Series(np.nan, index=P.index)
    for v in saisons_val:
        A, T = P[(P.saison < v) & P.gagne.notna()], P[P.saison == v]
        if A.empty or T.empty:
            continue
        out.loc[T.index] = Modele(lam, avec_moteurs=avec_moteurs).ajuster(A).proba(T)
    return out


def choisir_lambda(P: pd.DataFrame, saisons_val: list[int], grille=GRILLE_LAMBDA, avec_moteurs: bool = True) -> tuple[float, dict, pd.Series]:
    """La pénalité qui prédit le mieux les saisons suivantes (perte logarithmique moyenne). -> (lambda, pertes, prédictions hors échantillon)."""
    pertes, preds = {}, {}
    for lam in grille:
        q = validation_chronologique(P, saisons_val, lam, avec_moteurs)
        ok = q.notna() & P.gagne.notna()
        pertes[lam] = perte_log(q[ok].values, P.gagne[ok].astype(float).values); preds[lam] = q
    best = min(pertes, key=pertes.get)
    return best, pertes, preds[best]


def wilson(k: float, n: float, z: float = 1.96) -> float:
    if n <= 0:
        return 0.0
    p = k / n
    return (p + z * z / (2 * n) - z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / (1 + z * z / n)
