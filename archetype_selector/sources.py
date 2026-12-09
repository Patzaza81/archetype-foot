# -*- coding: utf-8 -*-
"""Lecture des sorties RÉELLES des moteurs (fichiers du dépôt, aucun moteur n'est appelé ni modifié).

- journaux gelés des moteurs : évaluation sur le réel. Chaque entrée doit porter son heure de gel (`gele_le`) et l'heure du coup
  d'envoi (`coup_d_envoi_utc`) ; une entrée non horodatée ou gelée au coup d'envoi ou après est REJETÉE (motif compté).
  Les journaux à chaîne d'empreintes (Analyse Verdict) sont vérifiés : après une rupture, plus rien n'est accepté.
  Chaque candidat garde l'empreinte de la version gelée dont il vient (celle du journal, sinon le SHA-256 de la ligne brute).
- sorties du jour (pronostics.json de chaque moteur, page d'Analyse Verdict, Best sélection recalculée) : classement quotidien.
- flux `data/archive_test` : scores réels, championnat, équipes, cotes BetPawa de tous les marchés avec l'heure de leur relevé."""
from __future__ import annotations

import datetime as dt
import glob
import gzip
import hashlib
import json
import os

from . import best as BEST
from . import marches as M

RACINE = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
AVIS_VERDICT = {"TIENT": "TIENT", "TIENT AVEC RÉSERVE": "RESERVE", "NE TIENT PAS": "CONTRE"}
MOTEURS_JOURNAL = (("Sigma", "sigma"), ("Élites", "elites"), ("Sigma Europe", "sigma_europe"), ("Omega", "omega"))


# ---------------------------------------------------------------- horodatage et empreintes
def instant(s) -> dt.datetime | None:
    if not s or not isinstance(s, str):
        return None
    try:
        d = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    except ValueError:
        return None
    return d if d.tzinfo else d.replace(tzinfo=dt.timezone.utc)


def controle_horodatage(gele_le, coup_d_envoi) -> str | None:
    """Motif de rejet, ou None si l'entrée a été gelée avant le coup d'envoi."""
    g, k = instant(gele_le), instant(coup_d_envoi)
    if g is None:
        return "sans heure de gel"
    if k is None:
        return "sans heure de coup d'envoi"
    if g >= k:
        return "gelée au coup d'envoi ou après"
    return None


def sha256(texte: str) -> str:
    return hashlib.sha256(texte.encode("utf-8")).hexdigest()


def empreinte_chainee(prec: str, corps: dict) -> str:
    """Même calcul que les journaux gelés d'ARCHETYPE (verif_pronostic._empreinte)."""
    return sha256(prec + json.dumps(corps, ensure_ascii=False, sort_keys=True, separators=(",", ":")))


def _lignes(chemin: str) -> list[tuple[int, str, dict]]:
    if not os.path.exists(chemin):
        return []
    out = []
    with open(chemin, encoding="utf-8") as f:
        for i, l in enumerate(f, 1):
            if l.strip():
                out.append((i, l.strip(), json.loads(l)))
    return out


def rupture_chaine(lignes: list[tuple[int, str, dict]]) -> int | None:
    """Numéro de la première ligne dont l'empreinte ne suit pas la précédente (journal altéré), sinon None."""
    prec = ""
    for i, _, r in lignes:
        e = r.get("empreinte")
        if e != empreinte_chainee(prec, {k: v for k, v in r.items() if k != "empreinte"}):
            return i
        prec = e
    return None


# ---------------------------------------------------------------- flux
def flux(dossier: str | None = None) -> dict[str, dict]:
    """match_id -> {jour, competition, domicile, exterieur, coup_d_envoi_utc, score (h, a) ou None, cotes, cotes_prises_le}.
    Le dernier fichier qui porte le match l'emporte ; les cotes gardent l'heure du relevé qui les a fournies."""
    out: dict[str, dict] = {}
    for f in sorted(glob.glob(os.path.join(dossier or os.path.join(RACINE, "data", "archive_test"), "*.json.gz"))):
        for x in json.load(gzip.open(f)).values():
            s = x.get("score") or {}
            sc = (int(s["buts_dom"]), int(s["buts_ext"])) if s.get("buts_dom") is not None and s.get("buts_ext") is not None else None
            prec = out.get(x["match_id"], {})
            cotes = x.get("cotes_betpawa")
            out[x["match_id"]] = {"jour": x.get("date"), "competition": x.get("competition"), "domicile": x.get("domicile"), "exterieur": x.get("exterieur"),
                                  "coup_d_envoi_utc": x.get("coup_d_envoi_utc") or prec.get("coup_d_envoi_utc"), "score": sc or prec.get("score"),
                                  "cotes": cotes or prec.get("cotes") or {},
                                  "cotes_prises_le": ((x.get("run") or {}).get("pris_le") if cotes else prec.get("cotes_prises_le")),
                                  "cotes_fichier": (f"data/archive_test/{os.path.basename(f)}" if cotes else prec.get("cotes_fichier"))}
    return out


def cotes_equivalentes(cotes: dict, sig: int) -> list[tuple[str, float]]:
    """Tous les marchés BetPawa qui gagnent exactement sur les mêmes scores, avec leur cote."""
    out = []
    for k, issues in (cotes or {}).items():
        if not isinstance(issues, dict):
            continue
        for i, c in issues.items():
            try:
                c = float(c)
            except (TypeError, ValueError):
                continue
            if c > 1 and M.sig_de(f"{k}|{i}") == sig:
                out.append((f"{k}|{i}", c))
    return out


def meilleure_cote(cotes: dict, sig: int) -> float | None:
    L = cotes_equivalentes(cotes, sig)
    return max(c for _, c in L) if L else None


# ---------------------------------------------------------------- journaux gelés (évaluation sur le réel)
def _cand(F, mid, moteur, marche, cote, avis, gele_le, ko, empreinte, source, cote_prise_le=None) -> dict:
    x = F.get(mid) or {}
    sc = x.get("score"); sig = M.sig_de(marche) if marche else None
    return {"match": mid, "jour": x.get("jour"), "competition": x.get("competition"), "moteur": moteur, "marche": marche,
            "cote": None if cote is None else float(cote), "avis": avis, "gele_le": gele_le, "coup_d_envoi_utc": ko, "cote_prise_le": cote_prise_le,
            "empreinte": empreinte, "source": source, "gagne": None if sc is None or sig is None else M.gagne_sig(sig, *sc)}


def journaux(F: dict, racine: str | None = None) -> tuple[list[dict], list[dict]]:
    """-> (candidats valables, rejets). Une entrée est rejetée si elle n'est pas horodatée, si elle a été gelée au coup d'envoi ou après,
    si elle suit une rupture de la chaîne d'empreintes, ou si le match est absent du flux. Plusieurs versions gelées du même pari :
    la dernière gelée avant le coup d'envoi est gardée, avec le nombre de versions."""
    D = os.path.join(racine or RACINE, "data"); L, R = [], []

    def ajoute(c, raw_ok=True):
        motif = controle_horodatage(c["gele_le"], c["coup_d_envoi_utc"])
        if motif is None and not raw_ok:
            motif = "après une rupture de la chaîne d'empreintes"
        if motif is None and not c["jour"]:
            motif = "match absent du flux"
        if motif is None and (c["marche"] is None or c["cote"] is None):
            motif = "marché ou cote absent"
        (R if motif else L).append({**c, "motif": motif} if motif else c)

    for fichier, moteur in (("journal.jsonl", "Verdict"), ("journal_selections.jsonl", "Catégories")):
        chemin = os.path.join(D, "verif_pronostics", fichier); lignes = _lignes(chemin); rup = rupture_chaine(lignes)
        for i, raw, r in lignes:
            ok = rup is None or i < rup; src = f"data/verif_pronostics/{fichier}:{i}"
            if moteur == "Verdict":
                ajoute(_cand(F, r.get("match_id"), "Verdict", r.get("marche"), r.get("cote"), AVIS_VERDICT.get(r.get("verdict"), "CONTRE"),
                             r.get("gele_le"), r.get("coup_d_envoi_utc"), r.get("empreinte"), src), ok)
            elif r.get("selection") == "categories":
                for p in r.get("paris") or []:
                    ajoute(_cand(F, r.get("match_id"), "Catégories", p.get("marche"), p.get("cote"), "propose", r.get("gele_le"),
                                 r.get("coup_d_envoi_utc"), r.get("empreinte"), src), ok)
    for moteur, dossier in MOTEURS_JOURNAL:
        for i, raw, r in _lignes(os.path.join(D, dossier, "journal.jsonl")):
            fi = r.get("fiche") or {}
            if r.get("type") != "pronostic":
                continue
            src, emp = f"data/{dossier}/journal.jsonl:{i}", sha256(raw)
            if moteur == "Omega":
                pr = fi.get("principal")
                if pr:
                    ajoute(_cand(F, r.get("match_id"), moteur, "|".join(pr["cle"]), pr.get("cote"), "propose", r.get("gele_le"),
                                 fi.get("coup_d_envoi_utc"), emp, src))
            elif fi.get("statut") == "retenu":
                ajoute(_cand(F, r.get("match_id"), moteur, r.get("marche") or fi.get("marche"), fi.get("cote"), "propose", r.get("gele_le"),
                             fi.get("coup_d_envoi_utc"), emp, src, fi.get("cotes_prises_le")))
    return _derniers(L), R


def _derniers(L: list[dict]) -> list[dict]:
    d: dict = {}
    for r in sorted(L, key=lambda r: instant(r["gele_le"])):
        k = (r["match"], r["moteur"], r["marche"])
        d[k] = {**r, "versions": d.get(k, {}).get("versions", 0) + 1}
    return list(d.values())


# ---------------------------------------------------------------- sorties du jour (classement quotidien)
def _lire(chemin):
    try:
        return json.load(open(chemin, encoding="utf-8"))
    except (OSError, ValueError):
        return None


def du_jour(F: dict, jour: str, maintenant: dt.datetime, racine: str | None = None) -> tuple[list[dict], dict, list[str]]:
    """Candidats des matchs du jour pas encore commencés, lus dans les sorties actuelles des moteurs.
    -> (candidats, état de chaque source : présente avec n pronostics, ou absente avec le motif, matchs du jour écartés car déjà commencés)."""
    D = os.path.join(racine or RACINE, "data"); L, etat, commences = [], {}, set()

    def cand(fi, moteur, marche, cote, avis, genere_le, empreinte, source, cote_prise_le=None):
        mid = fi.get("match_id"); x = F.get(mid) or {}
        ko = fi.get("coup_d_envoi_utc") or x.get("coup_d_envoi_utc")
        c = {"match": mid, "jour": x.get("jour") or fi.get("jour") or fi.get("date"), "competition": x.get("competition") or fi.get("competition"),
             "domicile": x.get("domicile") or fi.get("domicile"), "exterieur": x.get("exterieur") or fi.get("exterieur"), "moteur": moteur,
             "marche": marche, "cote": None if cote is None else float(cote), "avis": avis, "gele_le": genere_le, "coup_d_envoi_utc": ko,
             "cote_prise_le": cote_prise_le or genere_le, "empreinte": empreinte, "source": source, "gagne": None}
        k = instant(ko)
        if c["jour"] != jour or not marche or c["cote"] is None or k is None:
            return 0
        if k <= maintenant:
            commences.add(mid); return 0
        L.append(c); return 1

    for moteur, dossier in (("Sigma", "sigma"), ("Sigma Europe", "sigma_europe"), ("Élites", "elites"), ("Omega", "omega")):
        chemin = os.path.join(D, dossier, "pronostics.json"); d = _lire(chemin); n = 0
        if d is None:
            etat[moteur] = {"statut": "absent", "motif": f"fichier illisible ou manquant : data/{dossier}/pronostics.json"}; continue
        for fi in d.get("a_venir") or []:
            emp = sha256(json.dumps(fi, ensure_ascii=False, sort_keys=True)); src = f"data/{dossier}/pronostics.json"
            if moteur == "Omega":
                pr = fi.get("principal")
                if pr:
                    n += cand(fi, moteur, "|".join(pr["cle"]), pr.get("cote"), "propose", d.get("genere_le"), emp, src)
            elif fi.get("statut") == "retenu" and fi.get("marche"):
                n += cand(fi, moteur, fi["marche"], fi.get("cote"), "propose", d.get("genere_le"), emp, src, fi.get("cotes_prises_le"))
        etat[moteur] = {"statut": "présent" if n else "absent", "pronostics": n, "genere_le": d.get("genere_le"),
                        **({} if n else {"motif": "aucun pronostic pour ce jour sur un match pas encore commencé"})}
    page = _lire(os.path.join(D, "verif_pronostics", "page_verif.json"))
    if page is None:
        for e in ("Verdict", "Catégories", "Best sélection"):
            etat[e] = {"statut": "absent", "motif": "page d'Analyse Verdict illisible ou manquante"}
    else:
        nv = nc = 0; src = "data/verif_pronostics/page_verif.json"
        for m in page.get("matchs") or []:
            emp = sha256(json.dumps(m.get("paris"), ensure_ascii=False, sort_keys=True))
            for famille in (m.get("paris") or {}).values():
                for p in famille or []:
                    nv += cand(m, "Verdict", p.get("marche"), p.get("cote"), AVIS_VERDICT.get(p.get("verdict"), "CONTRE"), page.get("genere_le"), emp, src)
            for p in (m.get("categories") or {}).get("paris") or []:
                nc += cand(m, "Catégories", p.get("marche"), p.get("cote"), "propose", page.get("genere_le"),
                           sha256(json.dumps(p, ensure_ascii=False, sort_keys=True)), src)
        B = BEST.calculer(page); nb = 0; par_id = {m.get("match_id"): m for m in page.get("matchs") or []}
        for mid, b in B.items():
            nb += cand(par_id[mid], "Best sélection", b["pari"].get("marche"), b["pari"].get("cote"), "propose", page.get("genere_le"),
                       sha256(json.dumps(b["pari"], ensure_ascii=False, sort_keys=True)), src + " (Best sélection recalculée)")
        for e, n, motif in (("Verdict", nv, "aucun pari jugé pour ce jour"), ("Catégories", nc, "aucun pari de Catégories pour ce jour"),
                            ("Best sélection", nb, "aucun pari de Catégories valable pour Best sélection ce jour")):
            etat[e] = {"statut": "présent" if n else "absent", "pronostics": n, "genere_le": page.get("genere_le"), **({} if n else {"motif": motif})}
    return _derniers([c for c in L if c["gele_le"]]), etat, sorted(commences)
