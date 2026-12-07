"""Règles de Sigma Europe (onglet du moteur Europe ; moteur distinct de Sigma) : coupes d'Europe seulement (Ligue des champions, Ligue Europa, Ligue Conférence), depuis le 07/12/2026.

Pari : double chance « 12 » (pas de match nul), cote BetPawa entre 1,26 et 1,35. Un pari par match au plus.
Pourquoi : à niveau d'équipes égal, les coupes d'Europe font 4 à 5 points de nuls de moins que les championnats (historique 2003-2026,
3 105 matchs équilibrés : « 12 » réussi 77,2 % contre 71-75 % en championnat), et BetPawa cote le nul comme en championnat
(même pari aux mêmes cotes : 72 % en championnat, 88 % en coupe d'Europe sur l'archive). Détail : docs/MOTEUR_SIGMA.md.

Le moteur sait aussi appliquer des règles à conditions sur des mesures (les 20 règles de championnat de Sigma ne font que 60 % en coupe : non reprises) :
les 12 derniers matchs de chaque équipe À SON LIEU, avant le jour du match, `min_matchs` (5) au moins :
- hM, hC (aM, aC) : buts marqués, encaissés par match ; hV, hN, hD (aV, aN, aD) : parts de victoires, nuls, défaites ;
- hT2 : part des matchs à 2 buts ou plus ; hF2 : part des matchs où l'équipe marque 2 buts ou plus ; hZ : sans marquer ; hCS : sans encaisser ;
- dM = hM − aM ; dC = hC − aC ; SM = hM + aM ; TOT = (hM + hC + aM + aC) / 2 ;
- p1, pN : chances de la victoire à domicile et du nul tirées des cotes BetPawa 1X2, marge retirée ; pO : idem pour le plus de 2,5.
Une règle sans condition ne demande pas ces mesures. Une règle est remplie si ses conditions le sont ET si la cote BetPawa de son pari est
entre `cote_min` et `cote_max`.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Callable

from moteur_elites.regle import serie

PARAMS = Path(__file__).with_name("parametres.json")
EPS = 1e-9
MESURES = {
    "hM": "Buts marqués par l'équipe qui reçoit, chez elle", "hC": "Buts encaissés par l'équipe qui reçoit, chez elle",
    "aM": "Buts marqués par l'équipe qui se déplace, à l'extérieur", "aC": "Buts encaissés par l'équipe qui se déplace, à l'extérieur",
    "hV": "Victoires de l'équipe qui reçoit, chez elle", "hN": "Nuls de l'équipe qui reçoit, chez elle", "hD": "Défaites de l'équipe qui reçoit, chez elle",
    "aV": "Victoires de l'équipe qui se déplace, à l'extérieur", "aN": "Nuls de l'équipe qui se déplace, à l'extérieur",
    "aD": "Défaites de l'équipe qui se déplace, à l'extérieur",
    "hT2": "Matchs à 2 buts ou plus de l'équipe qui reçoit, chez elle", "aT2": "Matchs à 2 buts ou plus de l'équipe qui se déplace, à l'extérieur",
    "hF2": "Matchs où l'équipe qui reçoit marque 2 buts ou plus, chez elle", "aF2": "Matchs où l'équipe qui se déplace marque 2 buts ou plus, à l'extérieur",
    "hZ": "Matchs sans marquer de l'équipe qui reçoit, chez elle", "aZ": "Matchs sans marquer de l'équipe qui se déplace, à l'extérieur",
    "hCS": "Matchs sans encaisser de l'équipe qui reçoit, chez elle", "aCS": "Matchs sans encaisser de l'équipe qui se déplace, à l'extérieur",
    "dM": "Écart de buts marqués (reçoit − se déplace)", "dC": "Écart de buts encaissés (reçoit − se déplace)",
    "SM": "Buts marqués des deux équipes (somme)", "TOT": "Moyenne de buts des matchs des deux équipes",
    "p1": "Chance de victoire à domicile selon BetPawa (marge retirée)", "pN": "Chance de nul selon BetPawa (marge retirée)",
    "pO": "Chance de plus de 2,5 buts selon BetPawa (marge retirée)",
}
MESURES_EN_BUTS = {"hM", "hC", "aM", "aC", "dM", "dC", "SM", "TOT"}


def charger_parametres(chemin: Path = PARAMS) -> dict[str, Any]:
    return json.loads(chemin.read_text(encoding="utf-8"))


def _stats(ms: list[dict]) -> dict[str, float]:
    n = len(ms)
    s = lambda f: sum(1 for m in ms if f(m["buts_marques"], m["buts_encaisses"])) / n
    M, C = sum(m["buts_marques"] for m in ms) / n, sum(m["buts_encaisses"] for m in ms) / n
    V, N = s(lambda b, e: b > e), s(lambda b, e: b == e)
    return {"M": M, "C": C, "V": V, "N": N, "D": 1 - V - N, "T2": s(lambda b, e: b + e >= 2), "F2": s(lambda b, e: b >= 2),
            "Z": s(lambda b, e: b == 0), "CS": s(lambda b, e: e == 0)}


def cote(cotes: dict | None, marche: str, issue: str) -> float | None:
    try:
        c = float(((cotes or {}).get(marche) or {}).get(issue))
    except (TypeError, ValueError):
        return None
    return c if c > 1 else None


def mesures(dom_matchs: list[dict] | None, ext_matchs: list[dict] | None, jour: str, cotes: dict | None, p: dict[str, Any]) -> dict[str, Any]:
    """Mesures du match ; `manque` dit pourquoi elles sont incomplètes (aucun pari dans ce cas)."""
    sd, se = serie(dom_matchs, True, jour, p["fenetre"]), serie(ext_matchs, False, jour, p["fenetre"])
    out: dict[str, Any] = {"n_dom": len(sd), "n_ext": len(se)}
    if len(sd) < p["min_matchs"] or len(se) < p["min_matchs"]:
        return {**out, "manque": f"moins de {p['min_matchs']} matchs au même lieu ({len(sd)} à domicile, {len(se)} à l'extérieur)"}
    c = [cote(cotes, "1x2", k) for k in ("1", "N", "2")] + [cote(cotes, "over_under_2.5", k) for k in ("plus", "moins")]
    if any(x is None for x in c):
        return {**out, "manque": "cotes BetPawa 1X2 ou plus/moins de 2,5 buts absentes"}
    a, b = _stats(sd), _stats(se)
    out.update({"h" + k: v for k, v in a.items()})
    out.update({"a" + k: v for k, v in b.items()})
    out.update({"dM": a["M"] - b["M"], "dC": a["C"] - b["C"], "SM": a["M"] + b["M"], "TOT": (a["M"] + a["C"] + b["M"] + b["C"]) / 2})
    s1, s2 = 1 / c[0] + 1 / c[1] + 1 / c[2], 1 / c[3] + 1 / c[4]
    out.update({"p1": (1 / c[0]) / s1, "pN": (1 / c[1]) / s1, "pO": (1 / c[3]) / s2})
    return out


def predicat(marche: str, issue: str) -> Callable[[int, int], bool]:
    """Ce qui fait gagner le pari (h = buts de l'équipe qui reçoit, a = de l'autre)."""
    if marche == "1x2":
        return {"1": lambda h, a: h > a, "N": lambda h, a: h == a, "2": lambda h, a: a > h}[issue]
    if marche == "double_chance":
        return {"1N": lambda h, a: h >= a, "N2": lambda h, a: a >= h, "12": lambda h, a: h != a}[issue]
    if marche == "cages_inviolees_domicile":
        return (lambda h, a: a == 0) if issue == "oui" else (lambda h, a: a > 0)
    if marche == "cages_inviolees_exterieur":
        return (lambda h, a: h == 0) if issue == "oui" else (lambda h, a: h > 0)
    r = re.fullmatch(r"over_under_(domicile_|exterieur_)?(\d\.5)", marche)
    if r:
        x, t = float(r.group(2)), {"": lambda h, a: h + a, "domicile_": lambda h, a: h, "exterieur_": lambda h, a: a}[r.group(1) or ""]
        return (lambda h, a: t(h, a) > x) if issue == "plus" else (lambda h, a: t(h, a) < x)
    r = re.fullmatch(r"handicap_(-?\d\.5)", marche)
    if r:
        x = float(r.group(1))
        return (lambda h, a: h + x > a) if issue == "domicile" else (lambda h, a: h + x < a)
    r = re.fullmatch(r"handicap_3issues_(-?\d)", marche)
    if r:
        x = int(r.group(1))
        return {"1": lambda h, a: h + x > a, "X": lambda h, a: h + x == a, "2": lambda h, a: h + x < a}[issue]
    r = re.fullmatch(r"dc_total_(\d\.5)", marche)
    if r:
        dc, ou = issue.split("|")
        f, g = predicat("double_chance", dc), predicat("over_under_" + r.group(1), ou)
        return lambda h, a: f(h, a) and g(h, a)
    raise ValueError(f"marché inconnu : {marche}|{issue}")


def gagne(marche: str, issue: str, h: int, a: int) -> bool:
    return bool(predicat(marche, issue)(h, a))


def _n(x: float) -> str:
    return f"{x:+g}".replace(".", ",").replace("-", "−")


def libelle(marche: str, issue: str, dom: str, ext: str) -> str:
    """Le pari en clair, avec les noms des équipes."""
    if marche == "1x2":
        return {"1": f"{dom} gagne", "N": "Match nul", "2": f"{ext} gagne"}[issue]
    if marche == "double_chance":
        return {"1N": f"{dom} ou nul", "N2": f"{ext} ou nul", "12": f"Pas de match nul ({dom} ou {ext})"}[issue]
    if marche.startswith("cages_inviolees_"):
        qui, autre = (dom, ext) if marche.endswith("domicile") else (ext, dom)
        return f"{qui} n'encaisse aucun but" if issue == "oui" else f"{autre} marque au moins un but"
    r = re.fullmatch(r"over_under_(domicile_|exterieur_)?(\d\.5)", marche)
    if r:
        qui = {"": "", "domicile_": f"{dom} : ", "exterieur_": f"{ext} : "}[r.group(1) or ""]
        txt = f"{'Plus' if issue == 'plus' else 'Moins'} de {r.group(2).replace('.', ',')} buts"
        return qui + (txt[0].lower() + txt[1:] if qui else txt)
    r = re.fullmatch(r"handicap_(-?\d\.5)", marche)
    if r:
        x = float(r.group(1))
        return f"{dom} handicap {_n(x)}" if issue == "domicile" else f"{ext} handicap {_n(-x)}"
    r = re.fullmatch(r"handicap_3issues_(-?\d)", marche)
    if r:
        x = int(r.group(1))
        return {"1": f"{dom} handicap {_n(x)} (3 issues)", "X": f"Nul handicap {_n(x)} (3 issues)", "2": f"{ext} handicap {_n(-x)} (3 issues)"}[issue]
    r = re.fullmatch(r"dc_total_(\d\.5)", marche)
    if r:
        dc, ou = issue.split("|")
        return f"{libelle('double_chance', dc, dom, ext)} et {'plus' if ou == 'plus' else 'moins'} de {r.group(1).replace('.', ',')} buts"
    return f"{marche} {issue}"


def cle(r: dict[str, Any]) -> str:
    return f"{r['marche']}|{r['issue']}"


def taux_etude(r: dict[str, Any]) -> float:
    return sum(r["etude"]["gagnes"]) / sum(r["etude"]["n"])


def condition_ok(v: float, op: str, s: float) -> bool:
    return v >= s - EPS if op == ">=" else v <= s + EPS


def competition(nom: Any, p: dict[str, Any]) -> str | None:
    """Clé de la compétition suivie par Sigma (`p["competitions"]` : clé -> début du nom dans l'archive), None si non suivie."""
    n = " ".join(str(nom or "").split())
    return next((k for k, debut in (p.get("competitions") or {}).items() if n.startswith(debut)), None)


def evaluer(dom_matchs: list[dict] | None, ext_matchs: list[dict] | None, jour: str, cotes: dict | None,
            p: dict[str, Any] | None = None) -> dict[str, Any]:
    """Décision pour un match : la PREMIÈRE règle remplie (ordre des paramètres). `statut` : retenu, ecarte ou donnees_insuffisantes."""
    p = p or charger_parametres()
    mes = mesures(dom_matchs, ext_matchs, jour, cotes, p)
    for i, r in enumerate(p["regles"]):
        if r["conditions"] and ("manque" in mes or not all(condition_ok(mes[k], op, s) for k, op, s in r["conditions"])):
            continue
        c = cote(cotes, r["marche"], r["issue"])
        if c is None or not (r["cote_min"] - EPS <= c <= r["cote_max"] + EPS):
            continue                                            # profil rempli mais cote hors fenêtre : on essaie la règle suivante
        return {"statut": "retenu", "regle": i, "marche": cle(r), "famille": r.get("famille"), "cote": c, "mesures": mes,
                "conditions": r["conditions"], "cote_max": r["cote_max"], "raisons": []}
    if "manque" in mes and all(r["conditions"] for r in p["regles"]):
        return {"statut": "donnees_insuffisantes", "mesures": mes, "cote": None, "raisons": [mes["manque"]]}
    return {"statut": "ecarte", "mesures": mes, "cote": None, "raisons": ["aucune règle n'est remplie avec sa cote"]}
