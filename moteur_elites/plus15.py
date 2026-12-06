"""Onglet « +1,5 buts » d'Élites : EXACTEMENT la sélection de l'onglet Catégories d'Analyse Verdict pour le plus de 1,5 buts (demande de Patrick, 07/12/2026).

Rien n'est recalculé ici : chaque match à venir passe par `verif_pronostic.fiche_match` (le code de la page Analyse Verdict), et le match est retenu
si sa fiche « categories » contient le marché `total_plus_1.5`. La règle est donc celle de `docs/CATEGORIES_INTERVALLES.md` (règle des 2 buts du 25/11/2026 :
5 matchs minimum au même lieu, F2h >= 0,4706, F2a >= 0,4375, hC >= 0,857, aC >= 1,0 ; cote Betpawa >= 1,24 à la fin). Si l'onglet Catégories change, Élites suit.
Le journal d'Élites gèle sa propre copie avant le coup d'envoi (indépendante du journal d'Analyse Verdict).
"""
from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import Any

MARCHE_VERIF = "total_plus_1.5"
MESURES = ("n_dom", "n_ext", "hM", "hC", "aM", "aC", "F2h", "F2a")


def _iso(d: datetime) -> str:
    return d.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def selection(maintenant: datetime | None = None) -> tuple[dict[str, dict[str, Any]], dict[str, float | None]]:
    """-> (fiches retenues par match_id, cote du plus de 1,5 de CHAQUE match à venir évalué). Matchs : archive de test, une version par match,
    calendrier de la dernière collecte (même lecture que la page Analyse Verdict)."""
    import archive_donnees_test as ADT
    import verif_pronostic as V
    now = _iso(maintenant or datetime.now(timezone.utc))
    totaux = V.totaux_championnats()
    collecte = ADT.calendrier_collecte(os.path.join(V.RACINE, "precalcul.json"))
    cfg = V.config()
    retenus: dict[str, dict[str, Any]] = {}
    evalues: dict[str, float | None] = {}
    for x in ADT.lire_archive(V.FLUX, now[:10], collecte).values():
        ko = x.get("coup_d_envoi_utc") or ""
        if not x.get("cotes_betpawa") or not ADT.a_venir_confirme(x) or not ko or ko <= now or not x.get("match_id"):
            continue
        mid = str(x["match_id"])
        evalues[mid] = V.cotes_betpawa(x["cotes_betpawa"]).get(MARCHE_VERIF)
        fm = V.fiche_match(x, now, cfg, totaux)
        cat = fm.get("categories") or {}
        p = next((q for q in cat.get("paris") or [] if q.get("marche") == MARCHE_VERIF), None)
        if not p:
            continue
        mes = cat.get("mesures") or {}
        dm = fm.get("derniers_matchs") or {}
        retenus[mid] = {"match_id": mid, "jour": x["date"], "heure": x.get("heure_cameroun"), "coup_d_envoi_utc": ko, "competition": " ".join(str(x.get("competition") or "").split()),
                        "domicile": x["domicile"], "exterieur": x["exterieur"], "statut": "retenu", "cote": p["cote"], "verdict": p.get("verdict"),
                        "categorie": p.get("categorie"), "mesures": {k: mes.get(k) for k in MESURES}, "raisons": [],
                        "derniers_matchs": {"dom": dm.get("dom") or [], "ext": dm.get("ext") or []}}
    return retenus, evalues
