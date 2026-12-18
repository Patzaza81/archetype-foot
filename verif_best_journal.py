"""Journal gelé de l'onglet Best sélection d'Analyse Verdict (Patrick, 18/12/2026).

Best sélection était recalculé par la page à chaque affichage (`calculerBestSelection` dans archetype_verif.js) et jamais enregistré :
aucun bilan réel possible. Ce module refait EXACTEMENT le même choix en Python sur `data/verif_pronostics/page_verif.json` (mêmes marchés
dans le même ordre, 5 au plus par marché et par jour de Douala, un match pris une seule fois, même note de matrice, même départage), gèle
chaque nuit les pronostics des matchs pas encore commencés (registre en ajout seulement, une ligne seulement quand le pronostic d'un match
change) et règle les matchs terminés. Bilan réel par marché de Best sélection : `data/verif_pronostics/best_selection/bilan.json`.
Ne change rien à la page ni à l'onglet Catégories. Autonome, hors tickets.

`python verif_best_journal.py` : gel + règlement + bilan."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

RACINE = Path(__file__).resolve().parent
PAGE = RACINE / "data" / "verif_pronostics" / "page_verif.json"
DOSSIER = RACINE / "data" / "verif_pronostics" / "best_selection"
JOURNAL = DOSSIER / "journal.jsonl"
BILAN = DOSSIER / "bilan.json"

# même liste et même ordre que MARCHES_BEST d'archetype_verif.js
MARCHES = [
    ("plus15", "+1,5 buts", ("total_plus_1.5",)),
    ("dom", "Victoire domicile", ("1",)),
    ("ext", "Victoire extérieur", ("2",)),
    ("x1", "Double chance X1", ("1N",)),
    ("x2", "Double chance X2", ("N2",)),
    ("domBut", "Équipe à domicile marque", ("dom_plus_0.5",)),
    ("dcPlus15", "Double chance +1,5 buts", ("1N&total_plus_1.5", "N2&total_plus_1.5")),
    ("dcMoins45", "Double chance -4,5 buts", ("1N&total_moins_4.5", "N2&total_moins_4.5")),
    ("moins35", "Moins de 3,5 buts", ("total_moins_3.5",)),
]
PAR_JOUR = 5


def _ko(s: str | None) -> datetime | None:
    try:
        return datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None


def jour_douala(ko: str | None) -> str:
    d = _ko(ko)
    return (d + timedelta(hours=1)).date().isoformat() if d else ""


def _n(x: Any) -> float:
    try:
        return float(x or 0)
    except (TypeError, ValueError):
        return 0.0


def score(p: dict[str, Any]) -> float:
    """scoreBest d'archetype_verif.js."""
    if p.get("matrice") and p["matrice"].get("score") is not None:
        return float(p["matrice"]["score"])
    xg = str(p.get("lecture_xg") or "").lower()
    return _n(p.get("taux")) + (0.04 if "confirme" in xg else -0.04 if "contredit" in xg else 0.01 if "limite" in xg else 0) + (0.01 if p.get("verdict") == "TIENT" else 0)


def candidat(p: dict[str, Any]) -> bool:
    """candidatBest d'archetype_verif.js."""
    C = p.get("categorie")
    if (p.get("matrice") or {}).get("exclu") or not C or C.get("taux_vu") is None or C.get("seuil") is None or p.get("verdict") == "NE TIENT PAS":
        return False
    return _n(C["taux_vu"]) >= _n(C["seuil"])


def _vus(p: dict[str, Any]) -> float:
    v = (p.get("categorie") or {}).get("vus") or []
    return _n(v[1]) if len(v) > 1 else 0.0


def selection(d: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """match_id -> {pari, marche_best, rang, jour, score} : calculerBestSelection d'archetype_verif.js."""
    out: dict[str, dict[str, Any]] = {}
    matchs = [m for m in d.get("matchs") or [] if m.get("statut") == "a_venir" and jour_douala(m.get("coup_d_envoi_utc"))
              and isinstance((m.get("categories") or {}).get("paris"), list)]
    for cle, nom, marches in MARCHES:
        L = [(m, p, score(p)) for m in matchs for p in m["categories"]["paris"] if p.get("marche") in marches and candidat(p)]
        L.sort(key=lambda t: (-t[2], -_n(t[1].get("taux")), -_n((t[1].get("categorie") or {}).get("marge")), -_vus(t[1])))
        par_jour: dict[str, int] = {}
        for m, p, s in L:
            j = jour_douala(m["coup_d_envoi_utc"])
            if par_jour.get(j, 0) >= PAR_JOUR or m["match_id"] in out:
                continue
            par_jour[j] = par_jour.get(j, 0) + 1
            out[m["match_id"]] = {"pari": p, "cle": cle, "marche_best": nom, "rang": par_jour[j], "jour": j, "score": s, "match": m}
    return out


def _lire(chemin: Path = JOURNAL) -> list[dict[str, Any]]:
    from pat_selection.suivi import _lire as lire
    return lire(chemin)


def _ajouter(chemin: Path, lignes: list[dict[str, Any]]) -> None:
    from pat_selection.suivi import _ajouter as ajouter
    ajouter(chemin, lignes)


def _cle(f: dict[str, Any]) -> str:
    return json.dumps([f["marche"], f["cote"], f["marche_best"], f["rang"]])


def geler(d: dict[str, Any], maintenant: datetime, journal: Path = JOURNAL) -> int:
    """Gèle les pronostics de Best sélection des matchs pas encore commencés ; une ligne seulement quand celui d'un match change."""
    lignes = _lire(journal)
    dernier = {l["match_id"]: l["fiche"] for l in lignes if l["type"] == "pronostic"}
    nouveaux = []
    for mid, b in selection(d).items():
        m, p = b["match"], b["pari"]
        ko = _ko(m.get("coup_d_envoi_utc"))
        if ko is None or ko <= maintenant:
            continue
        f = {"match_id": mid, "jour": b["jour"], "coup_d_envoi_utc": m["coup_d_envoi_utc"], "competition": m.get("competition"),
             "domicile": m.get("domicile"), "exterieur": m.get("exterieur"), "marche": p["marche"], "cote": p.get("cote"),
             "marche_best": b["marche_best"], "cle_best": b["cle"], "rang": b["rang"], "score": round(b["score"], 4),
             "note": (p.get("matrice") or {}).get("note"), "verdict": p.get("verdict")}
        if mid in dernier and _cle(dernier[mid]) == _cle(f):
            continue
        nouveaux.append({"type": "pronostic", "match_id": mid, "gele_le": maintenant.isoformat(timespec="seconds"), "fiche": f})
        dernier[mid] = f
    # un match sorti de Best sélection avant son coup d'envoi : ligne « retire » (il ne compte plus)
    choisis = set(selection(d))
    for mid, f in list(dernier.items()):
        ko = _ko(f.get("coup_d_envoi_utc"))
        if f.get("marche") and mid not in choisis and ko and ko > maintenant:
            g = {**f, "marche": None, "cote": None, "rang": None, "marche_best": None}
            nouveaux.append({"type": "pronostic", "match_id": mid, "gele_le": maintenant.isoformat(timespec="seconds"), "fiche": g})
    _ajouter(journal, nouveaux)
    return len(nouveaux)


def derniers(lignes: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Dernière ligne gelée AVANT le coup d'envoi de chaque match, pronostic encore présent."""
    out = {}
    for l in lignes:
        if l["type"] != "pronostic":
            continue
        ko, g = _ko(l["fiche"].get("coup_d_envoi_utc")), _ko(l["gele_le"])
        if ko and g and g < ko:
            out[l["match_id"]] = l
    return {k: v for k, v in out.items() if v["fiche"].get("marche")}


def resultats(scores: dict[str, dict[str, int]], journal: Path = JOURNAL) -> int:
    import verif_pronostic as V
    lignes = _lire(journal)
    faits = {l["match_id"] for l in lignes if l["type"] == "resultat"}
    nouveaux = []
    for mid, l in derniers(lignes).items():
        s = scores.get(mid)
        if mid in faits or not s or s.get("buts_dom") is None:
            continue
        h, a = int(s["buts_dom"]), int(s["buts_ext"]); f = l["fiche"]
        nouveaux.append({"type": "resultat", "match_id": mid, "score": [h, a], "marche": f["marche"], "cote": f["cote"],
                         "gagne": bool(V.CATALOGUE[f["marche"]](h, a)), "regle_le": datetime.now(timezone.utc).isoformat(timespec="seconds")})
    _ajouter(journal, nouveaux)
    return len(nouveaux)


def _stats(L: list[dict[str, Any]]) -> dict[str, Any]:
    if not L:
        return {"paris": 0}
    g = sum(x["gagne"] for x in L); j = sorted(x["jour"] for x in L)
    return {"paris": len(L), "gagnes": g, "reussite": round(g / len(L), 4), "cote_moyenne": round(sum(_n(x["cote"]) for x in L) / len(L), 3),
            "rendement": round(sum((_n(x["cote"]) if x["gagne"] else 0) - 1 for x in L) / len(L), 4), "du": j[0], "au": j[-1]}


def bilan(journal: Path = JOURNAL) -> dict[str, Any]:
    """Bilan réel : pronostics gelés avant le coup d'envoi, matchs terminés."""
    lignes = _lire(journal); gels = derniers(lignes)
    R = [{"jour": gels[l["match_id"]]["fiche"]["jour"], "best": gels[l["match_id"]]["fiche"]["marche_best"], **l}
         for l in lignes if l["type"] == "resultat" and l["match_id"] in gels]
    return {"description": "Best sélection : pronostics gelés avant le coup d'envoi, matchs terminés (journal depuis le 18/12/2026).",
            "tout": _stats(R), "par_marche": {nom: _stats([r for r in R if r["best"] == nom]) for _, nom, _ in MARCHES}}


def pipeline(maintenant: datetime | None = None) -> None:
    import p1_page_donnees as pd
    maintenant = maintenant or datetime.now(timezone.utc)
    d = json.loads(PAGE.read_text(encoding="utf-8"))
    n = geler(d, maintenant)
    r = resultats(pd.scores(str(RACINE / "data" / "archive_test")))
    b = bilan()
    DOSSIER.mkdir(parents=True, exist_ok=True)
    BILAN.write_text(json.dumps(b, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"best sélection : {n} ligne(s) gelée(s), {r} résultat(s) réglé(s), bilan {b['tout']}")


if __name__ == "__main__":
    pipeline()
