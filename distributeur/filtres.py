"""Filtres de l'étoile en or (Patrick, 02/01/2027) : chaque marché du tableau a SON filtre, appris sur les anciennes saisons (`filtres.json`) ; aucune règle
commune. Le plus de 1,5 buts de Catégories reçoit l'étoile directement. Un filtre ne s'applique qu'au moteur autorisé pour ce marché. Les mesures des deux
équipes sont celles du moteur Opportunités (`moteur_opportunites.regle.mesures`, lecture seule) : matchs joués avant le match, cotes BetPawa sans marge.
Étude : docs/DISTRIBUTEUR.md, « Étoiles par marché »."""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from moteur_opportunites import regle as OP

FICHIER = Path(__file__).resolve().parent / "filtres.json"


def charger(chemin: Path = FICHIER) -> dict[str, Any]:
    return {**json.loads(chemin.read_text(encoding="utf-8")), "mesures": OP.charger()}


def note(F: dict[str, Any], marche: str, f: dict[str, float]) -> float:
    """Chance du pari d'après les cotes du match, propre à chaque marché : logistique sur les produits (degré 3) des quatre chances sans marge."""
    lg = lambda p: math.log(p / (1 - p)); N = F["notes"][marche]
    v = [(x - c) / e for x, c, e in zip((lg(f["p1"]), lg(f["p2"]), lg(min(max(f["pN"], 0.02), 0.6)), lg(f["po"])), N["centre"], N["echelle"])]
    z = N["constante"]
    for p, c, e, w in zip(F["puissances"], N["centre_produits"], N["echelle_produits"], N["poids"]):
        z += w * (math.prod(x ** k for x, k in zip(v, p)) - c) / e
    return 1 / (1 + math.exp(-max(-30.0, min(30.0, z))))


def passe(F: dict[str, Any], source: str, marche: str, cote: float | None, f: dict[str, float] | None) -> bool:
    """Le pari passe-t-il le filtre de son marché ? `f` = mesures du match, None si une donnée manque (alors pas d'étoile)."""
    M = F["marches"].get(marche)
    if M is None or M["source"] != source:
        return False
    if M.get("directe"):
        return True
    if f is None or cote is None or cote < M["cote_min"] - 1e-9:
        return False
    return all((v <= k) if sens == "<=" else (v > k) for nom, sens, k in M["conditions"] for v in [note(F, marche, f) if nom == "note" else f[nom]])


def ordre(F: dict[str, Any], marche: str) -> tuple[int, float]:
    """Ordre des étoiles d'un jour : le plus de 1,5 buts de Catégories, puis le marché dont le filtre a le mieux réussi au test."""
    M = F["marches"][marche]
    return (0, 0.0) if M.get("directe") else (1, -M["test"][0] / M["test"][1])


def evaluateur(archive: dict[str, dict[str, Any]], F: dict[str, Any]):
    """-> fonction (match, pari) -> bool ; les mesures d'un match sont calculées une seule fois."""
    C = OP.championnats(archive); vus: dict[str, Any] = {}

    def juge(x: dict[str, Any], c: dict[str, Any]) -> bool:
        k = str(x["match_id"])
        if k not in vus:
            vus[k] = OP.mesures(x, C, F["mesures"])[0]
        return passe(F, c["source"], c["marche"], c["cote"], vus[k])
    return juge
