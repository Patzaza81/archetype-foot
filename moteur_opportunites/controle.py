"""Contrôle du moteur Opportunités sur l'archive BetPawa (vraies cotes, matchs terminés, jamais utilisés pour choisir les scénarios).
Usage : python -m moteur_opportunites.controle [ecrire]   (« ecrire » range le résultat dans scenarios.json, clé `controle`).
RECONSTITUTION, affichée à part, jamais comptée dans le bilan réel. Sans le plus de 1,5 de Catégories ni le juge des scénarios."""
from __future__ import annotations

import json
import math
import os
import sys

from moteur_moteurs import marches as MK
from pat_selection.suivi import charger_archive
from . import regle as R
from .suivi import fiche, jour_douala


def controle(archive: dict, S: dict, jusqu: str | None = None) -> dict:
    C = R.championnats(archive); F, sc = {}, {}
    for x in archive.values():
        s = x.get("score") or {}
        if s.get("buts_dom") is None or not x.get("cotes_betpawa") or x.get("source_cotes") == "matchendirect_bet365" or not x.get("coup_d_envoi_utc") or (jusqu and x["date"] > jusqu):
            continue
        f = fiche(x, R.evaluer(x, C, S), S); sc[f["match_id"]] = (s["buts_dom"], s["buts_ext"])
        if f["paris"]:
            F.setdefault(jour_douala(f), []).append(f)
    def stat(L):
        g = sum(bool(MK.gagne(p["marche"], *sc[m])) for m, p in L); n = len(L)
        return {"paris": n, "gagnes": g, "reussite": round(g / n, 4), "attendus": round(sum(p["chance"] for _, p in L), 1), "cote_moyenne": round(sum(p["cote"] for _, p in L) / n, 3)}
    tous = [(f["match_id"], f["paris"][0]) for L in F.values() for f in L]; out = {"du": min(F), "au": max(F), "tous": stat(tous), "tickets": {}}
    out["par_cote"] = {nom: stat([q for q in tous if a <= q[1]["cote"] < b]) for nom, a, b in (("1,26 à 1,35", 1.26, 1.36), ("1,36 à 1,49", 1.36, 1.5))}
    for nom in ("trois", "cinq"):
        T = [R.tickets(L)[nom] for L in F.values() if nom in R.tickets(L)]
        gagne = lambda t: all(MK.gagne(f["paris"][0]["marche"], *sc[f["match_id"]]) for f in t); cote = lambda t: math.prod(f["paris"][0]["cote"] for f in t)
        out["tickets"][nom] = {"tickets": len(T), "gagnes": sum(map(gagne, T)), "attendus": round(sum(math.prod(f["paris"][0]["chance"] for f in t) for t in T), 1),
                               "cote_moyenne": round(sum(map(cote, T)) / len(T), 2), "retour": round(sum(cote(t) for t in T if gagne(t)) / len(T), 3),
                               "paris": stat([(f["match_id"], f["paris"][0]) for t in T for f in t])}
    return out


if __name__ == "__main__":
    S = R.charger(); r = controle(charger_archive(), S, "2026-12-31"); print(json.dumps(r, ensure_ascii=False, indent=1))
    if "ecrire" in sys.argv:
        ch = os.path.join(R.ICI, "scenarios.json"); t = open(ch, encoding="utf-8").read(); assert '"controle"' not in t
        open(ch, "w", encoding="utf-8").write(t.replace('"scenarios":[', '"controle":' + json.dumps(r, ensure_ascii=False) + ',\n"scenarios":[', 1))
