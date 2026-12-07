"""Cote BetPawa ESTIMÉE des combinés 1X d'Élites, pour l'étude sur Football-Data (qui n'a pas ces combinés).

Méthode (07/12/2026, demande de Patrick : cote du combiné 1,26 ou plus) :
- probabilités du marché sans marge à partir des cotes 1X2 et plus/moins de 2,5 ;
- deux intensités de Poisson (buts du domicile, de l'extérieur) ajustées à ces probabilités (victoire domicile, victoire extérieur, plus de 2,5) ;
- probabilité du combiné tirée de la grille des scores ; cote BetPawa estimée = FACTEUR / probabilité.
Calibrage (`calibrer()`) sur l'archive ARCHETYPE, où BetPawa donne à la fois 1X2, plus/moins de 2,5 et les combinés : facteur médian
0,9098 (1X et plus de 1,5, 2 406 matchs) et 0,9204 (1X et moins de 4,5, 2 396 matchs) ; la décision « cote 1,26 ou plus » est la même que
sur la vraie cote BetPawa dans 97,5 % et 98,3 % des matchs. En production, c'est la VRAIE cote BetPawa du combiné qui est exigée.
"""
from __future__ import annotations

from typing import Any

import numpy as np

FACTEUR = {"dc_plus_1_5": 0.9098, "dc_moins_4_5": 0.9204}
# Marchés à règle de conditions (07/12/2026) : cote estimée = exp(alpha + beta × ln(probabilité)), droite ajustée sur l'archive ARCHETYPE
# (cotes BetPawa réelles, cotes aberrantes de plus de 25 % écartées) ; décision « 1,26 ou plus » identique à la vraie cote dans 97-98 % des matchs.
CALAGE = {"double_chance_1x": (-0.0654, -0.9585),    # handicap +0,5 domicile (2 450 matchs, accord 97,7 %)
          "moins_3_5": (-0.0611, -1.0317),           # moins de 3,5 buts (2 731 matchs, accord 97,1 %)
          "double_chance_x2": (-0.0184, -0.8714)}     # double chance X2 (2 739 matchs, accord 97,8 %)
_G = np.arange(11)
_H, _A = np.meshgrid(_G, _G, indexing="ij")


def _pmf(lam: float) -> np.ndarray:
    from scipy.stats import poisson
    return poisson.pmf(_G, lam)


def probabilites(lh: float, la: float) -> dict[str, float]:
    M = np.outer(_pmf(lh), _pmf(la))
    return {"H": float(M[_H > _A].sum()), "A": float(M[_H < _A].sum()), "O25": float(M[_H + _A >= 3].sum()),
            "dc_plus_1_5": float(M[(_H >= _A) & (_H + _A >= 2)].sum()), "dc_moins_4_5": float(M[(_H >= _A) & (_H + _A <= 4)].sum()),
            "double_chance_1x": float(M[_H >= _A].sum()), "moins_3_5": float(M[_H + _A <= 3].sum()), "double_chance_x2": float(M[_H <= _A].sum())}


def ajuster(c1: Any, cn: Any, c2: Any, cplus25: Any = None, cmoins25: Any = None) -> dict[str, float] | None:
    """Probabilités du modèle de Poisson ajusté aux cotes ; None si les cotes 1X2 manquent."""
    from scipy.optimize import minimize
    try:
        c1, cn, c2 = float(c1), float(cn), float(c2)
    except (TypeError, ValueError):
        return None
    if min(c1, cn, c2) <= 1:
        return None
    s = 1 / c1 + 1 / cn + 1 / c2
    p1, p2 = (1 / c1) / s, (1 / c2) / s
    po = None
    try:
        if float(cplus25) > 1 and float(cmoins25) > 1:
            po = (1 / float(cplus25)) / (1 / float(cplus25) + 1 / float(cmoins25))
    except (TypeError, ValueError):
        po = None

    def ecart(x: np.ndarray) -> float:
        p = probabilites(*np.exp(x))
        r = (p["H"] - p1) ** 2 + (p["A"] - p2) ** 2
        return r + ((p["O25"] - po) ** 2 if po is not None else 0.0)
    x = minimize(ecart, np.log([1.5, 1.0]), method="Nelder-Mead", options={"xatol": 1e-4, "fatol": 1e-9}).x
    return probabilites(*np.exp(x))


def cote_estimee(marche: str, c1: Any, cn: Any, c2: Any, cplus25: Any = None, cmoins25: Any = None) -> float | None:
    p = ajuster(c1, cn, c2, cplus25, cmoins25)
    if not p or p[marche] <= 0:
        return None
    if marche in CALAGE:
        a, b = CALAGE[marche]
        return round(float(np.exp(a + b * np.log(p[marche]))), 4)
    return round(FACTEUR[marche] / p[marche], 4)


def calibrer() -> dict[str, Any]:
    """Recalcule les facteurs sur l'archive ARCHETYPE (information ; les constantes ci-dessus ne changent pas toutes seules)."""
    from . import suivi
    R: dict[str, list] = {k: [] for k in FACTEUR}
    for m in suivi.charger_matchs(avec_futurs=False):
        c = m.get("cotes") or {}
        x, ou = c.get("1x2") or {}, c.get("over_under_2.5") or {}
        p = ajuster(x.get("1"), x.get("N"), x.get("2"), ou.get("plus"), ou.get("moins"))
        if not p:
            continue
        for k in FACTEUR:
            v = suivi.COTE_COMBINE[k](m)
            if v:
                R[k].append((p[k], v))
    out = {}
    for k, L in R.items():
        a = np.array(L)
        f = float(np.median(a[:, 0] * a[:, 1]))
        est, vrai = f / a[:, 0], a[:, 1]
        out[k] = {"matchs": len(L), "facteur": round(f, 4), "accord_126": round(float(((est >= 1.26) == (vrai >= 1.26)).mean()), 4)}
    return out


if __name__ == "__main__":
    print(calibrer())
