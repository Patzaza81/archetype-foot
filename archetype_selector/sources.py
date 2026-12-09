# -*- coding: utf-8 -*-
"""Lecture des sorties RÉELLES des moteurs (fichiers du dépôt, aucun moteur n'est appelé ni modifié).

- journaux gelés (pronostics enregistrés avant le coup d'envoi, vraies cotes BetPawa) : pour l'évaluation sur le réel ;
- pronostics du jour (pronostics.json de chaque moteur, page d'Analyse Verdict) : pour le classement quotidien ;
- flux quotidien `data/archive_test` : scores réels, championnat, équipes, cotes BetPawa de tous les marchés."""
from __future__ import annotations

import glob
import gzip
import json
import os
from typing import Iterable

from . import marches as M

RACINE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
AVIS_VERDICT = {"TIENT": "TIENT", "TIENT AVEC RÉSERVE": "RESERVE", "NE TIENT PAS": "CONTRE"}


def _jsonl(chemin: str) -> Iterable[dict]:
    if not os.path.exists(chemin):
        return []
    with open(chemin, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def flux(dossier: str | None = None) -> dict[str, dict]:
    """match_id -> {jour, competition, domicile, exterieur, score (h, a) ou None, cotes}. Le dernier fichier qui porte le match l'emporte."""
    out: dict[str, dict] = {}
    for f in sorted(glob.glob(os.path.join(dossier or os.path.join(RACINE, "data", "archive_test"), "*.json.gz"))):
        for x in json.load(gzip.open(f)).values():
            s = x.get("score") or {}
            sc = (int(s["buts_dom"]), int(s["buts_ext"])) if s.get("buts_dom") is not None and s.get("buts_ext") is not None else None
            prec = out.get(x["match_id"], {})
            out[x["match_id"]] = {"jour": x.get("date"), "competition": x.get("competition"), "domicile": x.get("domicile"), "exterieur": x.get("exterieur"),
                                  "coup_d_envoi_utc": x.get("coup_d_envoi_utc"), "score": sc or prec.get("score"), "cotes": x.get("cotes_betpawa") or prec.get("cotes") or {}}
    return out


def meilleure_cote(cotes: dict, sig: int) -> float | None:
    """La meilleure cote BetPawa parmi tous les marchés qui gagnent exactement sur les mêmes scores (normalisation)."""
    best = None
    for k, issues in (cotes or {}).items():
        if not isinstance(issues, dict):
            continue
        for i, c in issues.items():
            try:
                c = float(c)
            except (TypeError, ValueError):
                continue
            if M.sig_de(f"{k}|{i}") == sig and (best is None or c > best):
                best = c
    return best


def _ligne(mid: str, F: dict, moteur: str, marche: str, cote, avis: str = "propose") -> dict | None:
    x = F.get(mid)
    if x is None or not x.get("jour") or cote is None:
        return None
    sc = x.get("score")
    sig = M.sig_de(marche)
    return {"match": mid, "jour": x["jour"], "competition": x.get("competition"), "moteur": moteur, "marche": marche, "cote": float(cote),
            "avis": avis, "gagne": None if sc is None or sig is None else M.gagne_sig(sig, *sc)}


def _derniers(L: list[dict]) -> list[dict]:
    """Un même pari gelé plusieurs fois : on garde la dernière version gelée (la plus proche du coup d'envoi)."""
    d = {}
    for r in L:
        if r:
            d[(r["match"], r["moteur"], r["marche"])] = r
    return list(d.values())


def journaux(F: dict, racine: str | None = None) -> list[dict]:
    """Candidats des journaux gelés de tous les moteurs qui en tiennent un."""
    D = os.path.join(racine or RACINE, "data"); L = []
    for r in _jsonl(os.path.join(D, "verif_pronostics", "journal.jsonl")):
        L.append(_ligne(r["match_id"], F, "Verdict", r["marche"], r.get("cote"), AVIS_VERDICT.get(r.get("verdict"), "CONTRE")))
    for r in _jsonl(os.path.join(D, "verif_pronostics", "journal_selections.jsonl")):
        if r.get("selection") == "categories":
            L += [_ligne(r["match_id"], F, "Catégories", p["marche"], p.get("cote")) for p in r.get("paris") or []]
    for moteur, dossier in (("Sigma", "sigma"), ("Élites", "elites"), ("Sigma Europe", "sigma_europe")):
        for r in _jsonl(os.path.join(D, dossier, "journal.jsonl")):
            fi = r.get("fiche") or {}
            if r.get("type") == "pronostic" and fi.get("statut") == "retenu":
                L.append(_ligne(r["match_id"], F, moteur, r.get("marche") or fi.get("marche"), fi.get("cote")))
    for r in _jsonl(os.path.join(D, "omega", "journal.jsonl")):
        pr = (r.get("fiche") or {}).get("principal")
        if r.get("type") == "pronostic" and pr:
            L.append(_ligne(r["match_id"], F, "Omega", "|".join(pr["cle"]), pr.get("cote")))
    return _derniers(L)


def du_jour(F: dict, jour: str, racine: str | None = None) -> list[dict]:
    """Candidats du jour lus dans les sorties actuelles des moteurs (aucun résultat)."""
    D = os.path.join(racine or RACINE, "data"); L = []

    def lire(chemin):
        try:
            return json.load(open(chemin, encoding="utf-8"))
        except (OSError, ValueError):
            return {}

    for moteur, dossier in (("Sigma", "sigma"), ("Sigma Europe", "sigma_europe"), ("Élites", "elites"), ("Omega", "omega")):
        d = lire(os.path.join(D, dossier, "pronostics.json"))
        for fi in d.get("a_venir") or []:
            mid = fi.get("match_id")
            if moteur == "Omega":
                pr = fi.get("principal")
                if pr:
                    L.append(_ligne(mid, F, moteur, "|".join(pr["cle"]), pr.get("cote")))
            elif fi.get("statut") == "retenu" and fi.get("marche"):
                L.append(_ligne(mid, F, moteur, fi["marche"], fi.get("cote")))
    page = lire(os.path.join(D, "verif_pronostics", "page_verif.json"))
    for m in page.get("matchs") or []:
        mid = m.get("match_id")
        for famille in (m.get("paris") or {}).values():
            for p in famille or []:
                L.append(_ligne(mid, F, "Verdict", p.get("marche"), p.get("cote"), AVIS_VERDICT.get(p.get("verdict"), "CONTRE")))
        for p in (m.get("categories") or {}).get("paris") or []:
            L.append(_ligne(mid, F, "Catégories", p.get("marche"), p.get("cote")))
    return [r for r in _derniers(L) if r["jour"] == jour]
