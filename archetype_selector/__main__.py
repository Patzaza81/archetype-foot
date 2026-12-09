# -*- coding: utf-8 -*-
"""ARCHETYPE Selector (expérimental, hors production).

    python -m archetype_selector classement [--jour AAAA-MM-JJ]   classement global du jour -> data/selector/classement.json
    python -m archetype_selector apprendre --pronostics FICHIER   modèle appris sur un rejeu -> data/selector/modele.json
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os

import pandas as pd

from . import candidats as K, sources as S
from .apprentissage import apprendre, vers_json
from .modele import Modele
from .selecteur import AUCUNE, classement, sortie_jour

DOSSIER = os.path.join(S.RACINE, "data", "selector")
MODELE = os.path.join(DOSSIER, "modele.json")


def charger_modele(chemin: str = MODELE) -> tuple[Modele, dict]:
    d = json.load(open(chemin, encoding="utf-8"))
    return Modele.depuis_json(d["modele"]), d


def classement_jour(jour: str, F: dict | None = None, chemin_modele: str = MODELE, racine: str | None = None) -> dict:
    F = F if F is not None else S.flux()
    m, d = charger_modele(chemin_modele)
    C = K.table(S.du_jour(F, jour, racine))
    P = K.regrouper(C) if len(C) else pd.DataFrame()
    ref = f"{d['reference']} seul : {d['reference_reussite'] * 100:.1f} % ({d['origine']})"
    if P.empty:
        return {"jour": jour, "seuil": d["seuil"], "reference": ref, "retenus": 0, "message": AUCUNE, "classement": []}
    # normalisation : la meilleure cote BetPawa parmi les marchés équivalents du flux, si elle est plus haute
    P["cote"] = [max(c, S.meilleure_cote(F.get(mid, {}).get("cotes"), int(s)) or 0) for mid, s, c in zip(P.match, P.sig, P.cote)]
    P["domicile"] = P.match.map(lambda x: F.get(x, {}).get("domicile")); P["exterieur"] = P.match.map(lambda x: F.get(x, {}).get("exterieur"))
    return sortie_jour(classement(P, m, d["seuil"]), jour, d["seuil"], ref)


def main(argv=None):
    a = argparse.ArgumentParser(prog="archetype_selector"); sp = a.add_subparsers(dest="cmd", required=True)
    c = sp.add_parser("classement"); c.add_argument("--jour", default=dt.date.today().isoformat()); c.add_argument("--sortie", default=os.path.join(DOSSIER, "classement.json"))
    p = sp.add_parser("apprendre"); p.add_argument("--pronostics", required=True); p.add_argument("--sortie", default=MODELE)
    args = a.parse_args(argv)
    os.makedirs(DOSSIER, exist_ok=True)
    if args.cmd == "classement":
        out = classement_jour(args.jour)
        json.dump(out, open(args.sortie, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"{out['jour']} : {out['retenus']} pronostic(s) retenu(s) sur {len(out['classement'])} matchs classés (seuil {out['seuil']}, référence {out['reference']})")
        if out["message"]:
            print(out["message"])
        for r in out["classement"][:30]:
            print(f"{'RETENU ' if r['retenu'] else '       '}{r['rang']:3d}. {r['domicile']} - {r['exterieur']} | {r['marche']} @ {r['cote']} | p = {r['probabilite']:.3f} | {r['moteurs']}")
    elif args.cmd == "apprendre":
        P = pd.read_pickle(args.pronostics); dern = [int(x) for x in sorted(P.saison.unique())[-3:]]
        A = apprendre(P, dern)
        json.dump(vers_json(A, f"rejeu Football-Data, saisons {int(P.saison.min())}-{int(P.saison.max())}, validation {dern}"), open(args.sortie, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(json.dumps({k: v for k, v in vers_json(A, '').items() if k != 'modele'}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
