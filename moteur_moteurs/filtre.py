"""Filtre des marchés confirmés (Patrick, 01/01/2027). Lecture seule de la liste de « Pronostics des moteurs », qui ne change pas.

« Un marché peut avoir 70 % sur un moteur et réussir plus souvent qu'un marché à 74 % » : on ne regarde pas le pourcentage affiché, mais la
réussite RÉELLE du marché sur la page. Statut d'un marché, avec les seuls résultats connus à ce moment :
- retenu      : au moins `paris_min` paris réglés et plus de `reussite_min` de réussite sur tout son bilan ;
- observation : moins de `paris_min` paris réglés ;
- ecarte      : les autres. Il continue d'être proposé et compté dans la liste complète : il revient dès que son bilan repasse au-dessus.
Le plus de 1,5 buts de Catégories (`toujours`) est retenu quel que soit son nombre de matchs (décision de Patrick).

Bilan d'un marché = `historique_filtre.jsonl` (reconstitution jour par jour de la page jusqu'au 31/12/2026, `moteur_moteurs.etude`, figée)
puis les paris du journal gelé de la page à partir de `depuis`. Étude et limites : docs/PRONOSTICS_MOTEURS.md."""
from __future__ import annotations

import json
import os
from typing import Any

HISTORIQUE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "historique_filtre.jsonl")
RETENU, OBSERVATION, ECARTE = "retenu", "observation", "ecarte"


def historique(chemin: str = HISTORIQUE) -> list[dict[str, Any]]:
    with open(chemin, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def paris_regles(paris_journal: list[dict[str, Any]], F: dict[str, Any], passe: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """Historique figé, puis paris réglés du journal joués à partir de `depuis` (jamais deux fois le même pari)."""
    passe = historique() if passe is None else passe
    return passe + [p for p in paris_journal if str(p.get("jour") or "") >= F["depuis"] and p.get("gagne") is not None]


def statut(marche: str, gagnes: int, paris: int, F: dict[str, Any]) -> str:
    if marche in F["toujours"]:
        return RETENU
    if paris < F["paris_min"]:
        return OBSERVATION
    return RETENU if gagnes / paris > F["reussite_min"] + 1e-9 else ECARTE


def statuts(regles: list[dict[str, Any]], F: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """marché -> {statut, gagnes, paris, reussite} ; un marché absent du résultat n'a encore aucun pari : en observation (`du_marche`)."""
    B: dict[str, list[int]] = {m: [0, 0] for m in F["toujours"]}
    for p in regles:
        b = B.setdefault(p["marche"], [0, 0]); b[0] += bool(p["gagne"]); b[1] += 1
    return {m: {"statut": statut(m, g, n, F), "gagnes": g, "paris": n, "reussite": round(g / n, 4) if n else None} for m, (g, n) in B.items()}


def du_marche(marche: str, S: dict[str, dict[str, Any]], F: dict[str, Any]) -> dict[str, Any]:
    return dict(S.get(marche) or {"statut": statut(marche, 0, 0, F), "gagnes": 0, "paris": 0, "reussite": None})


def est_retenu(f: dict[str, Any]) -> bool:
    """Fiche dont le pari a été gelé avec un marché retenu."""
    return f.get("statut") == "retenu" and (f.get("filtre") or {}).get("statut") == RETENU
