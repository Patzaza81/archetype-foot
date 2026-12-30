"""Distributeur central : choix du pari de chaque match parmi les spécialistes de `config/distributeur.json`.

Il LIT les pronostics gelés d'Élites, de Sigma, de l'onglet Catégories et de Robustes (`moteur_moteurs.sources`, lecture seule) et ne change
aucun calcul. Un spécialiste = une source sur UN marché. La liste et l'ordre viennent des anciennes saisons (`distributeur.etude`), jamais
des résultats du jour. Pour un match :
1. seuls les paris des spécialistes, à la cote minimale du marché, hors marchés écartés par Patrick ;
2. le pari doit être passé dans la majorité des matchs de CHAQUE équipe à son lieu, 4 matchs au moins (règle de Patrick du 20/12/2026) : la
   raison montrée au parieur ne peut donc jamais contredire le pari ;
3. le spécialiste le mieux classé l'emporte. Un pari trouvé par plusieurs moteurs compte une fois, sans bonus.
Aucun pari admis : le match n'est pas publié."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from moteur_moteurs import marches as MK
from moteur_moteurs import regle as RM

RACINE = Path(__file__).resolve().parent.parent
CONFIG = RACINE / "config" / "distributeur.json"


def charger(chemin: Path = CONFIG) -> dict[str, Any]:
    return json.loads(chemin.read_text(encoding="utf-8"))


def rangs(P: dict[str, Any], suspendus: set[tuple[str, str]] | None = None) -> dict[tuple[str, str], int]:
    """(source, marché) -> rang, sans les spécialistes suspendus."""
    return {(s["source"], s["marche"]): i for i, s in enumerate(P["specialistes"]) if (s["source"], s["marche"]) not in (suspendus or set())}


def exclu(marche: str, P: dict[str, Any]) -> bool:
    return RM.exclu(marche, P)


def candidats(paris: list[dict[str, Any]], P: dict[str, Any], suspendus: set[tuple[str, str]] | None = None) -> dict[str, list[dict[str, Any]]]:
    """Paris des spécialistes par match, du mieux classé au moins bien classé, chaque marché une seule fois."""
    R = rangs(P, suspendus)
    out: dict[str, list[dict[str, Any]]] = {}
    for p in paris:
        k = (p["source"], p["marche"])
        if k not in R or p["cote"] is None or p["cote"] < RM.cote_min_de(P, p["marche"]) - 1e-9 or exclu(p["marche"], P):
            continue
        out.setdefault(str(p["match_id"]), []).append({**p, "rang": R[k]})
    for mid, L in out.items():
        L.sort(key=lambda p: p["rang"])
        vus: set[str] = set()
        out[mid] = [p for p in L if not (p["marche"] in vus or vus.add(p["marche"]))]
    return out


def au_lieu(x: dict[str, Any], marche: str) -> dict[str, dict]:
    return MK.au_meme_lieu(marche, RM.matchs_au_lieu(x, "equipe_dom", True), RM.matchs_au_lieu(x, "equipe_ext", False))


def soutenu(v: dict[str, dict], P: dict[str, Any]) -> bool:
    """Le pari est passé dans plus de la moitié des matchs de chaque équipe à son lieu, avec assez de matchs."""
    return all(v[c]["joues"] >= P["n_min_lieu"] and 2 * v[c]["passe"] > v[c]["joues"] for c in ("dom", "ext"))


def choisir(x: dict[str, Any], cands: list[dict[str, Any]], P: dict[str, Any]) -> dict[str, Any] | None:
    """Le pari publié pour un match, ou None."""
    for c in cands:
        v = au_lieu(x, c["marche"])
        if soutenu(v, P):
            return {**c, "lieu": v}
    return None


def suspendus(regles: list[dict[str, Any]], P: dict[str, Any]) -> set[tuple[str, str]]:
    """Spécialistes dont les VRAIS résultats prouvent qu'ils sont passés sous le seuil : borne HAUTE de Wilson à 95 % sous `reussite_min`.
    Une courte mauvaise série ne suffit donc pas. `regles` = paris terminés {source, marche, gagne}."""
    S: dict[tuple[str, str], list[int]] = {}
    for p in regles:
        s = S.setdefault((p["source"], p["marche"]), [0, 0])
        s[0] += bool(p["gagne"]); s[1] += 1
    return {k for k, (g, n) in S.items() if 1 - RM.wilson(n - g, n) < P["reussite_min"]}
