"""Moteur Trident (Patrick, 18/12/2026) : la méthode de l'étude des profils gagnants (docs/ETUDE_PROFILS.md) gérée comme un moteur.

Trois repères, comme les trois dents d'un trident, chacun validé sur une période que la recherche n'avait jamais vue :
  1. les PROFILS de match : deux mesures des équipes prises ensemble (parametres.json « profils ») ;
  2. les CHAMPIONNATS réguliers : un marché qui tient toute la saison dans un championnat (« championnats ») ;
  3. les ÉQUIPES FIABLES : l'équipe répète un marché à son lieu (80 % ou plus sur 5 matchs ou plus) et ce signal s'est déjà confirmé
     à chaque fois, au moins 4 fois. Jamais proposée seule (65 % seule) : elle sert de confirmation.
Un pari par match : le marché le plus précis. Deux repères ou plus sur le même marché = « Accord de sources » ; sinon la précision du repère
(« Fort » 80 % ou plus, « Bon » 75 à 79 %) ; moins de 75 % n'est jamais proposé. Cote BetPawa >= 1,26 exigée, figée avant le match.
Toutes les mesures n'utilisent que les matchs joués AVANT le match (anti-fuite de l'archive de test)."""
from __future__ import annotations

import json
import math
from bisect import bisect_left
from pathlib import Path
from typing import Any

RACINE = Path(__file__).resolve().parent.parent
PARAMETRES = Path(__file__).with_name("parametres.json")

# marché : (libellé, gagné ?, cote BetPawa (groupe, issue))
MARCHES: dict[str, tuple[str, Any, tuple[str, str]]] = {
    "1": ("Victoire domicile", lambda h, a: h > a, ("1x2", "1")),
    "2": ("Victoire extérieur", lambda h, a: a > h, ("1x2", "2")),
    "1N": ("Domicile ou nul", lambda h, a: h >= a, ("double_chance", "1N")),
    "N2": ("Extérieur ou nul", lambda h, a: h <= a, ("double_chance", "N2")),
    "12": ("Pas de match nul", lambda h, a: h != a, ("double_chance", "12")),
    "o15": ("Plus de 1,5 buts", lambda h, a: h + a >= 2, ("over_under_1.5", "plus")),
    "o25": ("Plus de 2,5 buts", lambda h, a: h + a >= 3, ("over_under_2.5", "plus")),
    "u25": ("Moins de 2,5 buts", lambda h, a: h + a <= 2, ("over_under_2.5", "moins")),
    "u35": ("Moins de 3,5 buts", lambda h, a: h + a <= 3, ("over_under_3.5", "moins")),
    "u45": ("Moins de 4,5 buts", lambda h, a: h + a <= 4, ("over_under_4.5", "moins")),
    "btts_oui": ("Les deux équipes marquent", lambda h, a: h > 0 and a > 0, ("btts", "Oui")),
    "btts_non": ("Les deux équipes ne marquent pas toutes les deux", lambda h, a: h == 0 or a == 0, ("btts", "Non")),
    "dom_1plus": ("Le domicile marque au moins 1 but", lambda h, a: h >= 1, ("over_under_domicile_0.5", "plus")),
    "dom_2plus": ("Le domicile marque 2 buts ou plus", lambda h, a: h >= 2, ("over_under_domicile_1.5", "plus")),
    "dom_moins15": ("Le domicile marque moins de 1,5 but", lambda h, a: h <= 1, ("over_under_domicile_1.5", "moins")),
    "dom_moins25": ("Le domicile marque moins de 2,5 buts", lambda h, a: h <= 2, ("over_under_domicile_2.5", "moins")),
    "ext_1plus": ("L'extérieur marque au moins 1 but", lambda h, a: a >= 1, ("over_under_exterieur_0.5", "plus")),
    "ext_2plus": ("L'extérieur marque 2 buts ou plus", lambda h, a: a >= 2, ("over_under_exterieur_1.5", "plus")),
    "ext_moins15": ("L'extérieur marque moins de 1,5 but", lambda h, a: a <= 1, ("over_under_exterieur_1.5", "moins")),
    "ext_moins25": ("L'extérieur marque moins de 2,5 buts", lambda h, a: a <= 2, ("over_under_exterieur_2.5", "moins")),
    "cs_dom_non": ("Le domicile encaisse au moins 1 but", lambda h, a: a >= 1, ("cages_inviolees_domicile", "non")),
    "cs_ext_non": ("L'extérieur encaisse au moins 1 but", lambda h, a: h >= 1, ("cages_inviolees_exterieur", "non")),
    "hdom15": ("Domicile +1,5 (ne perd pas par 2 buts)", lambda h, a: h - a >= -1, ("handicap_1.5", "domicile")),
    "hext15": ("Extérieur +1,5 (ne perd pas par 2 buts)", lambda h, a: a - h >= -1, ("handicap_-1.5", "exterieur")),
    "1N_u45": ("Domicile ou nul + moins de 4,5 buts", lambda h, a: h >= a and h + a <= 4, ("dc_total_4.5", "1N|moins")),
    "N2_o15": ("Extérieur ou nul + plus de 1,5 buts", lambda h, a: h <= a and h + a >= 2, ("dc_total_1.5", "N2|plus")),
    "12_o15": ("Pas de nul + plus de 1,5 buts", lambda h, a: h != a and h + a >= 2, ("dc_total_1.5", "12|plus")),
}
# repère « équipe » : f(buts marqués par l'équipe, buts encaissés par l'équipe), lu sur ses matchs à son lieu
_COMMUNS = {"o15": lambda m, e: m + e >= 2, "o25": lambda m, e: m + e >= 3, "u25": lambda m, e: m + e <= 2, "u35": lambda m, e: m + e <= 3,
            "u45": lambda m, e: m + e <= 4, "btts_oui": lambda m, e: m > 0 and e > 0, "btts_non": lambda m, e: m == 0 or e == 0, "12": lambda m, e: m != e}
EQUIPE = {
    True: {**_COMMUNS, "dom_1plus": lambda m, e: m >= 1, "dom_2plus": lambda m, e: m >= 2, "dom_moins25": lambda m, e: m <= 2, "dom_moins15": lambda m, e: m <= 1,
           "cs_dom_non": lambda m, e: e >= 1, "1N": lambda m, e: m >= e, "1": lambda m, e: m > e, "N2": lambda m, e: m <= e, "hdom15": lambda m, e: m - e >= -1},
    False: {**_COMMUNS, "ext_1plus": lambda m, e: m >= 1, "ext_2plus": lambda m, e: m >= 2, "ext_moins15": lambda m, e: m <= 1, "ext_moins25": lambda m, e: m <= 2,
            "cs_ext_non": lambda m, e: e >= 1, "N2": lambda m, e: m >= e, "2": lambda m, e: m > e, "1N": lambda m, e: m <= e, "hext15": lambda m, e: m - e >= -1},
}


def charger() -> dict[str, Any]:
    return json.loads(PARAMETRES.read_text(encoding="utf-8"))


def gagne(marche: str, h: int, a: int) -> bool:
    return bool(MARCHES[marche][1](h, a))


def cote(x: dict[str, Any], marche: str) -> float | None:
    g, i = MARCHES[marche][2]
    try:
        v = float(((x.get("cotes_betpawa") or {}).get(g) or {}).get(i))
    except (TypeError, ValueError):
        return None
    return v if v > 1 else None


# ---------------------------------------------------------------- mesures (mêmes définitions que l'étude, etude_profils/etude/construit.py)
def _stats(L: list[dict]) -> dict[str, float] | None:
    n = len(L)
    if not n:
        return None
    gf = [x["buts_marques"] for x in L]; ga = [x["buts_encaisses"] for x in L]; z = list(zip(gf, ga))
    pts = [3 if a > b else 1 if a == b else 0 for a, b in z]
    return dict(n=n, GF=sum(gf) / n, GA=sum(ga) / n, V=sum(a > b for a, b in z) / n, N=sum(a == b for a, b in z) / n, D=sum(a < b for a, b in z) / n,
                CS=sum(b == 0 for b in ga) / n, O25=sum(a + b >= 3 for a, b in z) / n, PPG=sum(pts) / n, PTS=sum(pts), DIFF=(sum(gf) - sum(ga)) / n)


class Championnats:
    """Moyenne de buts et part de victoires à domicile de chaque championnat, avec ses seuls matchs déjà joués avant le jour du match."""
    def __init__(self, archive: dict[str, dict], n_min: int = 10):
        self.n_min, self.par = n_min, {}
        for x in archive.values():
            s = x.get("score") or {}
            if s.get("buts_dom") is not None and x.get("competition") and x.get("date"):
                self.par.setdefault(x["competition"], []).append((x["date"], int(s["buts_dom"]), int(s["buts_ext"])))
        for L in self.par.values():
            L.sort()
        self._dates = {k: [d for d, _, _ in L] for k, L in self.par.items()}
        self._cumul = {}
        for k, L in self.par.items():
            b = v = 0; cb, cv = [0], [0]
            for _, h, a in L:
                b += h + a; v += h > a; cb.append(b); cv.append(v)
            self._cumul[k] = (cb, cv)

    def avant(self, competition: str, date: str) -> tuple[float, float]:
        if competition not in self.par:
            return math.nan, math.nan
        n = bisect_left(self._dates[competition], date)
        if n < self.n_min:
            return math.nan, math.nan
        cb, cv = self._cumul[competition]
        return cb[n] / n, cv[n] / n


def mesures(x: dict[str, Any], champ: Championnats, n_min: int = 4) -> dict[str, float] | None:
    """Mesures du match, ou None si une équipe a moins de n_min matchs au même lieu."""
    md, me = (x.get("equipe_dom") or {}).get("matchs") or [], (x.get("equipe_ext") or {}).get("matchs") or []
    hd, ae = _stats([m for m in md if m["domicile"]]), _stats([m for m in me if not m["domicile"]])
    if not hd or not ae or hd["n"] < n_min or ae["n"] < n_min:
        return None
    td, te = _stats(md), _stats(me)
    f5d = _stats(sorted(md, key=lambda m: m["date"])[-5:])
    r = {"h_" + k: v for k, v in hd.items()} | {"a_" + k: v for k, v in ae.items()}
    r |= {"td_DIFF": td["DIFF"], "te_DIFF": te["DIFF"], "f5d_PPG": f5d["PPG"], "ecart_pts": td["PTS"] - te["PTS"],
          "att_dom": hd["GF"] + ae["GA"], "att_ext": ae["GF"] + hd["GA"], "somme_encaisses": hd["GA"] + ae["GA"]}
    r["total_croise"] = r["att_dom"] + r["att_ext"]; r["ecart_croise"] = r["att_dom"] - r["att_ext"]
    r["ch_buts"], r["ch_vdom"] = champ.avant(x.get("competition") or "", x.get("date") or "")
    return r


def _vrai(v: float, sens: str, seuil: float) -> bool:
    return v == v and (v >= seuil if sens == ">=" else v <= seuil)        # mesure inconnue (NaN) : condition non remplie


# ---------------------------------------------------------------- repère 3 : équipes fiables
def signaux_passes(archive: dict[str, dict], P: dict[str, Any]) -> dict[tuple, list[tuple[str, bool]]]:
    """(équipe, lieu, marché) -> [(date, confirmé ?)] : chaque match terminé où l'équipe était signalée AVANT le match."""
    F = P["equipe_fiable"]; out: dict[tuple, list] = {}
    for x in archive.values():
        s = x.get("score") or {}
        if s.get("buts_dom") is None:
            continue
        h, a = int(s["buts_dom"]), int(s["buts_ext"])
        for cle, lieu, mm, ee in (("equipe_dom", True, h, a), ("equipe_ext", False, a, h)):
            eq = x.get(cle) or {}; hist = [m for m in eq.get("matchs") or [] if m["domicile"] == lieu]
            if len(hist) < F["n_min"]:
                continue
            for k, f in EQUIPE[lieu].items():
                if sum(bool(f(m["buts_marques"], m["buts_encaisses"])) for m in hist) / len(hist) >= F["taux_min"]:
                    out.setdefault((eq.get("url_equipe") or eq.get("nom"), lieu, k), []).append((x["date"], bool(f(mm, ee))))
    return out


def equipes_fiables(x: dict[str, Any], passe: dict[tuple, list], P: dict[str, Any]) -> list[dict[str, Any]]:
    F = P["equipe_fiable"]; out = []
    for cle, lieu, nom in (("equipe_dom", True, x.get("domicile")), ("equipe_ext", False, x.get("exterieur"))):
        eq = x.get(cle) or {}; hist = [m for m in eq.get("matchs") or [] if m["domicile"] == lieu]
        if len(hist) < F["n_min"]:
            continue
        for k, f in EQUIPE[lieu].items():
            ok = sum(bool(f(m["buts_marques"], m["buts_encaisses"])) for m in hist)
            if ok / len(hist) < F["taux_min"]:
                continue
            avant = [v for d, v in passe.get((eq.get("url_equipe") or eq.get("nom"), lieu, k), []) if d < x["date"]]
            if len(avant) >= F["confirmations_min"] and all(avant):
                out.append({"marche": k, "repere": "equipe", "precision": P["precision_equipe_seule"],
                            "texte": f"{nom} : {ok} sur {len(hist)} {'à domicile' if lieu else 'à l’extérieur'}, signal déjà confirmé {len(avant)} fois sur {len(avant)}"})
    return out


# ---------------------------------------------------------------- évaluation d'un match
def evaluer(x: dict[str, Any], champ: Championnats, passe: dict[tuple, list], P: dict[str, Any]) -> dict[str, Any] | None:
    """-> {"mesures", "sources": [...], "pari": {...} ou None} ; None si moins de n_min matchs au même lieu."""
    r = mesures(x, champ, P["n_min_lieu"])
    if r is None:
        return None
    sources = [{"marche": p["marche"], "repere": "profil", "precision": p["precision"], "texte": p["texte"]}
               for p in P["profils"] if all(_vrai(r.get(m, math.nan), s, v) for m, s, v in p["conditions"])]
    sources += [{"marche": c["marche"], "repere": "championnat", "precision": c["precision"], "texte": f"{c['competition']} : ce marché tient toute la saison"}
                for c in P["championnats"] if c["competition"] == x.get("competition")]
    sources += equipes_fiables(x, passe, P)
    par: dict[str, list] = {}
    for s in sources:
        c = cote(x, s["marche"])
        if c is not None and c >= P["cote_min"]:
            par.setdefault(s["marche"], []).append(s)
    Q, candidats = P["paliers"], []
    for k, S in par.items():
        if len(S) >= Q["accord_sources_min"]:
            prec, palier = P["precision_accord"], "Accord de sources"
        else:
            prec = S[0]["precision"]; palier = "Fort" if prec >= Q["fort_min"] else "Bon" if prec >= Q["bon_min"] else None
        if S[0]["repere"] == "equipe" and len(S) == 1:
            palier = None                                       # une équipe fiable seule n'est jamais proposée
        if palier:
            candidats.append({"marche": k, "libelle": MARCHES[k][0], "cote": cote(x, k), "precision": prec, "palier": palier,
                              "sources": S, "accord": len(S) >= Q["accord_sources_min"]})
    candidats.sort(key=lambda p: (-p["precision"], -len(p["sources"])))          # le plus précis (précisions mesurées sur la période de contrôle)
    return {"mesures": {k: (round(v, 3) if v == v else None) for k, v in r.items()}, "sources": sources, "pari": candidats[0] if candidats else None,
            "autres": candidats[1:]}
