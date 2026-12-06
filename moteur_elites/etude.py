"""Étude du moteur Élites sur les saisons terminées de Football-Data (`data/football_data/snapshots/<saison>/raw/*.csv`).

Usage : python -m moteur_elites.etude   →   écrit `docs/elites_etude.json`.

- Chaque match est jugé avec la MÊME fonction que la production (`regle.evaluer`), à partir des seuls matchs de la même saison et de la
  même division joués AVANT lui (anti-fuite). Le résultat compté est la victoire à domicile (score final).
- Cote : moyenne du marché à la clôture (AvgCH), sinon la première colonne disponible parmi AvgH, B365CH, B365H, BbAvH.
  Ce n'est pas une cote BetPawa (décision de Patrick du 19/10/2026 : les cotes Football-Data servent à l'évaluation seulement).
- Ce sont des matchs rejoués (étude), pas des pronostics gelés avant le match : le bilan réel est celui du journal (`suivi.py`).
"""
from __future__ import annotations

import csv
import glob
import json
import math
import os
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any

from . import regle

ROOT = Path(__file__).resolve().parent.parent
SNAPSHOTS = ROOT / "data" / "football_data" / "snapshots"
SORTIE = ROOT / "docs" / "elites_etude.json"
SAISONS = ["2122", "2223", "2324", "2425", "2526"]
SAISONS_CHOIX = ["2122", "2223", "2324"]
COLONNES_COTE = ["AvgCH", "AvgH", "B365CH", "B365H", "BbAvH"]
NOMS = {"B1": "Belgique D1", "D1": "Allemagne D1", "D2": "Allemagne D2", "E0": "Angleterre D1", "E1": "Angleterre D2",
        "E2": "Angleterre D3", "E3": "Angleterre D4", "EC": "Angleterre D5", "F1": "France D1", "F2": "France D2", "G1": "Grèce D1",
        "I1": "Italie D1", "I2": "Italie D2", "N1": "Pays-Bas D1", "P1": "Portugal D1", "SC0": "Écosse D1", "SC1": "Écosse D2",
        "SC2": "Écosse D3", "SC3": "Écosse D4", "SP1": "Espagne D1", "SP2": "Espagne D2", "T1": "Turquie D1"}


def _date(s: str) -> str | None:
    for fmt in ("%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(s.strip(), fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def _entier(s: Any) -> int | None:
    try:
        f = float(s)
    except (TypeError, ValueError):
        return None
    return int(f) if f == f else None


def _cote(s: Any) -> float | None:
    try:
        f = float(s)
    except (TypeError, ValueError):
        return None
    return f if f == f and f > 1 else None


def lire_division(chemin: str) -> list[dict[str, Any]]:
    with open(chemin, encoding="latin1", newline="") as fh:
        lignes = list(csv.DictReader(fh))
    if not lignes:
        return []
    col = next((c for c in COLONNES_COTE if c in lignes[0]), None)
    out = []
    for r in lignes:
        d, hg, ag = _date(r.get("Date") or ""), _entier(r.get("FTHG")), _entier(r.get("FTAG"))
        if not d or hg is None or ag is None or not r.get("HomeTeam") or not r.get("AwayTeam") or not r.get("FTR"):
            continue
        out.append({"date": d, "domicile": r["HomeTeam"], "exterieur": r["AwayTeam"], "h": hg, "a": ag, "cote": _cote(r.get(col)) if col else None})
    out.sort(key=lambda m: m["date"])                          # tri stable : l'ordre du fichier départage un même jour
    return out


def matchs_evalues(p: dict[str, Any] | None = None, snapshots: Path = SNAPSHOTS, saisons: list[str] = SAISONS) -> list[dict[str, Any]]:
    """Un enregistrement par match jugeable (au moins `min_matchs` de chaque côté), avec la décision de la règle."""
    p = p or regle.charger_parametres()
    res = []
    for saison in saisons:
        for f in sorted(glob.glob(str(snapshots / saison / "raw" / "*.csv"))):
            div = os.path.basename(f)[:-4]
            hist: dict[str, list[dict]] = defaultdict(list)
            for m in lire_division(f):
                e = regle.evaluer(hist[m["domicile"]], hist[m["exterieur"]], m["date"], m["cote"], p)
                if e["statut"] != "donnees_insuffisantes":
                    res.append({"saison": saison, "division": div, "date": m["date"], "domicile": m["domicile"], "exterieur": m["exterieur"],
                                "score": [m["h"], m["a"]], "gagne": m["h"] > m["a"], "nul": m["h"] == m["a"], "cote": m["cote"],
                                "profil": e["profil"], "victoires_ok": e["conditions"]["victoires_domicile"],
                                "cote_ok": e["conditions"]["cote"], "retenu": e["statut"] == "retenu"})
                hist[m["domicile"]].append({"date": m["date"], "domicile": True, "buts_marques": m["h"], "buts_encaisses": m["a"]})
                hist[m["exterieur"]].append({"date": m["date"], "domicile": False, "buts_marques": m["a"], "buts_encaisses": m["h"]})
    return res


def _groupe(ms: list[dict[str, Any]]) -> dict[str, Any]:
    n = len(ms)
    if not n:
        return {"n": 0}
    g = sum(m["gagne"] for m in ms)
    t = g / n
    cotes = sorted(m["cote"] for m in ms if m["cote"])
    return {"n": n, "gagnes": g, "reussite": round(t, 4), "marge_95": round(1.96 * math.sqrt(t * (1 - t) / n), 4),
            "nuls": round(sum(m["nul"] for m in ms) / n, 4), "defaites": round(sum(not m["gagne"] and not m["nul"] for m in ms) / n, 4),
            "cote_mediane": cotes[len(cotes) // 2] if cotes else None}


def pire_serie(ms: list[dict[str, Any]]) -> int:
    pire = cours = 0
    for m in sorted(ms, key=lambda m: m["date"]):
        cours = 0 if m["gagne"] else cours + 1
        pire = max(pire, cours)
    return pire


def etude(p: dict[str, Any] | None = None, snapshots: Path = SNAPSHOTS) -> dict[str, Any]:
    p = p or regle.charger_parametres()
    tous = matchs_evalues(p, snapshots)
    ret = [m for m in tous if m["retenu"]]
    par_div = defaultdict(list)
    for m in ret:
        par_div[m["division"]].append(m)
    return {
        "version": p.get("version"), "parametres": p, "source": "Football-Data, saisons terminées (snapshots)",
        "saisons": SAISONS, "du": min(m["date"] for m in tous) if tous else None, "au": max(m["date"] for m in tous) if tous else None,
        "divisions": len({m["division"] for m in tous}),
        "etapes": [
            {"regle": "Tous les matchs jugeables", **_groupe(tous)},
            {"regle": "Profil (écarts de buts)", **_groupe([m for m in tous if m["profil"]])},
            {"regle": "Profil + victoires à domicile", **_groupe([m for m in tous if m["profil"] and m["victoires_ok"]])},
            {"regle": "Profil + cote", **_groupe([m for m in tous if m["profil"] and m["cote_ok"]])},
            {"regle": "Élites (profil + victoires à domicile + cote)", **_groupe(ret)},
        ],
        "par_saison": [{"saison": s, **_groupe([m for m in ret if m["saison"] == s])} for s in SAISONS],
        "choix": _groupe([m for m in ret if m["saison"] in SAISONS_CHOIX]),
        "verification": _groupe([m for m in ret if m["saison"] not in SAISONS_CHOIX]),
        "par_championnat": sorted(({"division": d, "nom": NOMS.get(d, d), **_groupe(v)} for d, v in par_div.items() if len(v) >= 20),
                                  key=lambda x: -x["reussite"]),
        "pire_serie_echecs": pire_serie(ret),
        "par_saison_moyenne": round(len(ret) / len(SAISONS)),
        "avertissements": [
            "Matchs rejoués après coup (étude), pas des pronostics gelés avant le match.",
            "Cotes : moyenne du marché (Football-Data), pas BetPawa.",
            "Championnats européens seulement ; les autres championnats du moteur ne sont pas couverts par cette étude.",
            "Seuils choisis en regardant toutes les saisons : la séparation choix / vérification n'est pas une validation stricte.",
        ],
    }


def ecrire(sortie: Path = SORTIE) -> dict[str, Any]:
    e = etude()
    sortie.write_text(json.dumps(e, ensure_ascii=False, indent=1), encoding="utf-8")
    return e


if __name__ == "__main__":
    e = ecrire()
    for x in e["etapes"]:
        print(f"{x['regle']:48s} {x['n']:6d} matchs  {x['reussite']:.1%}")
