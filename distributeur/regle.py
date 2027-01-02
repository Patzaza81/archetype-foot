"""Distributeur central : choix du pari de chaque match parmi les spécialistes de `config/distributeur.json`.

Il LIT les pronostics gelés d'Élites, de Sigma, de l'onglet Catégories, de Robustes et du Selector (`moteur_moteurs.sources`, lecture seule) et ne change
aucun calcul. Un spécialiste = une source sur UN marché (et une tranche de cote). La liste et l'ordre sont FIXES, validés par Patrick le 01/01/2027, jamais
tirés des résultats du jour. Pour un match :
1. seuls les paris des spécialistes, à la cote minimale du marché (aucune pour la victoire à domicile d'Élites), hors marchés écartés ;
2. le pari doit être passé dans la majorité des matchs de CHAQUE équipe à son lieu, 4 matchs au moins (règle de Patrick du 20/12/2026) : la
   raison montrée au parieur ne peut donc jamais contredire le pari ;
3. le spécialiste le mieux classé l'emporte. Un pari trouvé par plusieurs moteurs compte une fois, sans bonus.
Aucun pari admis : le match n'est pas publié.

Depuis le 01/01/2027 (Patrick, réglage `tous_les_paris`) : seule l'étape 1 sert. Tous les paris des spécialistes sont publiés, plusieurs par match
s'il y en a. Les étapes 2 et 3 et la seconde liste restent pour l'ancienne configuration (retour arrière)."""
from __future__ import annotations

import json
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Any

from moteur_moteurs import marches as MK
from moteur_moteurs import regle as RM

RACINE = Path(__file__).resolve().parent.parent
CONFIG = RACINE / "config" / "distributeur.json"


def charger(chemin: Path = CONFIG) -> dict[str, Any]:
    return json.loads(chemin.read_text(encoding="utf-8"))


def specialiste(p: dict[str, Any], P: dict[str, Any]) -> int | None:
    """Rang du spécialiste qui porte ce pari (source, marché et tranche de cote), ou None. Cote minimale : celle du spécialiste si elle est
    écrite (Élites, victoire à domicile sous 1,26 : Patrick, 30/12/2026), sinon celle du marché. Les tranches ne se recouvrent jamais."""
    if p["cote"] is None:
        return None
    for i, s in enumerate(P["specialistes"]):
        if (s["source"], s["marche"]) == (p["source"], p["marche"]) and \
                s.get("cote_min", RM.cote_min_de(P, p["marche"])) - 1e-9 <= p["cote"] < s.get("cote_max_exclue", float("inf")) - 1e-9:
            return i
    return None


def exclu(marche: str, P: dict[str, Any]) -> bool:
    return RM.exclu(marche, P)


def candidats(paris: list[dict[str, Any]], P: dict[str, Any], suspendus: set[int] | None = None) -> dict[str, list[dict[str, Any]]]:
    """Paris des spécialistes par match, du mieux classé au moins bien classé, chaque marché une seule fois."""
    out: dict[str, list[dict[str, Any]]] = {}
    for p in paris:
        r = specialiste(p, P)
        if r is None or r in (suspendus or set()) or exclu(p["marche"], P):
            continue
        out.setdefault(str(p["match_id"]), []).append({**p, "rang": r})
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


def prudence(v: dict[str, dict], P: dict[str, Any]) -> bool:
    """Point orange (Patrick, 01/01/2027) : chez l'une des deux équipes, le pari est passé dans moins de la moitié des matchs au même lieu, ou elle
    n'a pas assez de matchs."""
    return any(v[c]["joues"] < P["n_min_lieu"] or 2 * v[c]["passe"] < v[c]["joues"] for c in ("dom", "ext"))


def rang_filtre(paris: list[dict[str, Any]], P: dict[str, Any]) -> dict[tuple[str, str], int]:
    """Étoiles par marché (Patrick, 02/01/2027, réglage `filtres`) : {(match_id, marché): place du jour} des paris qui passent le filtre de LEUR
    marché (`filtres.py`, champ `filtre` gelé avec le pari), jamais un pari orange. Les `etoiles_par_jour` premiers ont l'étoile, les suivants le point vert."""
    from . import filtres as FI
    F = FI.charger(); J: dict[str, list] = {}
    for p in paris:
        if p.get("filtre") and p.get("niveau") != 2 and not prudence(p["lieu"], P):
            J.setdefault(p["jour"], []).append(p)
    return {(p["match_id"], p["marche"]): i for L in J.values()
            for i, p in enumerate(sorted(L, key=lambda p: (FI.ordre(F, p["marche"]), p["coup_d_envoi_utc"], p["match_id"], p["marche"])), 1)}


def etoiles(paris: list[dict[str, Any]], P: dict[str, Any]) -> set[tuple[str, str]]:
    """Étoile en or (Patrick, 01/01/2027) : les `etoiles_par_jour` meilleurs paris de chaque jour, {(match_id, marché)}, jamais un pari à prendre avec
    prudence. D'abord le plus de 1,5 buts de Catégories, puis les paris les mieux prouvés chez la MOINS favorable des deux équipes (borne basse
    de Wilson : 9 sur 9 passe avant 4 sur 4). Ancienne règle, remplacée le 02/01/2027 par `rang_filtre` (réglage `filtres`)."""
    solide = lambda p: min(RM.wilson(p["lieu"][c]["passe"], p["lieu"][c]["joues"]) for c in ("dom", "ext"))
    J: dict[str, list] = {}
    for p in paris:
        if p.get("niveau") != 2 and not prudence(p["lieu"], P):
            J.setdefault(p["jour"], []).append(p)
    return {(p["match_id"], p["marche"]) for L in J.values()
            for p in sorted(L, key=lambda p: (p["marche"] != "total_plus_1.5", -solide(p), p["coup_d_envoi_utc"], p["match_id"], p["marche"]))[:P.get("etoiles_par_jour", 0)]}


def choisir(x: dict[str, Any], cands: list[dict[str, Any]], P: dict[str, Any]) -> dict[str, Any] | None:
    """Le pari publié pour un match, ou None."""
    for c in cands:
        v = au_lieu(x, c["marche"])
        if soutenu(v, P):
            return {**c, "lieu": v}
    return None


def bilans(paris: list[dict[str, Any]], scores: dict[str, tuple[int, int]], maintenant: str) -> dict[tuple[str, str], list]:
    """(source, marché) -> [réussis, paris, du, au] : paris gelés avant le match, matchs terminés avant `maintenant` (date ISO)."""
    out: dict[tuple[str, str], list] = {}
    for p in paris:
        s, j = scores.get(str(p["match_id"])), str(p["coup_d_envoi_utc"])[:10]
        if s is None or str(p["coup_d_envoi_utc"]) >= maintenant:
            continue
        b = out.setdefault((p["source"], p["marche"]), [0, 0, j, j])
        b[0] += bool(MK.gagne(p["marche"], *s)); b[1] += 1; b[2] = min(b[2], j); b[3] = max(b[3], j)
    return out


def second_choix(x: dict[str, Any], cands: list[dict[str, Any]], paris: list[dict[str, Any]], B: dict[tuple[str, str], list], P: dict[str, Any]) -> dict[str, Any] | None:
    """Seconde liste (Patrick, 30/12/2026 : trop peu de pronostics) : un match sans pari dans la première liste. D'abord le pari du spécialiste
    écarté par la seule règle de la majorité au même lieu, sinon le pari du moteur dont les VRAIS paris gelés sur ce marché dépassent
    `reussite_min` (`autres_paris_min` paris au moins), le mieux prouvé d'abord. Mêmes cotes minimales, mêmes marchés écartés, cote sous
    `autres_cote_max_exclue` (au-dessus, ces paris passent moins de 70 % du temps ; Patrick, 30/12/2026), et toujours
    `n_min_lieu` matchs de chaque équipe à son lieu."""
    L = []
    for p in paris:
        b = B.get((p["source"], p["marche"]))
        if b and b[1] >= P["autres_paris_min"] and b[0] / b[1] > P["reussite_min"] and p["cote"] is not None and not exclu(p["marche"], P) \
                and p["cote"] >= RM.cote_min_de(P, p["marche"]) - 1e-9:
            L.append((-RM.wilson(b[0], b[1]), p["source"], p))
    for c in [*cands, *(t[2] for t in sorted(L, key=lambda t: t[:2]))]:
        if c["cote"] >= P["autres_cote_max_exclue"] - 1e-9:
            continue
        v = au_lieu(x, c["marche"])
        if all(v[k]["joues"] >= P["n_min_lieu"] for k in ("dom", "ext")):
            return {**c, "lieu": v, "niveau": 2, "bilan": B.get((c["source"], c["marche"]))}
    return None


def suspendus(regles: list[dict[str, Any]], P: dict[str, Any]) -> set[int]:
    """Rangs des spécialistes dont les VRAIS résultats prouvent qu'ils sont passés sous le seuil : borne HAUTE de Wilson à 95 % sous
    `reussite_min`. Une courte mauvaise série ne suffit donc pas. `regles` = paris terminés {source, marche, cote, gagne}."""
    S: dict[int, list[int]] = {}
    for p in regles:
        r = specialiste(p, P)
        if r is not None:
            s = S.setdefault(r, [0, 0])
            s[0] += bool(p["gagne"]); s[1] += 1
    return {k for k, (g, n) in S.items() if 1 - RM.wilson(n - g, n) < P["reussite_min"]}


def _nom(t: Any) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", str(t or "")).lower() if c.isalnum())


def rencontre(x: dict[str, Any]) -> tuple[str, str, str]:
    """Le match lui-même, quel que soit son identifiant : date (temps universel) et deux équipes."""
    return str(x["coup_d_envoi_utc"])[:10], _nom(x["domicile"]), _nom(x["exterieur"])


def doublons(paris: list[dict[str, Any]]) -> list[tuple[str, ...]]:
    """Un pari publié deux fois, ou une même rencontre sous deux identifiants. Doit toujours être vide."""
    n = Counter(("pari", str(p["match_id"]), str(p.get("marche"))) for p in paris)
    ids: dict[tuple, set] = {}
    for p in paris:
        ids.setdefault(rencontre(p), set()).add(str(p["match_id"]))
    return sorted([k for k, v in n.items() if v > 1] + [("match", *k) for k, v in ids.items() if len(v) > 1])
