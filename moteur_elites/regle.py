"""Règle du moteur Élites (victoire à domicile). Aucune probabilité estimée : une règle à seuils, testée sur Football-Data (`etude.py`).

Pour un match, avec les matchs de la saison en cours, même compétition, STRICTEMENT avant le jour du match (anti-fuite) :
- l'équipe qui reçoit : ses `fenetre` derniers matchs À DOMICILE ; l'équipe qui se déplace : ses `fenetre` derniers matchs À L'EXTÉRIEUR ;
- au moins `min_matchs` matchs de chaque côté, sinon « données insuffisantes » (aucun pari) ;
- écart de buts marqués  = moyenne marqués du domicile  − moyenne marqués de l'extérieur  ≥ `ecart_marques_min` ;
- écart de buts encaissés = moyenne encaissés du domicile − moyenne encaissés de l'extérieur ≤ `ecart_encaisses_max` ;
- part de victoires de l'équipe qui reçoit, chez elle (même fenêtre) ≥ `victoires_domicile_min` ;
- cote BetPawa de la victoire à domicile < `cote_max_exclue` (sans cote : aucun pari).
Les trois premières conditions forment le « profil » ; la cote vient en dernier. Toutes les comparaisons se font sur les valeurs exactes (non arrondies).

Combiné « 1X et moins de 4,5 buts » (`evaluer_1x45`, paramètres `un_x_moins45`, même fenêtre et même minimum de matchs) : une équipe qui reçoit
solide derrière, dans un match peu prolifique, nettement favorite sans l'être à l'excès :
- écart de buts encaissés (domicile − extérieur) ≤ `ecart_encaisses_max` ; victoires de l'équipe qui reçoit, chez elle ≥ `victoires_domicile_min` ;
- buts encaissés par match de l'équipe qui reçoit, chez elle ≤ `encaisses_domicile_max` ;
- buts marqués par match de l'équipe qui reçoit, chez elle ≤ `marques_domicile_max` (version 2 : une attaque trop forte fait les matchs à 5 buts) ;
- moyenne de buts des deux équipes (chacune à son lieu : (marqués + encaissés du domicile + marqués + encaissés de l'extérieur) / 2) ≤ `moyenne_buts_max` ;
- cote BetPawa de la victoire à domicile < `cote_domicile_max_exclue` ; cote BetPawa du plus de 2,5 buts ≥ `cote_plus_2_5_min` (sans cote : aucun pari).
Gagné si l'équipe qui reçoit ne perd pas ET s'il y a 4 buts ou moins.

En production (`exiger_cote_combine`, Patrick, 07/12/2026) : pour le combiné, la cote BetPawa du combiné doit exister et valoir
`cote_combine_min` (1,26) ou plus. L'étude (Football-Data) n'a pas cette cote : elle utilise une cote estimée (`cotes_estimees.py`).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

PARAMS = Path(__file__).with_name("parametres.json")
EPS = 1e-9


def charger_parametres(chemin: Path = PARAMS) -> dict[str, Any]:
    return json.loads(chemin.read_text(encoding="utf-8"))


def _buts_ok(m: dict) -> bool:
    return isinstance(m.get("buts_marques"), int) and isinstance(m.get("buts_encaisses"), int) and not isinstance(m.get("buts_marques"), bool)


def serie(matchs: list[dict] | None, domicile: bool, jour: str, fenetre: int) -> list[dict]:
    """Matchs au lieu demandé, strictement avant `jour`, du plus ancien au plus récent, `fenetre` derniers au plus."""
    ms = [m for m in (matchs or []) if bool(m.get("domicile")) is bool(domicile) and str(m.get("date") or "")[:10] < jour[:10] and _buts_ok(m)]
    ms.sort(key=lambda m: str(m["date"])[:10])
    return ms[-fenetre:]


def resume(ms: list[dict]) -> dict[str, Any]:
    n = len(ms)
    if not n:
        return {"n": 0}
    return {"n": n,
            "marques": sum(m["buts_marques"] for m in ms) / n,
            "encaisses": sum(m["buts_encaisses"] for m in ms) / n,
            "victoires": sum(m["buts_marques"] > m["buts_encaisses"] for m in ms) / n,
            "nuls": sum(m["buts_marques"] == m["buts_encaisses"] for m in ms) / n,
            "deux_buts": sum(m["buts_marques"] + m["buts_encaisses"] >= 2 for m in ms) / n}


def evaluer(dom_matchs: list[dict] | None, ext_matchs: list[dict] | None, jour: str, cote_1: float | None,
            p: dict[str, Any] | None = None) -> dict[str, Any]:
    """Décision du moteur pour un match. `statut` : « retenu », « ecarte » ou « donnees_insuffisantes »."""
    p = p or charger_parametres()
    dom = resume(serie(dom_matchs, True, jour, p["fenetre"]))
    ext = resume(serie(ext_matchs, False, jour, p["fenetre"]))
    out: dict[str, Any] = {"dom": dom, "ext": ext, "cote": cote_1}
    if dom["n"] < p["min_matchs"] or ext["n"] < p["min_matchs"]:
        return {**out, "statut": "donnees_insuffisantes", "profil": False,
                "raisons": [f"moins de {p['min_matchs']} matchs au même lieu ({dom['n']} à domicile, {ext['n']} à l'extérieur)"]}
    em = dom["marques"] - ext["marques"]
    ee = dom["encaisses"] - ext["encaisses"]
    c = {"ecart_marques": em >= p["ecart_marques_min"] - EPS,
         "ecart_encaisses": ee <= p["ecart_encaisses_max"] + EPS,
         "victoires_domicile": dom["victoires"] >= p["victoires_domicile_min"] - EPS,
         "cote": cote_1 is not None and cote_1 < p["cote_max_exclue"]}
    raisons = []
    if not c["ecart_marques"]:
        raisons.append(f"écart de buts marqués {em:+.2f} (il faut {p['ecart_marques_min']:+.2f} ou plus)")
    if not c["ecart_encaisses"]:
        raisons.append(f"écart de buts encaissés {ee:+.2f} (il faut {p['ecart_encaisses_max']:+.2f} ou moins)")
    if not c["victoires_domicile"]:
        raisons.append(f"victoires à domicile {dom['victoires']:.0%} (il faut {p['victoires_domicile_min']:.0%} ou plus)")
    if not c["cote"]:
        raisons.append("pas de cote de victoire à domicile" if cote_1 is None else f"cote {cote_1:.2f} (il faut moins de {p['cote_max_exclue']:.2f})")
    return {**out, "ecart_marques": em, "ecart_encaisses": ee, "conditions": c,
            "profil": c["ecart_marques"] and c["ecart_encaisses"],
            "statut": "retenu" if all(c.values()) else "ecarte", "raisons": raisons}


def evaluer_1x45(dom_matchs: list[dict] | None, ext_matchs: list[dict] | None, jour: str, cote_1: float | None, cote_plus25: float | None,
                 p: dict[str, Any] | None = None) -> dict[str, Any]:
    """Combiné 1X et moins de 4,5 buts (voir l'en-tête)."""
    p = p or charger_parametres()
    q = p["un_x_moins45"]
    dom = resume(serie(dom_matchs, True, jour, p["fenetre"]))
    ext = resume(serie(ext_matchs, False, jour, p["fenetre"]))
    out: dict[str, Any] = {"dom": dom, "ext": ext, "cote": cote_1, "cote_1": cote_1, "cote_plus_2_5": cote_plus25}
    if dom["n"] < p["min_matchs"] or ext["n"] < p["min_matchs"]:
        return {**out, "statut": "donnees_insuffisantes", "profil": False,
                "raisons": [f"moins de {p['min_matchs']} matchs au même lieu ({dom['n']} à domicile, {ext['n']} à l'extérieur)"]}
    em = dom["marques"] - ext["marques"]
    ee = dom["encaisses"] - ext["encaisses"]
    mb = (dom["marques"] + dom["encaisses"] + ext["marques"] + ext["encaisses"]) / 2
    c = {"ecart_encaisses": ee <= q["ecart_encaisses_max"] + EPS,
         "victoires_domicile": dom["victoires"] >= q["victoires_domicile_min"] - EPS,
         "encaisses_domicile": dom["encaisses"] <= q["encaisses_domicile_max"] + EPS,
         "moyenne_buts": mb <= q["moyenne_buts_max"] + EPS,
         "marques_domicile": dom["marques"] <= q["marques_domicile_max"] + EPS,
         "cote": cote_1 is not None and cote_1 < q["cote_domicile_max_exclue"],
         "cote_plus_2_5": cote_plus25 is not None and cote_plus25 >= q["cote_plus_2_5_min"] - EPS}
    raisons = []
    if not c["ecart_encaisses"]:
        raisons.append(f"écart de buts encaissés {ee:+.2f} (il faut {q['ecart_encaisses_max']:+.2f} ou moins)")
    if not c["victoires_domicile"]:
        raisons.append(f"victoires à domicile {dom['victoires']:.0%} (il faut {q['victoires_domicile_min']:.0%} ou plus)")
    if not c["encaisses_domicile"]:
        raisons.append(f"buts encaissés à domicile {dom['encaisses']:.2f} (il faut {q['encaisses_domicile_max']:.2f} ou moins)")
    if not c["moyenne_buts"]:
        raisons.append(f"moyenne de buts {mb:.2f} (il faut {q['moyenne_buts_max']:.2f} ou moins)")
    if not c["marques_domicile"]:
        raisons.append(f"buts marqués à domicile {dom['marques']:.2f} (il faut {q['marques_domicile_max']:.2f} ou moins)")
    if not c["cote"]:
        raisons.append("pas de cote de victoire à domicile" if cote_1 is None else f"cote {cote_1:.2f} (il faut moins de {q['cote_domicile_max_exclue']:.2f})")
    if not c["cote_plus_2_5"]:
        raisons.append("pas de cote du plus de 2,5 buts" if cote_plus25 is None else f"cote du plus de 2,5 buts {cote_plus25:.2f} (il faut {q['cote_plus_2_5_min']:.2f} ou plus)")
    return {**out, "ecart_marques": em, "ecart_encaisses": ee, "moyenne_buts": mb, "conditions": c,
            "profil": c["ecart_encaisses"] and c["victoires_domicile"],
            "statut": "retenu" if all(c.values()) else "ecarte", "raisons": raisons}


def exiger_cote_combine(e: dict[str, Any], cote: float | None, cote_min: float | None = None) -> dict[str, Any]:
    """Production : sans cote BetPawa du combiné, ou sous `cote_min` (1,26, Patrick, 07/12/2026), aucun pari (match écarté, avec la raison)."""
    if e["statut"] == "donnees_insuffisantes":
        return {**e, "cote_combine": cote}
    ok = cote is not None and (cote_min is None or cote >= cote_min - EPS)
    c = {**e["conditions"], "cote_combine": ok}
    raisons = list(e["raisons"])
    if not ok:
        raisons.append("BetPawa ne propose pas la cote du combiné" if cote is None else f"cote du combiné {cote:.2f} (il faut {cote_min:.2f} ou plus)")
    return {**e, "cote_combine": cote, "conditions": c, "raisons": raisons, "statut": "retenu" if all(c.values()) else "ecarte"}


# ---------- Marchés à règle de conditions (1X ; Patrick, 07/12/2026 ; X2 et moins de 3,5 buts retirés le même jour) ----------
# Paramètres `marches_regles` de `parametres.json` : pour chaque marché, la cote BetPawa jouée ([marché, issue] du flux), son intervalle
# [cote_min, cote_max] (bornes incluses) et des conditions [mesure, ">=" ou "<=", seuil] sur les mesures ci-dessous (mêmes fenêtres que la
# victoire à domicile : 12 derniers matchs au même lieu, 5 minimum, matchs strictement avant le jour du match).

MESURES = {
    "dom_marques": "buts marqués par match de l'équipe qui reçoit, chez elle",
    "dom_encaisses": "buts encaissés par match de l'équipe qui reçoit, chez elle",
    "dom_victoires": "victoires de l'équipe qui reçoit, chez elle",
    "dom_nuls": "matchs nuls de l'équipe qui reçoit, chez elle",
    "dom_defaites": "défaites de l'équipe qui reçoit, chez elle",
    "dom_matchs_2_buts": "matchs à 2 buts ou plus de l'équipe qui reçoit, chez elle",
    "dom_2_buts_marques": "matchs où l'équipe qui reçoit marque 2 buts ou plus, chez elle",
    "dom_sans_marquer": "matchs sans marquer de l'équipe qui reçoit, chez elle",
    "dom_cages_inviolees": "matchs sans encaisser de l'équipe qui reçoit, chez elle",
    "ext_marques": "buts marqués par match de l'équipe qui se déplace, à l'extérieur",
    "ext_encaisses": "buts encaissés par match de l'équipe qui se déplace, à l'extérieur",
    "ext_victoires": "victoires de l'équipe qui se déplace, à l'extérieur",
    "ext_nuls": "matchs nuls de l'équipe qui se déplace, à l'extérieur",
    "ext_defaites": "défaites de l'équipe qui se déplace, à l'extérieur",
    "ext_matchs_2_buts": "matchs à 2 buts ou plus de l'équipe qui se déplace, à l'extérieur",
    "ext_2_buts_marques": "matchs où l'équipe qui se déplace marque 2 buts ou plus, à l'extérieur",
    "ext_sans_marquer": "matchs sans marquer de l'équipe qui se déplace, à l'extérieur",
    "ext_cages_inviolees": "matchs sans encaisser de l'équipe qui se déplace, à l'extérieur",
    "proba_nul": "chance de match nul selon la cote BetPawa (marge retirée)",
    "proba_plus_2_5": "chance de 3 buts ou plus selon la cote BetPawa (marge retirée)",
}


MESURES_EN_BUTS = {"dom_marques", "dom_encaisses", "ext_marques", "ext_encaisses"}      # les autres mesures sont des parts (en %)


def _profil(ms: list[dict]) -> dict[str, float]:
    n = len(ms)
    part = lambda f: sum(1 for m in ms if f(m["buts_marques"], m["buts_encaisses"])) / n
    return {"marques": sum(m["buts_marques"] for m in ms) / n, "encaisses": sum(m["buts_encaisses"] for m in ms) / n,
            "victoires": part(lambda b, e: b > e), "nuls": part(lambda b, e: b == e), "defaites": part(lambda b, e: b < e),
            "matchs_2_buts": part(lambda b, e: b + e >= 2), "2_buts_marques": part(lambda b, e: b >= 2),
            "sans_marquer": part(lambda b, e: b == 0), "cages_inviolees": part(lambda b, e: e == 0)}


def _sans_marge(cotes: list[Any], i: int) -> float | None:
    try:
        inv = [1 / float(c) for c in cotes]
    except (TypeError, ValueError, ZeroDivisionError):
        return None
    return inv[i] / sum(inv) if all(c > 0 for c in inv) else None


def mesures(dom_matchs: list[dict] | None, ext_matchs: list[dict] | None, jour: str, fenetre: int,
            cotes_1x2: list[Any] | None = None, cotes_25: list[Any] | None = None) -> dict[str, Any]:
    """Toutes les mesures d'un match (`n_dom`, `n_ext` = matchs au même lieu) ; `cotes_1x2` = [1, N, 2], `cotes_25` = [plus, moins]."""
    sd, se = serie(dom_matchs, True, jour, fenetre), serie(ext_matchs, False, jour, fenetre)
    out: dict[str, Any] = {"n_dom": len(sd), "n_ext": len(se)}
    if sd:
        out.update({f"dom_{k}": v for k, v in _profil(sd).items()})
    if se:
        out.update({f"ext_{k}": v for k, v in _profil(se).items()})
    out["proba_nul"] = _sans_marge(cotes_1x2, 1) if cotes_1x2 and None not in cotes_1x2 else None
    out["proba_plus_2_5"] = _sans_marge(cotes_25, 0) if cotes_25 and None not in cotes_25 else None
    return out


def _texte_seuil(op: str, s: float, mesure: str) -> str:
    pct = mesure not in MESURES_EN_BUTS
    v = f"{s:.0%}".replace("%", " %") if pct else f"{s:.2f}"
    return f"{v} ou plus" if op == ">=" else f"{v} ou moins"


def evaluer_regle(mes: dict[str, Any], cote: float | None, q: dict[str, Any], p: dict[str, Any] | None = None) -> dict[str, Any]:
    """Décision d'un marché à règle de conditions. `statut` : « retenu », « ecarte » ou « donnees_insuffisantes »."""
    p = p or charger_parametres()
    out: dict[str, Any] = {"mesures": mes, "cote": cote}
    if mes["n_dom"] < p["min_matchs"] or mes["n_ext"] < p["min_matchs"]:
        return {**out, "statut": "donnees_insuffisantes", "conditions": {},
                "raisons": [f"moins de {p['min_matchs']} matchs au même lieu ({mes['n_dom']} à domicile, {mes['n_ext']} à l'extérieur)"]}
    c, raisons = {}, []
    for mesure, op, seuil in q["conditions"]:
        v = mes.get(mesure)
        ok = v is not None and (v >= seuil - EPS if op == ">=" else v <= seuil + EPS)
        c[mesure] = ok
        if not ok:
            raisons.append(f"{MESURES[mesure]} : " + ("inconnu" if v is None else (f"{v:.2f}" if mesure in MESURES_EN_BUTS else f"{v:.0%}".replace("%", " %")))
                           + f" (il faut {_texte_seuil(op, seuil, mesure)})")
    c["cote"] = cote is not None and q["cote_min"] - EPS <= cote <= q["cote_max"] + EPS
    if not c["cote"]:
        raisons.append("BetPawa ne propose pas la cote" if cote is None else f"cote {cote:.2f} (il faut entre {q['cote_min']:.2f} et {q['cote_max']:.2f})")
    return {**out, "conditions": c, "raisons": raisons, "statut": "retenu" if all(c.values()) else "ecarte"}
