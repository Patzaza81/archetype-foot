"""Étude du moteur Élites sur les saisons terminées de Football-Data (`data/football_data/snapshots/<saison>/raw/*.csv`).

Usage : python -m moteur_elites.etude   →   écrit `docs/elites_etude.json`.

- Chaque match est jugé avec la MÊME fonction que la production (`regle.evaluer`), à partir des seuls matchs de la même saison et de la
  même division joués AVANT lui (anti-fuite). Le résultat compté est la victoire à domicile (score final).
- Cote : moyenne du marché à la clôture (AvgCH), sinon la première colonne disponible parmi AvgH, B365CH, B365H, BbAvH.
  Ce n'est pas une cote BetPawa (décision de Patrick du 19/10/2026 : les cotes Football-Data servent à l'évaluation seulement).
- Combiné « 1X et plus de 1,5 buts » (`regle.evaluer_1x15`) : même lecture ; cote du plus de 2,5 buts = AvgC>2.5, sinon Avg>2.5, B365C>2.5, B365>2.5.
  Résultat compté : l'équipe qui reçoit ne perd pas ET 2 buts ou plus.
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
COLONNES_PLUS25 = ["AvgC>2.5", "Avg>2.5", "B365C>2.5", "B365>2.5", "BbAv>2.5"]
COLONNES_AUTRES = {"cote_n": ["AvgCD", "AvgD", "B365CD", "B365D", "BbAvD"], "cote_2": ["AvgCA", "AvgA", "B365CA", "B365A", "BbAvA"],
                   "cote_moins25": ["AvgC<2.5", "Avg<2.5", "B365C<2.5", "B365<2.5", "BbAv<2.5"]}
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
    col25 = [c for c in COLONNES_PLUS25 if c in lignes[0]]
    autres = {k: [c for c in v if c in lignes[0]] for k, v in COLONNES_AUTRES.items()}
    out = []
    for r in lignes:
        d, hg, ag = _date(r.get("Date") or ""), _entier(r.get("FTHG")), _entier(r.get("FTAG"))
        if not d or hg is None or ag is None or not r.get("HomeTeam") or not r.get("AwayTeam") or not r.get("FTR"):
            continue
        out.append({"date": d, "domicile": r["HomeTeam"], "exterieur": r["AwayTeam"], "h": hg, "a": ag, "cote": _cote(r.get(col)) if col else None,
                    "cote_plus25": next((v for v in (_cote(r.get(c)) for c in col25) if v), None),
                    **{k: next((v for v in (_cote(r.get(c)) for c in cs) if v), None) for k, cs in autres.items()}})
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
                y = regle.evaluer_1x45(hist[m["domicile"]], hist[m["exterieur"]], m["date"], m["cote"], m["cote_plus25"], p) if "un_x_moins45" in p else None
                x = regle.evaluer_1x15(hist[m["domicile"]], hist[m["exterieur"]], m["date"], m["cote"], m["cote_plus25"], p) if "un_x_plus15" in p else None
                if e["statut"] != "donnees_insuffisantes":
                    res.append({"saison": saison, "division": div, "date": m["date"], "domicile": m["domicile"], "exterieur": m["exterieur"],
                                "score": [m["h"], m["a"]], "gagne": m["h"] > m["a"], "nul": m["h"] == m["a"], "cote": m["cote"],
                                "profil": e["profil"], "victoires_ok": e["conditions"]["victoires_domicile"],
                                "cote_ok": e["conditions"]["cote"], "retenu": e["statut"] == "retenu",
                                "gagne_1x15": m["h"] >= m["a"] and m["h"] + m["a"] >= 2,
                                "plus25_ok": bool(x and x["conditions"]["cote_plus_2_5"]),
                                "deux_buts_ok": bool(x and x["conditions"]["matchs_2_buts_domicile"]),
                                "retenu_1x15": bool(x and x["statut"] == "retenu"),
                                "gagne_1x45": m["h"] >= m["a"] and m["h"] + m["a"] <= 4,
                                "c45": (y or {}).get("conditions") or {}, "retenu_1x45": bool(y and y["statut"] == "retenu"),
                                "cotes": [m["cote"], m.get("cote_n"), m.get("cote_2"), m["cote_plus25"], m.get("cote_moins25")]})
                hist[m["domicile"]].append({"date": m["date"], "domicile": True, "buts_marques": m["h"], "buts_encaisses": m["a"]})
                hist[m["exterieur"]].append({"date": m["date"], "domicile": False, "buts_marques": m["a"], "buts_encaisses": m["h"]})
    return res


def _groupe(ms: list[dict[str, Any]], cle: str = "gagne") -> dict[str, Any]:
    n = len(ms)
    if not n:
        return {"n": 0}
    if cle != "gagne":
        g = sum(m[cle] for m in ms)
        t = g / n
        return {"n": n, "gagnes": g, "reussite": round(t, 4), "marge_95": round(1.96 * math.sqrt(t * (1 - t) / n), 4)}
    g = sum(m["gagne"] for m in ms)
    t = g / n
    cotes = sorted(m["cote"] for m in ms if m["cote"])
    return {"n": n, "gagnes": g, "reussite": round(t, 4), "marge_95": round(1.96 * math.sqrt(t * (1 - t) / n), 4),
            "nuls": round(sum(m["nul"] for m in ms) / n, 4), "defaites": round(sum(not m["gagne"] and not m["nul"] for m in ms) / n, 4),
            "cote_mediane": cotes[len(cotes) // 2] if cotes else None}


def pire_serie(ms: list[dict[str, Any]], cle: str = "gagne") -> int:
    pire = cours = 0
    for m in sorted(ms, key=lambda m: m["date"]):
        cours = 0 if m[cle] else cours + 1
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
        "un_x_plus15": etude_1x15(tous, p) if "un_x_plus15" in p else None,
        "un_x_moins45": etude_1x45(tous, p) if "un_x_moins45" in p else None,
    }


def _cote_combine_ok(ms: list[dict[str, Any]], marche: str, q: dict[str, Any]) -> list[dict[str, Any]]:
    """Matchs dont la cote BetPawa ESTIMÉE du combiné (`cotes_estimees`) vaut `cote_combine_min` ou plus ; sans minimum : tous."""
    mini = q.get("cote_combine_min")
    if mini is None:
        return ms
    from . import cotes_estimees as CE
    out = []
    for m in ms:
        c = CE.cote_estimee(marche, *m["cotes"])
        if c is not None and c >= mini - 1e-9:
            out.append({**m, "cote_combine_estimee": c})
    return out


def _libelle_cote(q: dict[str, Any], nom: str) -> str:
    mini = q.get("cote_combine_min")
    return f"{nom} (+ cote du combiné estimée {mini:.2f} ou plus)".replace(".", ",") if mini else nom


def _suite(tous: list[dict[str, Any]], ret: list[dict[str, Any]], k: str, etapes: list[dict[str, Any]], q: dict[str, Any]) -> dict[str, Any]:
    par_div = defaultdict(list)
    for m in ret:
        par_div[m["division"]].append(m)
    return {"version": q.get("version"), "parametres": q, "etapes": etapes,
            "par_saison": [{"saison": s, **_groupe([m for m in ret if m["saison"] == s], k)} for s in SAISONS],
            "choix": _groupe([m for m in ret if m["saison"] in SAISONS_CHOIX], k),
            "verification": _groupe([m for m in ret if m["saison"] not in SAISONS_CHOIX], k),
            "par_championnat": sorted(({"division": d, "nom": NOMS.get(d, d), **_groupe(v, k)} for d, v in par_div.items() if len(v) >= 20),
                                      key=lambda x: -x["reussite"]),
            "pire_serie_echecs": pire_serie(ret, k), "par_saison_moyenne": round(len(ret) / len(SAISONS))}


def etude_1x45(tous: list[dict[str, Any]], p: dict[str, Any]) -> dict[str, Any]:
    """Combiné 1X et moins de 4,5 buts : les étapes de l'étude (07/12/2026), mêmes matchs que la victoire à domicile."""
    k, q = "gagne_1x45", p["un_x_moins45"]
    ok = lambda m, *cs: all(m["c45"].get(c) for c in cs)
    e1 = [m for m in tous if ok(m, "ecart_encaisses", "victoires_domicile")]
    e2 = [m for m in e1 if ok(m, "encaisses_domicile", "moyenne_buts")]
    e3 = [m for m in e2 if ok(m, "cote")]
    e4 = [m for m in e3 if ok(m, "cote_plus_2_5")]
    regle_seule = [m for m in tous if m["retenu_1x45"]]
    ret = _cote_combine_ok(regle_seule, "dc_moins_4_5", q)
    out = _suite(tous, ret, k, [
        {"regle": "Tous les matchs jugeables", **_groupe(tous, k)},
        {"regle": "Profil (écart de buts encaissés, victoires à domicile)", **_groupe(e1, k)},
        {"regle": "+ défense à domicile et match peu prolifique", **_groupe(e2, k)},
        {"regle": "+ cote victoire domicile", **_groupe(e3, k)},
        {"regle": "+ cote du plus de 2,5 buts", **_groupe(e4, k)},
        {"regle": "+ attaque à domicile pas trop forte", **_groupe(regle_seule, k)},
        {"regle": _libelle_cote(q, "Élites 1X −4,5"), **_groupe(ret, k)},
    ], q)
    out["issues_perdues"] = {"defaite": sum(m["score"][0] < m["score"][1] for m in ret), "cinq_buts": sum(m["score"][0] >= m["score"][1] and sum(m["score"]) >= 5 for m in ret)}
    return out


def etude_1x15(tous: list[dict[str, Any]], p: dict[str, Any]) -> dict[str, Any]:
    """Combiné 1X et plus de 1,5 buts : les étapes de l'étude (07/12/2026), mêmes matchs que la victoire à domicile."""
    k, q = "gagne_1x15", p["un_x_plus15"]
    vd = [m for m in tous if m["profil"] and m["victoires_ok"] and m["cote_ok"]]
    regle_seule = [m for m in tous if m["retenu_1x15"]]
    ret = _cote_combine_ok(regle_seule, "dc_plus_1_5", q)
    par_div = defaultdict(list)
    for m in ret:
        par_div[m["division"]].append(m)
    return {
        "version": q.get("version"), "parametres": q,
        "etapes": [
            {"regle": "Tous les matchs jugeables", **_groupe(tous, k)},
            {"regle": "Profil (écarts de buts)", **_groupe([m for m in tous if m["profil"]], k)},
            {"regle": "Profil + victoires à domicile", **_groupe([m for m in tous if m["profil"] and m["victoires_ok"]], k)},
            {"regle": "+ cote victoire domicile (= Élites victoire domicile)", **_groupe(vd, k)},
            {"regle": "+ cote du plus de 2,5 buts", **_groupe([m for m in vd if m["plus25_ok"]], k)},
            {"regle": "+ matchs à 2 buts ou plus à domicile", **_groupe(regle_seule, k)},
            {"regle": _libelle_cote(q, "Élites 1X +1,5"), **_groupe(ret, k)},
        ],
        "par_saison": [{"saison": s, **_groupe([m for m in ret if m["saison"] == s], k)} for s in SAISONS],
        "choix": _groupe([m for m in ret if m["saison"] in SAISONS_CHOIX], k),
        "verification": _groupe([m for m in ret if m["saison"] not in SAISONS_CHOIX], k),
        "par_championnat": sorted(({"division": d, "nom": NOMS.get(d, d), **_groupe(v, k)} for d, v in par_div.items() if len(v) >= 20),
                                  key=lambda x: -x["reussite"]),
        "pire_serie_echecs": pire_serie(ret, k),
        "par_saison_moyenne": round(len(ret) / len(SAISONS)),
        "issues_perdues": {"un_zero": sum(m["score"] == [1, 0] for m in ret), "nul_zero": sum(m["score"] == [0, 0] for m in ret),
                           "defaite": sum(m["score"][0] < m["score"][1] for m in ret)},
    }


def ecrire(sortie: Path = SORTIE) -> dict[str, Any]:
    e = etude()
    sortie.write_text(json.dumps(e, ensure_ascii=False, indent=1), encoding="utf-8")
    return e


if __name__ == "__main__":
    e = ecrire()
    for x in e["etapes"] + (e["un_x_plus15"] or {}).get("etapes", []) + (e["un_x_moins45"] or {}).get("etapes", []):
        print(f"{x['regle']:55s} {x['n']:6d} matchs  {x['reussite']:.1%}")
