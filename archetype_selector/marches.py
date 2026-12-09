# -*- coding: utf-8 -*-
"""Normalisation des marchés : chaque moteur nomme ses paris à sa façon (« cage_dom_non », « over_under_exterieur_0.5|plus »,
« handicap_0.5|domicile », « double_chance_1x »…). Deux paris sont le MÊME pari quand ils gagnent exactement sur les mêmes scores.
La signature d'un marché est l'ensemble des scores gagnants (h, a) de 0-0 à 10-10, codé en entier (bit h*11+a).
Aucun moteur n'est importé : les grammaires sont réécrites ici et vérifiées contre les moteurs par les tests."""
from __future__ import annotations

import re
from functools import lru_cache
from typing import Callable

N = 11                                    # scores 0..10 pour chaque équipe
SCORES = [(h, a) for h in range(N) for a in range(N)]
Pred = Callable[[int, int], bool]


def signature(f: Pred) -> int:
    s = 0
    for k, (h, a) in enumerate(SCORES):
        if f(h, a):
            s |= 1 << k
    return s


def gagne_sig(sig: int, h: int, a: int) -> bool:
    """Le pari de signature `sig` est-il gagné avec ce score ? (au-delà de 10 buts, ramené à 10 : aucun marché étudié ne distingue 10 et 11)"""
    return bool(sig >> (min(h, N - 1) * N + min(a, N - 1)) & 1)


# ---------------------------------------------------------------- noms d'Analyse Verdict / Catégories / Best sélection
def _verdict_simple(m: str) -> Pred | None:
    base = {"1": lambda h, a: h > a, "N": lambda h, a: h == a, "2": lambda h, a: a > h, "1N": lambda h, a: h >= a, "N2": lambda h, a: a >= h,
            "12": lambda h, a: h != a, "btts_oui": lambda h, a: h > 0 and a > 0, "btts_non": lambda h, a: h == 0 or a == 0,
            "cage_dom_oui": lambda h, a: a == 0, "cage_dom_non": lambda h, a: a > 0, "cage_ext_oui": lambda h, a: h == 0, "cage_ext_non": lambda h, a: h > 0}
    if m in base:
        return base[m]
    r = re.fullmatch(r"(total|dom|ext)_(plus|moins)_(\d+\.5)", m)
    if r:
        t = {"total": lambda h, a: h + a, "dom": lambda h, a: h, "ext": lambda h, a: a}[r.group(1)]; x = float(r.group(3))
        return (lambda h, a: t(h, a) > x) if r.group(2) == "plus" else (lambda h, a: t(h, a) < x)
    return None


def _verdict(m: str) -> Pred | None:
    parts = [_verdict_simple(p) for p in m.split("&")]
    if not parts or any(p is None for p in parts):
        return None
    return lambda h, a: all(p(h, a) for p in parts)


# ---------------------------------------------------------------- clés BetPawa « marché|issue » (Sigma, Omega, Sigma Europe)
def _betpawa(cle: str) -> Pred | None:
    if "|" not in cle:
        return None
    k, s = cle.split("|", 1)
    if k == "1x2":
        return {"1": lambda h, a: h > a, "N": lambda h, a: h == a, "X": lambda h, a: h == a, "2": lambda h, a: a > h}.get(s)
    if k == "double_chance":
        return {"1N": lambda h, a: h >= a, "1X": lambda h, a: h >= a, "N2": lambda h, a: a >= h, "X2": lambda h, a: a >= h, "12": lambda h, a: h != a}.get(s)
    if k == "btts":
        return {"Oui": lambda h, a: h > 0 and a > 0, "oui": lambda h, a: h > 0 and a > 0, "Non": lambda h, a: h == 0 or a == 0, "non": lambda h, a: h == 0 or a == 0}.get(s)
    if k == "pair_impair":
        return {"pair": lambda h, a: (h + a) % 2 == 0, "impair": lambda h, a: (h + a) % 2 == 1}.get(s)
    if k == "cages_inviolees_domicile":
        return {"oui": lambda h, a: a == 0, "non": lambda h, a: a > 0}.get(s)
    if k == "cages_inviolees_exterieur":
        return {"oui": lambda h, a: h == 0, "non": lambda h, a: h > 0}.get(s)
    r = re.fullmatch(r"over_under_(domicile_|exterieur_)?(\d+\.5)", k)
    if r:
        t = {"": lambda h, a: h + a, "domicile_": lambda h, a: h, "exterieur_": lambda h, a: a}[r.group(1) or ""]; x = float(r.group(2))
        return {"plus": lambda h, a: t(h, a) > x, "moins": lambda h, a: t(h, a) < x}.get(s)
    r = re.fullmatch(r"handicap_(-?\d+\.5)", k)
    if r:
        x = float(r.group(1))
        return {"domicile": lambda h, a: h + x > a, "exterieur": lambda h, a: h + x < a}.get(s)
    r = re.fullmatch(r"handicap_3issues_(-?\d+)", k)
    if r:
        x = int(r.group(1))
        return {"1": lambda h, a: h + x > a, "X": lambda h, a: h + x == a, "N": lambda h, a: h + x == a, "2": lambda h, a: h + x < a}.get(s)
    r = re.fullmatch(r"(dc|1x2)_total_(\d+\.5)", k)
    if r and "|" in s:
        p, q = s.split("|", 1)
        f, g = _betpawa(("double_chance|" if r.group(1) == "dc" else "1x2|") + p), _betpawa(f"over_under_{r.group(2)}|{q}")
        return None if f is None or g is None else (lambda h, a: f(h, a) and g(h, a))
    r = re.fullmatch(r"(dc|1x2)_btts", k)
    if r and "|" in s:
        p, q = s.split("|", 1)
        f, g = _betpawa(("double_chance|" if r.group(1) == "dc" else "1x2|") + p), _betpawa(f"btts|{q}")
        return None if f is None or g is None else (lambda h, a: f(h, a) and g(h, a))
    return None


# ---------------------------------------------------------------- Élites
_ELITES = {"victoire_domicile": lambda h, a: h > a, "plus_1_5": lambda h, a: h + a >= 2,
           "dc_moins_4_5": lambda h, a: h >= a and h + a <= 4, "double_chance_1x": lambda h, a: h >= a}


def predicat(marche: str) -> Pred | None:
    """Fonction (h, a) -> gagné pour n'importe quel nom de marché connu d'un moteur ARCHETYPE ; None si inconnu."""
    if marche in _ELITES:
        return _ELITES[marche]
    return _betpawa(marche) if "|" in marche else _verdict(marche)


@lru_cache(maxsize=None)
def sig_de(marche: str) -> int | None:
    f = predicat(marche)
    return None if f is None else signature(f)


# ---------------------------------------------------------------- nom canonique (lisible) d'une signature
_SIMPLES = ["1", "N", "2", "1N", "N2", "12", "btts_oui", "btts_non", "cage_dom_oui", "cage_dom_non", "cage_ext_oui", "cage_ext_non"] + \
    [f"{t}_{s}_{x}.5" for t in ("total", "dom", "ext") for s in ("plus", "moins") for x in range(0, 6)]
_COMBOS = [f"{r}&{q}" for r in ("1", "N", "2", "1N", "N2", "12") for q in ["btts_oui", "btts_non"] + [f"total_{s}_{x}.5" for s in ("plus", "moins") for x in range(1, 5)]]
LIBELLES_SIMPLES = {"1": "Victoire domicile", "N": "Match nul", "2": "Victoire extérieur", "1N": "Domicile ou nul (1X)", "N2": "Nul ou extérieur (X2)",
                    "12": "Pas de match nul (12)", "btts_oui": "Les deux équipes marquent", "btts_non": "Une équipe au moins ne marque pas",
                    "cage_dom_oui": "Le domicile n'encaisse pas", "cage_dom_non": "L'extérieur marque", "cage_ext_oui": "L'extérieur n'encaisse pas",
                    "cage_ext_non": "Le domicile marque"}
_CANON: dict[int, str] = {}
for _m in _SIMPLES + _COMBOS:
    _s = sig_de(_m)
    if _s is not None:
        _CANON.setdefault(_s, _m)


def canonique(sig: int, defaut: str) -> str:
    """Nom commun de la signature (vocabulaire d'Analyse Verdict quand il existe, sinon le nom d'origine)."""
    return _CANON.get(sig, defaut)


def libelle(canon: str) -> str:
    if canon in LIBELLES_SIMPLES:
        return LIBELLES_SIMPLES[canon]
    r = re.fullmatch(r"(total|dom|ext)_(plus|moins)_(\d+)\.5", canon)
    if r:
        qui = {"total": "dans le match", "dom": "pour le domicile", "ext": "pour l'extérieur"}[r.group(1)]
        return f"{'Plus' if r.group(2) == 'plus' else 'Moins'} de {r.group(3)},5 buts {qui}"
    if "&" in canon:
        return " et ".join(libelle(p) for p in canon.split("&"))
    return canon


def disjoints(s1: int, s2: int) -> bool:
    """Aucun score ne fait gagner les deux paris : ils se contredisent."""
    return (s1 & s2) == 0
