# -*- coding: utf-8 -*-
"""Best sélection recalculée en Python, à l'identique de l'onglet de la page (archetype_verif.js, calculerBestSelection, 05/12/2026),
à partir des paris de Catégories de la page d'Analyse Verdict (data/verif_pronostics/page_verif.json) :
- seuls les matchs « à venir » avec une heure de coup d'envoi connue ;
- marchés dans l'ordre de MARCHES_BEST ; pari valable = matrice non exclue, intervalle au-dessus de son seuil, pas « ne tient pas » ;
- tri par note de la matrice (sinon taux + lecture xG + verdict), puis taux, marge, nombre de cas vus ;
- 5 meilleurs par jour (heure du Cameroun) et par marché, un seul pari par match.
L'équivalence avec le JavaScript est vérifiée par tests/test_archetype_selector.py (avec Node quand il est installé)."""
from __future__ import annotations

import datetime as dt

MARCHES_BEST = [("plus15", ["total_plus_1.5"]), ("dom", ["1"]), ("ext", ["2"]), ("x1", ["1N"]), ("x2", ["N2"]), ("domBut", ["dom_plus_0.5"]),
                ("dcPlus15", ["1N&total_plus_1.5", "N2&total_plus_1.5"]), ("dcMoins45", ["1N&total_moins_4.5", "N2&total_moins_4.5"]),
                ("moins35", ["total_moins_3.5"])]
PAR_JOUR = 5


def jour_cameroun(ko: str | None) -> str | None:
    """Jour du coup d'envoi à l'heure du Cameroun (UTC+1), comme horaire() de la page."""
    if not ko:
        return None
    try:
        d = dt.datetime.fromisoformat(ko.replace("Z", "+00:00"))
    except ValueError:
        return None
    return (d.astimezone(dt.timezone.utc) + dt.timedelta(hours=1)).date().isoformat()


def _num(x) -> float:
    try:
        return float(x or 0)
    except (TypeError, ValueError):
        return 0.0


def score(p: dict) -> float:
    m = p.get("matrice") or {}
    if m.get("score") is not None:
        return float(m["score"])
    xg = str(p.get("lecture_xg") or "").lower()
    bonus = 0.04 if "confirme" in xg else -0.04 if "contredit" in xg else 0.01 if "limite" in xg else 0.0
    return _num(p.get("taux")) + bonus + (0.01 if p.get("verdict") == "TIENT" else 0.0)


def valable(p: dict) -> bool:
    C = p.get("categorie")
    return not (p.get("matrice") or {}).get("exclu") and bool(C) and C.get("taux_vu") is not None and C.get("seuil") is not None \
        and p.get("verdict") != "NE TIENT PAS" and _num(C["taux_vu"]) >= _num(C["seuil"])


def calculer(page: dict) -> dict[str, dict]:
    """match_id -> {pari, marche (groupe), ordre, rang, jour, score}."""
    res, pris = {}, set()
    cands = [m for m in page.get("matchs") or [] if m.get("statut") == "a_venir" and jour_cameroun(m.get("coup_d_envoi_utc"))
             and isinstance((m.get("categories") or {}).get("paris"), list)]
    for ordre, (nom, marches) in enumerate(MARCHES_BEST):
        L = [(m, p, score(p)) for m in cands for p in m["categories"]["paris"] if p.get("marche") in marches and valable(p)]
        L.sort(key=lambda x: (-x[2], -_num(x[1].get("taux")), -_num((x[1].get("categorie") or {}).get("marge")),
                              -_num(((x[1].get("categorie") or {}).get("vus") or [0, 0])[1])))
        par_jour: dict[str, int] = {}
        for m, p, s in L:
            j = jour_cameroun(m["coup_d_envoi_utc"])
            if par_jour.get(j, 0) >= PAR_JOUR or m["match_id"] in pris:
                continue
            pris.add(m["match_id"]); par_jour[j] = par_jour.get(j, 0) + 1
            res[m["match_id"]] = {"pari": p, "marche": nom, "ordre": ordre, "rang": par_jour[j], "jour": j, "score": s}
    return res
