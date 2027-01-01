"""Classement des moteurs (Patrick, 01/01/2027), page `classement_moteurs.html`.
Usage : python classement_moteurs.py

LECTURE SEULE. Chaque ligne reprend le bilan réel publié par la page du moteur (paris gelés avant le coup d'envoi, matchs terminés) : rien n'est
recompté autrement, sauf la cote moyenne de trois lignes dont la page ne la donne pas ou qui sont une partie d'un onglet. Jamais d'étude, de rejeu
ni d'archive. N'écrit que `data/classement_moteurs/page.json`. Voir docs/CLASSEMENT_MOTEURS.md."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from moteur_moteurs import marches as MK
from moteur_moteurs import regle as RM
from moteur_moteurs import sources as SO

RACINE = Path(RM.RACINE)
SORTIE = RACINE / "data" / "classement_moteurs" / "page.json"
CONFIRME, A_CONFIRMER, AUCUN, ILLISIBLE = "confirme", "a_confirmer", "aucun", "illisible"
VERDICT = "data/verif_pronostics/page_verif.json"
PLUS15 = "total_plus_1.5"
PARIS_MIN = 30
# nom, page, fichier de la page, chemin du bilan dans ce fichier
LIGNES = [
    ("Élites", "pronostics_elites.html", "data/elites/pronostics.json", ("bilan", "tout")),
    ("Sigma", "pronostics_sigma.html", "data/sigma/pronostics.json", ("bilan", "tout")),
    ("Sigma Europe", "pronostics_europe.html#sigma", "data/sigma_europe/pronostics.json", ("bilan", "tout")),
    ("Europe", "pronostics_europe.html", "data/europe_gamma/pronostics.json", ("bilan", "apercu_non_calibre")),
    ("Trident", "pronostics_trident.html", "data/trident/pronostics.json", ("bilan", "tout")),
    ("Trident + Sigma", "pronostics_trident.html", "data/trident/pronostics.json", ("trident_sigma", "bilan", "tout")),
    ("Pat sélection, Robustes", "pronostics_pat.html", "data/pat_selection/robustes/pronostics.json", ("bilan", "tout")),
    ("Pat sélection, Classement", "pronostics_pat.html", "data/pat_selection/classement/pronostics.json", ("bilan", "tout")),
    ("Pat sélection, Buts", "pronostics_pat.html", "data/pat_selection/buts/pronostics.json", ("bilan", "tout")),
    ("Pat sélection, Buts + points", "pronostics_pat.html", "data/pat_selection/points/pronostics.json", ("bilan", "tout")),
    ("Pat sélection, Les deux marquent", "pronostics_pat.html", "data/pat_selection/btts/pronostics.json", ("bilan", "tout")),
    ("Analyse Verdict, Catégories", "pronostics_verif.html", VERDICT, ("bilan_selections", "categories")),
    ("Analyse Verdict, +1,5 buts", "pronostics_verif.html", VERDICT, ("bilan_selections", "plus15")),
    ("Analyse Verdict, +2,5 buts", "pronostics_verif.html", VERDICT, ("bilan_selections", "plus25")),
    ("Analyse Verdict, −3,5 buts", "pronostics_verif.html", VERDICT, ("bilan_selections", "moins35")),
    ("Analyse Verdict, Étude", "pronostics_verif.html", VERDICT, ("bilan_selections", "etude")),
    ("Analyse Verdict, Règles", "pronostics_verif.html", VERDICT, ("bilan_selections", "regles")),
    ("Analyse Verdict, Best sélection", "pronostics_verif.html", "data/verif_pronostics/best_selection/bilan.json", ("tout",)),
    ("Selector", "selector.html", "data/selector/bilan.json", ("retenus",)),
    ("Pronostics des moteurs", "pronostics_moteurs.html", "data/moteurs/pronostics.json", ("bilan", "tout")),
    ("Scénarios", "pronostics_scenarios.html", "data/scenarios/pronostics.json", ("bilan", "tout")),
    ("Écart de force", "pronostics_ecart.html", "data/ecart/pronostics.json", ("bilan", "tout")),
    ("Opportunités, filtre resserré", "pronostics_opportunites.html", "data/opportunites/pronostics.json", ("bilan", "tout")),
    ("Opportunités, filtre léger", "pronostics_opportunites.html#leger", "data/opportunites/pronostics.json", ("leger", "bilan", "tout")),
]


def _json(f: str) -> Any:
    return json.loads((RACINE / f).read_text(encoding="utf-8"))


def _moyenne(C: list[float]) -> float | None:
    return round(sum(C) / len(C), 3) if C else None


def compte(b: dict[str, Any]) -> tuple[int, int]:
    """(gagnés, joués) : les pages n'emploient pas toutes les mêmes mots."""
    n = next((b[k] for k in ("paris", "regles", "matchs") if b.get(k) is not None), 0)
    return int(b.get("gagnes", b.get("reussis", 0)) or 0), int(n or 0)


def ligne(nom: str, page: str, b: dict[str, Any]) -> dict[str, Any]:
    """Une ligne du classement. « À confirmer » : moins de `PARIS_MIN` paris terminés (même nombre que le filtre du championnat de Patrick)."""
    g, n = compte(b); c = b.get("cote_moyenne")
    if not 0 <= g <= n:
        raise ValueError(f"bilan incohérent : {g} gagnés sur {n}")
    return {"nom": nom, "page": page, "gagnes": g, "paris": n, "reussite": round(g / n, 4) if n else None, "cote_moyenne": c if n else None,
            "a_depasser": round(1 / c, 4) if n and c else None, "du": b.get("du"), "au": b.get("au"),
            "statut": AUCUN if not n else CONFIRME if n >= PARIS_MIN else A_CONFIRMER}


def categories_plus15() -> dict[str, Any]:
    """Le plus de 1,5 buts de l'onglet Catégories : même compte que la table « Ce que chaque moteur fait de mieux » (paris gelés, cote 1,24 ou plus)."""
    sc, P = RM.scores(), RM.charger()
    L = [(p, MK.gagne(PLUS15, *sc[p["match_id"]])) for p in SO.verdict_onglets()
         if p["source"] == "Analyse Verdict – onglet Catégories" and p["marche"] == PLUS15 and p["match_id"] in sc and p.get("cote") and p["cote"] >= RM.cote_min_de(P, PLUS15) - 1e-9]
    J = sorted(p["coup_d_envoi_utc"][:10] for p, _ in L)
    return {"paris": len(L), "gagnes": sum(bool(g) for _, g in L), "cote_moyenne": _moyenne([p["cote"] for p, _ in L]), "du": J[0] if J else None, "au": J[-1] if J else None}


def gemini() -> dict[str, Any]:
    """Pronostics gardés après l'audit de Gemini : compte de la page, cote lue dans le registre des résultats."""
    b = _json("data/gemini_pronostics/pronostics.json")["bilan"]; T = b.get("total") or {}
    L = [json.loads(l) for l in (RACINE / "data/gemini_pronostics/bilan.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    F = [l for l in L if l.get("methode") == b.get("methode") and (l.get("final") or {}).get("cote")]
    J = sorted(l["coup_d_envoi_utc"][:10] for l in F)
    return {"paris": T.get("finaux", 0), "gagnes": T.get("finaux_gagnes", 0), "cote_moyenne": _moyenne([l["final"]["cote"] for l in F]), "du": J[0] if J else None, "au": J[-1] if J else None}


def selector() -> dict[str, Any]:
    b = _json("data/selector/bilan.json"); J = sorted(j for j, d in b["par_jour"].items() if d["retenus"]["regles"])
    return {**b["retenus"], "du": J[0] if J else None, "au": J[-1] if J else None}


def _bilan(fichier: str, chemin: tuple[str, ...]) -> dict[str, Any]:
    d = _json(fichier)
    for k in chemin:
        d = (d or {}).get(k)
    if d is None and chemin[0] != "bilan_selections":       # un onglet de Verdict sans match terminé n'a pas encore de bilan
        raise KeyError(" / ".join(chemin))
    return d or {}


def classement() -> list[dict[str, Any]]:
    LIRE = [(n, p, (lambda f=f, c=c: _bilan(f, c))) for n, p, f, c in LIGNES if n != "Selector"]
    LIRE += [("Selector", "selector.html", selector), ("Catégories, +1,5 buts seulement", "pronostics_verif.html", categories_plus15), ("Gemini pronostics", "pronostics_gemini.html", gemini)]
    out = []
    for nom, page, lire in LIRE:
        try:
            out.append(ligne(nom, page, lire()))
        except Exception as err:                              # noqa: BLE001  (un bilan illisible est montré comme tel, jamais caché)
            print(f"classement des moteurs : {nom} non lu ({err})")
            out.append({"nom": nom, "page": page, "gagnes": 0, "paris": 0, "reussite": None, "cote_moyenne": None, "a_depasser": None, "du": None, "au": None, "statut": ILLISIBLE})
    ordre = [CONFIRME, A_CONFIRMER, AUCUN, ILLISIBLE]
    return sorted(out, key=lambda l: (ordre.index(l["statut"]), -(l["reussite"] or 0), -l["paris"], l["nom"]))


def page(maintenant: datetime | None = None, sortie: Path = SORTIE) -> dict[str, Any]:
    out = {"genere_le": (maintenant or datetime.now(timezone.utc)).isoformat(timespec="seconds"), "paris_min": PARIS_MIN, "lignes": classement()}
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":"), allow_nan=False), encoding="utf-8")
    return out


if __name__ == "__main__":
    for l in page()["lignes"]:
        print(f"{l['statut']:12} {l['nom']:36} {l['gagnes']}/{l['paris']} cote {l['cote_moyenne']} à dépasser {l['a_depasser']}")
