# -*- coding: utf-8 -*-
"""Candidats : un pronostic d'UN moteur sur UN match (table commune à tous les moteurs), puis regroupement par pari réellement identique.

Table des candidats (une ligne par moteur et par pari) :
    match, jour, saison, competition, moteur, marche (nom d'origine), sig (signature des scores gagnants), cote, avis, gagne
`avis` : « TIENT », « RESERVE » ou « CONTRE » pour Analyse Verdict (CONTRE = « ne tient pas » : un avis, jamais un pronostic),
« propose » pour les autres moteurs.

Table des pronostics (une ligne par match et par signature) : les moteurs qui proposent ce même pari, la meilleure cote parmi les marchés
équivalents, le nombre de moteurs d'accord, le nombre de moteurs qui proposent sur le même match un pari incompatible (aucun score commun),
l'avis contraire de Verdict. Un désaccord n'élimine rien : c'est une donnée parmi d'autres pour le modèle."""
from __future__ import annotations

from collections import defaultdict

import numpy as np
import pandas as pd

from . import marches as M

MOTEURS = ["Sigma", "Élites", "Verdict", "Catégories", "Best sélection", "Omega", "Sigma Europe"]
COLONNES = ["match", "jour", "saison", "competition", "moteur", "marche", "sig", "cote", "avis", "gagne"]
TRACES = ["gele_le", "coup_d_envoi_utc", "cote_prise_le", "empreinte", "source", "versions"]   # gardées si présentes (journaux réels)
COTE_MIN = 1.26                      # cote BetPawa minimale d'un pari jouable (contrainte de Patrick)


def saison_de(jour: str) -> int:
    """Saison européenne : 2025 = 2025-26 (de juillet à juin)."""
    return int(jour[:4]) - (1 if jour[5:7] < "07" else 0)


def table(lignes: list[dict] | pd.DataFrame) -> pd.DataFrame:
    """Normalise une liste de candidats : signature, saison, cote jouable. Les marchés inconnus sont écartés (comptés dans attrs)."""
    C = pd.DataFrame(lignes).copy()
    if C.empty:
        return pd.DataFrame(columns=COLONNES)
    if "sig" not in C or C["sig"].isna().any():
        C["sig"] = C["marche"].map(M.sig_de)
    inconnus = int(C["sig"].isna().sum())
    C = C[C["sig"].notna()].copy()
    C["sig"] = C["sig"].astype(object)
    if "saison" not in C:
        C["saison"] = C["jour"].map(saison_de)
    for c in ("competition", "gagne"):
        if c not in C:
            C[c] = None
    C["cote"] = pd.to_numeric(C["cote"], errors="coerce")
    C = C[C["cote"].notna() & (C["cote"] > 1)].copy()
    C.attrs["marches_inconnus"] = inconnus
    return C[COLONNES + [c for c in TRACES if c in C]].reset_index(drop=True)


CODES = {("Sigma", "propose"): 1, ("Élites", "propose"): 2, ("Verdict", "TIENT"): 4, ("Verdict", "RESERVE"): 8, ("Catégories", "propose"): 16,
         ("Best sélection", "propose"): 32, ("Omega", "propose"): 64, ("Sigma Europe", "propose"): 128}
BIT_MOTEUR = {mo: 1 << k for k, mo in enumerate(MOTEURS)}


def _bits_en_moteurs(b: int) -> list[str]:
    return [mo for mo in MOTEURS if b & BIT_MOTEUR[mo]]


def regrouper(C: pd.DataFrame, calibres: list[str] | None = None) -> pd.DataFrame:
    """Candidats -> pronostics (match, signature). Seuls les paris jouables (cote >= 1,26) sont des pronostics ;
    les avis CONTRE de Verdict et les paris non jouables restent comptés comme avis sur le match.

    `calibres` : moteurs dont le modèle connaît l'historique (None = tous). Les autres sont NEUTRALISÉS : ils n'entrent ni dans le code
    des moteurs, ni dans l'accord, ni dans les désaccords, ni dans la meilleure cote. Un pari proposé uniquement par eux est gardé pour
    l'affichage, avec `eligible` = False (jamais retenu) ; la colonne `non_calibres` nomme ces moteurs sur chaque pronostic."""
    if calibres is not None:
        nc = C[~C.moteur.isin(calibres)]
        P = _regrouper(C[C.moteur.isin(calibres)])
        P = P.assign(eligible=True) if len(P) else P
        J = nc[(nc.avis != "CONTRE") & (nc.cote >= COTE_MIN - 1e-9)]
        if J.empty:
            return P.assign(non_calibres="") if len(P) else P
        N = J.groupby(["match", "sig"], sort=False).agg(non_calibres=("moteur", lambda v: "+".join(sorted(set(v)))), cote_nc=("cote", "max"),
                                                       jour=("jour", "first"), saison=("saison", "first"), competition=("competition", "first"),
                                                       marche=("marche", "first"), gagne=("gagne", "first")).reset_index()
        if len(P):
            P = P.merge(N[["match", "sig", "non_calibres"]], on=["match", "sig"], how="left")
            P["non_calibres"] = P.non_calibres.fillna("")
            N = N.merge(P[["match", "sig"]].assign(_deja=True), on=["match", "sig"], how="left")
            N = N[N._deja.isna()].drop(columns="_deja")
        contre = C[(C.avis == "CONTRE") & C.moteur.isin(calibres)][["match", "sig"]].drop_duplicates().assign(contre_verdict=True)
        N = N.merge(contre, on=["match", "sig"], how="left")
        N = N.assign(contre_verdict=N.contre_verdict.fillna(False).astype(bool), cote=N.cote_nc, code=0, bm=0, n_moteurs=0, moteurs="",
                     bm_opposes=0, n_opposes=0, eligible=False,
                     canon=[M.canonique(s, m) for s, m in zip(N.sig, N.marche)],
                     gagne=N.gagne.map(lambda g: None if g is None or (isinstance(g, float) and np.isnan(g)) else bool(g)))
        N = N.drop(columns=["cote_nc", "marche"])
        return pd.concat([P, N], ignore_index=True) if len(P) else N.reset_index(drop=True)
    return _regrouper(C)


def _regrouper(C: pd.DataFrame) -> pd.DataFrame:
    if C.empty:
        return pd.DataFrame()
    C = C.copy()
    C["code"] = [CODES.get((mo, "propose" if a not in ("TIENT", "RESERVE") else a), 0) for mo, a in zip(C.moteur, C.avis)]
    C["bm"] = C.moteur.map(BIT_MOTEUR).fillna(0).astype(int)
    contre = C[C.avis == "CONTRE"][["match", "sig"]].drop_duplicates().assign(contre_verdict=True)
    prop = C[C.avis != "CONTRE"]
    J = prop[prop.cote >= COTE_MIN - 1e-9]
    if J.empty:
        return pd.DataFrame()
    u = J.drop_duplicates(["match", "sig", "code"])
    G = u.groupby(["match", "sig"], sort=False).agg(code=("code", "sum")).reset_index()
    B = J.drop_duplicates(["match", "sig", "bm"]).groupby(["match", "sig"], sort=False).bm.sum().rename("bm").reset_index()
    F = J.groupby(["match", "sig"], sort=False).agg(jour=("jour", "first"), saison=("saison", "first"), competition=("competition", "first"),
                                                    marche=("marche", "first"), cote=("cote", "max"), gagne=("gagne", "first")).reset_index()
    P = F.merge(G, on=["match", "sig"]).merge(B, on=["match", "sig"]).merge(contre, on=["match", "sig"], how="left")
    P["contre_verdict"] = P.contre_verdict.fillna(False).astype(bool)
    P["n_moteurs"] = P.bm.map(lambda b: bin(int(b)).count("1"))
    P["moteurs"] = P.bm.map(lambda b: "+".join(_bits_en_moteurs(int(b))))
    P["canon"] = [M.canonique(s, m) for s, m in zip(P.sig, P.marche)]
    # désaccords : moteurs qui proposent sur le même match (toute cote) un pari sans aucun score commun avec celui-ci
    Q = prop[["match", "sig", "bm"]].drop_duplicates()
    X = P[["match", "sig", "bm"]].reset_index().merge(Q, on="match", suffixes=("", "_o"))
    X = X[(X.bm & X.bm_o) == 0]
    X = X[np.array([(a & b) == 0 for a, b in zip(X.sig.values, X.sig_o.values)], dtype=bool)] if len(X) else X
    opp = X.drop_duplicates(["index", "bm_o"]).groupby("index").bm_o.agg(lambda v: int(np.bitwise_or.reduce(v.values.astype(np.int64))))
    P["bm_opposes"] = opp.reindex(P.index).fillna(0).astype(int).values
    P["n_opposes"] = P.bm_opposes.map(lambda b: bin(int(b)).count("1"))
    P["gagne"] = P.gagne.map(lambda g: None if g is None or (isinstance(g, float) and np.isnan(g)) else bool(g))
    return P.drop(columns=["marche"])


def regler(P: pd.DataFrame, scores: dict[str, tuple[int, int]]) -> pd.DataFrame:
    """Résultat de chaque pronostic d'après le score réel (h, a) ; sans score, gagne reste vide."""
    P = P.copy()
    P["gagne"] = [None if m not in scores else M.gagne_sig(int(s), *scores[m]) for m, s in zip(P.match, P.sig)]
    return P


def presence(P: pd.DataFrame) -> dict[str, np.ndarray]:
    """Présence de chaque moteur (Verdict séparé en TIENT et RÉSERVE) dans chaque pronostic."""
    return {("Verdict TIENT" if k == ("Verdict", "TIENT") else "Verdict RÉSERVE" if k == ("Verdict", "RESERVE") else k[0]): (P.code.values & c) > 0
            for k, c in CODES.items()}
