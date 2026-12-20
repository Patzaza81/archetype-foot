"""Étude de la page « Pronostics des moteurs » sur les matchs déjà joués de la saison (Patrick, 20/12/2026 : « fais le bilan de la nouvelle
page sur les anciens matchs déjà joués »). Usage : python -m moteur_moteurs.etude

C'est une RECONSTITUTION, pas le bilan réel de la page (le bilan réel = son journal gelé, depuis la version 2026-12-20c). Pour qu'elle ne
triche pas, elle est faite jour par jour : pour le jour J, la source la plus sûre de chaque marché et le seuil de fiabilité sont appris
SEULEMENT sur les paris gelés des matchs joués avant J ; puis la procédure (`regle.evaluer`) choisit, parmi les pronostics que les moteurs
avaient gelés pour J avant le coup d'envoi, un pari par match. Les matchs du jour J sont ensuite réglés sur leur score.
Résultat écrit dans docs/moteurs_etude.json."""
from __future__ import annotations

import collections
import json
import os
from datetime import date, timedelta
from typing import Any

from . import marches as MK
from . import regle as R
from . import sources as SRC

SORTIE = os.path.join(R.RACINE, "docs", "moteurs_etude.json")


def _stats(L: list[dict[str, Any]]) -> dict[str, Any]:
    if not L:
        return {"paris": 0}
    g = sum(r["gagne"] for r in L)
    cotes = [r["cote"] for r in L]
    return {"paris": len(L), "matchs": len({r["match_id"] for r in L}), "gagnes": g, "reussite": round(g / len(L), 4),
            "cote_moyenne": round(sum(cotes) / len(cotes), 3), "rendement": round(sum((r["cote"] if r["gagne"] else 0) - 1 for r in L) / len(L), 4),
            "du": min(r["jour"] for r in L), "au": max(r["jour"] for r in L)}


def etude() -> dict[str, Any]:
    C = R.contexte()
    P, paris, sc, A, rob, Pc = C["P"], C["paris"], C["scores"], C["archive"], C["robustes"], C["Pc"]
    jour = lambda p: str(p["coup_d_envoi_utc"])[:10]
    finis = [p for p in paris if p["match_id"] in sc and p["match_id"] in A]
    ko = lambda p: SRC._t(p["coup_d_envoi_utc"])          # match reporté : seuls les pronostics gelés pour son dernier coup d'envoi comptent
    dernier_ko: dict[str, Any] = {}
    for p in finis:
        if ko(p) and (p["match_id"] not in dernier_ko or ko(p) > dernier_ko[p["match_id"]]):
            dernier_ko[p["match_id"]] = ko(p)
    finis = [p for p in finis if ko(p) and ko(p).date() == dernier_ko[p["match_id"]].date()]
    jour = lambda p: dernier_ko[p["match_id"]].strftime("%Y-%m-%d")
    jours = sorted({jour(p) for p in finis})
    retenus, sans_historique = [], []
    for J in jours:
        avant = [p for p in finis if jour(p) < J]
        if not avant:
            sans_historique.append(J); continue
        sc_avant = {p["match_id"]: sc[p["match_id"]] for p in avant}
        B = R.specialites(avant, sc_avant, P)
        specs = R.choisir_sources(B, P)
        S = R.apprendre_seuil(avant, sc_avant, specs, A, rob, P, Pc)
        if S["seuil"] is None:
            sans_historique.append(J); continue
        par_match = collections.defaultdict(list)
        for p in finis:
            if jour(p) == J:
                par_match[p["match_id"]].append(p)
        for mid, cand in par_match.items():
            e = R.evaluer(A[mid], cand, specs, rob, P, Pc, seuil=S["seuil"])
            p = e["pari"]
            if not p:
                continue
            g = MK.gagne(p["marche"], *sc[mid])
            if g is None:
                continue
            retenus.append({"jour": J, "match_id": mid, "match": f"{A[mid]['domicile']} - {A[mid]['exterieur']}", "marche": p["marche"],
                            "libelle": p["libelle"], "source": p["source"], "cote": p["cote"], "score": list(sc[mid]), "gagne": bool(g),
                            "seuil": S["seuil"], "meme_lieu_min": p["meme_lieu_min"]})
    semaines = collections.defaultdict(list)
    for r in retenus:
        a, s, _ = date.fromisoformat(r["jour"]).isocalendar(); semaines[f"{a}-S{s:02d}"].append(r)
    grp = lambda k: {v: _stats([r for r in retenus if r[k] == v]) for v in sorted({r[k] for r in retenus})}
    out = {"nature": "reconstitution jour par jour (apprentissage sur les seuls matchs joués avant chaque jour), pas le bilan réel gelé",
           "version": P["version"], "jours_sans_historique": sans_historique, "tout": _stats(retenus),
           "par_semaine": {k: _stats(v) for k, v in sorted(semaines.items())}, "par_marche": {MK.libelle(m, "L'équipe qui reçoit", "L'équipe qui se déplace"): _stats([r for r in retenus if r["marche"] == m]) for m in sorted({r["marche"] for r in retenus})},
           "par_source": grp("source"), "paris": retenus}
    with open(SORTIE, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    return out


if __name__ == "__main__":
    o = etude()
    print(json.dumps({k: o[k] for k in ("tout", "par_semaine", "par_marche", "par_source", "jours_sans_historique")}, ensure_ascii=False, indent=1))
