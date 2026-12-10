"""Bilan de la mesure : couverture, faits rapportés, taux de vérification, usage du quota gratuit.

    python -m renseignements.bilan [--jours 14]      → affiche et écrit data/renseignements/bilan.json

Ce bilan mesure la COLLECTE (combien de faits, combien vérifiés sur leur page), pas encore la justesse des faits
face à la réalité (étape suivante : confrontation aux feuilles de match, docs/RENSEIGNEMENTS_GEMINI.md).
"""
from __future__ import annotations

import argparse
import collections
import datetime
import json
import sys
from pathlib import Path
from typing import Any

from renseignements import registre as R


def bilan(dossier: Path = R.DOSSIER, depuis: str | None = None) -> dict[str, Any]:
    par_jour: dict[str, Any] = {}
    total = collections.Counter()
    categories = collections.Counter()
    raisons = collections.Counter()
    for f in sorted(Path(dossier).glob("????-??-??.jsonl")):
        jour = f.stem
        if depuis and jour < depuis:
            continue
        c = collections.Counter()
        matchs = set()
        for l in R.lire(jour, dossier):
            if l.get("type") == "collecte":
                matchs.add(l["match_id"])
                c["collectes"] += 1
                c["resultat_" + str(l.get("resultat"))] += 1
            elif l.get("type") == "fait":
                c["faits"] += 1
                categories[l.get("categorie")] += 1
                ok = (l.get("verification") or {}).get("resultat") == "verifie"
                c["verifies"] += ok
                c["transmissibles"] += bool(l.get("transmissible"))
                for r in (l.get("verification") or {}).get("raisons") or []:
                    raisons[r.split(" :")[0]] += 1
        c["matchs"] = len(matchs)
        par_jour[jour] = dict(c)
        total.update(c)
    taux = round(total["verifies"] / total["faits"], 3) if total["faits"] else None
    return {"genere_le": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "periode": [min(par_jour), max(par_jour)] if par_jour else None, "total": dict(total),
            "taux_verification": taux, "faits_par_categorie": dict(categories),
            "raisons_de_non_verification": dict(raisons.most_common()), "par_jour": par_jour}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--jours", type=int, default=14)
    a = ap.parse_args(argv)
    depuis = (datetime.date.today() - datetime.timedelta(days=a.jours)).isoformat()
    b = bilan(depuis=depuis)
    R.DOSSIER.mkdir(parents=True, exist_ok=True)
    (R.DOSSIER / "bilan.json").write_text(json.dumps(b, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(b, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
