"""Lecture des pronostics GELÉS de chaque moteur et onglet d'ARCHETYPE Foot (Patrick, 20/12/2026), en lecture seule.

Pour chaque moteur, la règle de son journal : la DERNIÈRE décision écrite avant le coup d'envoi compte (un pari retiré ou remplacé avant
le match n'est plus son pari). Sortie commune : une liste de dict {source, match_id, coup_d_envoi_utc, gele_le, marche (code commun), cote}.
Rien n'est écrit, aucun moteur n'est modifié. Un journal absent ou illisible est ignoré (la page continue avec les autres)."""
from __future__ import annotations

import glob
import json
import os
from datetime import datetime, timezone
from typing import Any, Iterable

from . import marches as MK

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(RACINE, "data")

# onglets d'Analyse Verdict gelés dans journal_selections.jsonl ; « top20 » est supprimé depuis le 18/12/2026 (Patrick)
SELECTIONS_VERDICT = {"categories": "Analyse Verdict – onglet Catégories", "regles": "Analyse Verdict – onglet Règles",
                      "etude": "Analyse Verdict – onglet Étude", "plus15": "Analyse Verdict – onglet +1,5 buts",
                      "regle_buts": "Analyse Verdict – règle +1,5 buts", "plus25": "Analyse Verdict – onglet +2,5 buts",
                      "moins35": "Analyse Verdict – onglet −3,5 buts"}
VERDICTS = {"TIENT": "Analyse Verdict – verdict TIENT", "TIENT AVEC RÉSERVE": "Analyse Verdict – verdict TIENT AVEC RÉSERVE"}
PAT = {"buts": "Pat sélection – Buts", "points": "Pat sélection – Buts + points", "robustes": "Pat sélection – Robustes",
       "classement": "Pat sélection – Classement"}


def _t(x: Any) -> datetime | None:
    try:
        d = datetime.fromisoformat(str(x).replace("Z", "+00:00"))
    except Exception:                                              # noqa: BLE001
        return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def _lignes(*motifs: str) -> list[dict[str, Any]]:
    out = []
    for motif in motifs:
        for f in sorted(glob.glob(os.path.join(DATA, motif))):
            try:
                with open(f, encoding="utf-8") as fh:
                    out += [json.loads(l) for l in fh if l.strip()]
            except (OSError, ValueError) as err:
                print(f"pronostics des moteurs : {f} illisible ({err})")
    return out


def _derniers(items: Iterable[tuple[Any, str, str, Any]]) -> dict[Any, tuple[str, Any]]:
    """items = (clé, gele_le, coup d'envoi, contenu) -> pour chaque clé, le dernier contenu gelé AVANT le coup d'envoi."""
    out: dict[Any, tuple[datetime, str, Any]] = {}
    for cle, gele, ko, contenu in items:
        g, k = _t(gele), _t(ko)
        if g is None or k is None or g >= k:
            continue
        if cle not in out or g >= out[cle][0]:
            out[cle] = (g, ko, contenu)
    return {c: (ko, contenu, g.isoformat(timespec="seconds")) for c, (g, ko, contenu) in out.items()}


def _pari(source: str, mid: str, ko: str, gele: str, code: Any, cote: Any) -> dict[str, Any] | None:
    m = MK.canon(code)
    if m is None:
        return None
    try:
        c = float(cote) if cote is not None else None
    except (TypeError, ValueError):
        c = None
    return {"source": source, "match_id": str(mid), "coup_d_envoi_utc": ko, "gele_le": gele, "marche": m, "cote": c}


def _fiches(source_de: Any, motifs: tuple[str, ...]) -> list[dict[str, Any]]:
    """Journaux « une fiche par match » (Sigma, Sigma Europe, Trident, Pat sélection) : la dernière fiche avant le coup d'envoi décide."""
    L = [l for l in _lignes(*motifs) if l.get("type") == "pronostic" and isinstance(l.get("fiche"), dict)]
    out = []
    for mid, (ko, f, gele) in _derniers((l["match_id"], l["gele_le"], l["fiche"].get("coup_d_envoi_utc"), l["fiche"]) for l in L).items():
        if f.get("statut", "retenu") != "retenu":
            continue
        paris = f.get("paris") if isinstance(f.get("paris"), list) else ([{"marche": f.get("marche"), "cote": f.get("cote")}] if f.get("marche") else [])
        for p in paris:
            q = _pari(source_de(p), mid, ko, gele, p.get("marche"), p.get("cote"))
            if q:
                out.append(q)
    return out


def sigma() -> list[dict[str, Any]]:
    return _fiches(lambda p: "Sigma", ("sigma/journal*.jsonl",)) + _fiches(lambda p: "Sigma Europe", ("sigma_europe/journal*.jsonl",))


def trident() -> list[dict[str, Any]]:
    return _fiches(lambda p: f"Trident – palier {p.get('palier')}", ("trident/journal*.jsonl",))


def pat() -> list[dict[str, Any]]:
    out = []
    for cle, nom in PAT.items():
        out += _fiches(lambda p, nom=nom: nom, (f"pat_selection/{cle}/journal*.jsonl",))
    return out


def elites() -> list[dict[str, Any]]:
    L = [l for l in _lignes("elites/journal*.jsonl") if l.get("type") == "pronostic" and isinstance(l.get("fiche"), dict)]
    out = []
    for (mid, _), (ko, l, gele) in _derniers(((l["match_id"], l.get("marche")), l["gele_le"], l["fiche"].get("coup_d_envoi_utc"), l) for l in L).items():
        f = l["fiche"]
        if f.get("statut", "retenu") != "retenu":
            continue
        q = _pari("Élites", mid, ko, gele, l.get("marche") or f.get("marche"), f.get("cote"))
        if q:
            out.append(q)
    return out


def verdict() -> list[dict[str, Any]]:
    """Tous les paris d'Analyse Verdict, rangés par verdict (TIENT, TIENT AVEC RÉSERVE ; NE TIENT PAS n'est jamais une source)."""
    L = _lignes("verif_pronostics/journal.jsonl")
    out = []
    for (mid, mk), (ko, l, gele) in _derniers(((l.get("match_id"), l.get("marche")), l.get("gele_le"), l.get("coup_d_envoi_utc"), l) for l in L).items():
        if l.get("verdict") in VERDICTS:
            q = _pari(VERDICTS[l["verdict"]], mid, ko, gele, mk, l.get("cote"))
            if q:
                out.append(q)
    return out


def verdict_onglets() -> list[dict[str, Any]]:
    L = [l for l in _lignes("verif_pronostics/journal_selections.jsonl") if l.get("selection") in SELECTIONS_VERDICT]
    out = []
    for (mid, sel), (ko, l, gele) in _derniers(((l.get("match_id"), l["selection"]), l.get("gele_le"), l.get("coup_d_envoi_utc"), l) for l in L).items():
        for p in l.get("paris") or []:
            q = _pari(SELECTIONS_VERDICT[sel], mid, ko, gele, p.get("marche"), p.get("cote"))
            if q:
                out.append(q)
    return out


def best_selection() -> list[dict[str, Any]]:
    L = [l for l in _lignes("verif_pronostics/best_selection/journal*.jsonl") if l.get("type") == "pronostic"]
    out = []
    for (mid, mk), (ko, f, gele) in _derniers(((l["match_id"], l["fiche"].get("marche")), l["gele_le"], l["fiche"].get("coup_d_envoi_utc"), l["fiche"]) for l in L).items():
        q = _pari("Best sélection", mid, ko, gele, mk, f.get("cote"))
        if q:
            out.append(q)
    return out


def selector() -> list[dict[str, Any]]:
    try:
        with open(os.path.join(DATA, "selector", "bilan.json"), encoding="utf-8") as fh:
            P = json.load(fh).get("pronostics") or []
    except (OSError, ValueError):
        return []
    out = []
    for (mid, mk), (ko, p, gele) in _derniers(((p.get("match"), p.get("marche")), p.get("gele_le"), p.get("coup_d_envoi_utc"), p)
                                              for p in P if p.get("retenu")).items():
        q = _pari("Selector", mid, ko, gele, mk, p.get("cote"))
        if q:
            out.append(q)
    return out


def tickets_note() -> list[dict[str, Any]]:
    items = []
    for l in _lignes("tickets_note/journal*.jsonl"):
        for nom, L in (("Tickets de la note", l.get("pronostics") or []), ("Tickets de la note – coriaces", (l.get("coriaces") or {}).get("pronostics") or [])):
            for p in L:
                items.append(((nom, p.get("match_id"), p.get("marche")), l.get("gele_le"), p.get("coup_d_envoi_utc"), p))
    out = []
    for (nom, mid, mk), (ko, p, gele) in _derniers(items).items():
        q = _pari(nom, mid, ko, gele, mk, p.get("cote"))
        if q:
            out.append(q)
    return out


LECTEURS = (sigma, elites, trident, pat, verdict, verdict_onglets, best_selection, selector, tickets_note)


def tous() -> list[dict[str, Any]]:
    out = []
    for lire in LECTEURS:
        try:
            out += lire()
        except Exception as err:                                   # noqa: BLE001  (un moteur illisible n'arrête jamais la page)
            print(f"pronostics des moteurs : {lire.__name__} non lu ({err})")
    return out
