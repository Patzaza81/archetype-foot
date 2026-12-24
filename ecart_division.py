#!/usr/bin/env python3
"""Écart de division entre les deux équipes d'un match de coupe (Patrick, 23/12/2026 : « Le système doit pouvoir intégrer le paramètre de
l'écart de division entre les équipes »).

En coupe, les chiffres d'une équipe viennent de son championnat. Une équipe de 3e division qui y marque 2 buts par match n'en marquera pas 2 à
une équipe de 1re. Ce module ramène donc les scores passés des deux équipes au niveau de l'adversaire du jour, AVANT que les moteurs les lisent :
  équipe de la division supérieure : buts marqués x F^écart, buts encaissés / F^écart ; l'autre équipe : l'inverse.
F est mesuré, pas choisi : data/ecart_division/parametres.json, calculé sur 4 990 matchs de coupe réels (etudes/ecart_division_2026_12).
Les vrais scores restent dans buts_marques_reels / buts_encaisses_reels et sont ceux que les pages affichent.
Écart impossible à établir (division inconnue) : les scores sont retirés, le match n'est pas évalué (rien d'inventé).
Coupes continentales : clubs de pays différents, l'écart entre championnats n'est pas mesuré ici, rien n'est changé."""
import copy
import json
import math
import os
import re

from competitions_reintegrees import (DEUXIEMES_DIVISIONS, DIVISIONS_INFERIEURES, ZONES, _commence, _decoupe,
                                      historique_a_lire_en_championnat)

PARAMETRES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "ecart_division", "parametres.json")

# Divisions que les listes de precalcul.py et competitions_reintegrees.py ne donnent pas (noms de Matchendirect relevés d'août à décembre 2026).
NIVEAUX = {
    "Allemagne": {4: ("Regionalliga",)}, "Angleterre": {6: ("Ligue Nationale N/S",), 7: ("Non League Premier",), 8: ("Non Ligue Div. 1",)},
    "Argentine": {2: ("Primera Nacional",), 3: ("Tournoi Fédéral A",), 4: ("Torneo Federal B",)}, "Australie": {1: ("A-Ligue",)},
    "Autriche": {3: ("Regionalliga",), 4: ("Landesliga",)}, "Belgique": {3: ("Première Division Amateur",), 4: ("Deuxième Division Amateur",)},
    "Brésil": {3: ("Série C",), 4: ("Série D",)}, "Cameroun": {1: ("Elite One",), 2: ("Elite Deux",)},
    "Chili": {3: ("Segunda División",), 4: ("Tercera A",)}, "Chine": {1: ("Super Ligue",), 3: ("2. Ligue",)},
    "Croatie": {3: ("Deuxième NL",), 4: ("3. HNL",)}, "Danemark": {3: ("2e Division",), 4: ("3. Division",), 5: ("Denmarksserien",)},
    "Espagne": {4: ("Segunda Ligue RFEF",), 5: ("Tercera Division",)}, "Estonie": {3: ("Esiliiga B",)}, "Etats-Unis": {3: ("USL Ligue 1",)},
    "Finlande": {4: ("Kakkonen",), 5: ("Kolmonen",)}, "France": {4: ("National 2",), 5: ("National 3",), 6: ("Régional 1",)},
    "Grèce": {3: ("C Ethniki",)}, "Hongrie": {2: ("NB II",), 3: ("NB III",)}, "Irlande": {3: ("Ligue Senior",)},
    "Israël": {2: ("Leumit Ligue", "Liga Leumit"), 3: ("Liga Alef",), 4: ("B Ligue",)}, "Italie": {4: ("Serie D",), 5: ("Eccellenza",)},
    "Japon": {3: ("J3 Ligue",), 4: ("Ligue de Football du Japon",), 5: ("Régionale Ligue",)}, "Norvège": {3: ("2. Ligue",), 4: ("3. Ligue",)},
    "Pays-Bas": {3: ("Deuxième Division",), 4: ("3. Ligue",)}, "Pologne": {3: ("2. Ligue",), 4: ("3. Ligue",), 5: ("4. Ligue",)},
    "Portugal": {4: ("Campeonato de Portugal",)}, "Pérou": {3: ("Liga 3",)}, "Roumanie": {3: ("Liga III",)}, "Singapour": {1: ("S-Ligue",)},
    "République Tchèque": {3: ("3. Ligue",), 4: ("4ème Ligue",)}, "Slovaquie": {3: ("3. Liga",)}, "Slovénie": {3: ("3. SNL",)},
    "Suisse": {3: ("Promotion 1ère Ligue",), 4: ("1. Liga",), 5: ("2. Liga Interregional",)}, "Suède": {3: ("Division 1",), 4: ("Division 2",)},
    "Thaïlande": {3: ("3. Ligue",)}, "Turquie": {3: ("2. Ligue",), 4: ("3. Ligue",)}, "Écosse": {3: ("1. Ligue",), 4: ("2. Ligue",), 5: ("Football Ligue",)},
}
_F = None


def facteur():
    global _F
    if _F is None:
        with open(PARAMETRES, encoding="utf-8") as f: _F = float(json.load(f)["facteur_par_division"])
    return _F


def niveau(titre):
    """Division d'un championnat : 1 = la plus haute. None si elle n'est pas connue. Le nom connu le plus long l'emporte."""
    from precalcul import NIVEAUX_EUROPE_HOMMES, TOP_FLIGHT_UNIQUE_PAR_PAYS
    pays, comp = _decoupe(titre)
    if not comp or pays in ZONES: return None
    L = [(n, p) for n, P in NIVEAUX.get(pays, {}).items() for p in P]
    L += [(i, p) for i, P in enumerate((NIVEAUX_EUROPE_HOMMES.get(pays) or {}).get("paliers", ()), 1) for p in P]
    L += [(2, p) for p in DEUXIEMES_DIVISIONS.get(pays, ())] + [(3, p) for p in DIVISIONS_INFERIEURES.get(pays, ())]
    if TOP_FLIGHT_UNIQUE_PAR_PAYS.get(pays): L.append((1, TOP_FLIGHT_UNIQUE_PAR_PAYS[pays]))
    T = [(len(p), n) for n, p in L if _commence(comp, p)]
    return max(T)[1] if T else None


def _nu(titre):
    return re.sub(r" (Groupe|Girone|Group|Zone)\b.*$", "", " ".join(str(titre or "").split()))


def ecart(competition, lue_dom, lue_ext):
    """None : le paramètre ne s'applique pas. Sinon {"dom", "ext" : divisions, "championnats", "ecart" : division ext - division dom}
    (positif : l'équipe qui reçoit joue plus haut ; None : division inconnue)."""
    if not historique_a_lire_en_championnat(competition) or _decoupe(competition)[0] in ZONES or not lue_dom or not lue_ext: return None
    a, b = niveau(lue_dom), niveau(lue_ext)
    e = b - a if a and b else (0 if _nu(lue_dom) == _nu(lue_ext) else None)
    return {"dom": a, "ext": b, "championnats": [_decoupe(lue_dom)[1], _decoupe(lue_ext)[1]], "ecart": e}


def remet(buts, f):
    """Mêmes matchs, total ramené à somme x f, en buts entiers : réparti par cumul, des plus petits scores aux plus grands."""
    out, cumul, deja = [0] * len(buts), 0.0, 0
    for i in sorted(range(len(buts)), key=lambda i: (buts[i], i)):
        cumul += buts[i] * f
        q = math.floor(cumul + 0.5)
        out[i], deja = q - deja, q
    return out


def reels(m):
    """(buts marqués, buts encaissés) réellement joués : pour l'affichage."""
    return m.get("buts_marques_reels", m["buts_marques"]), m.get("buts_encaisses_reels", m["buts_encaisses"])


def corrige_matchs(matchs, f):
    """Corrige sur place les scores d'une équipe (f > 1 : elle joue plus haut que son adversaire), un lieu à la fois. Repart toujours des vrais scores."""
    for lieu in (True, False):
        L = [m for m in matchs or [] if bool(m.get("domicile")) is lieu and isinstance(m.get("buts_marques"), int) and isinstance(m.get("buts_encaisses"), int)]
        R = [reels(m) for m in L]
        for m, (bm, be), nm, ne in zip(L, R, remet([r[0] for r in R], f), remet([r[1] for r in R], 1 / f)):
            m.update(buts_marques_reels=bm, buts_encaisses_reels=be, buts_marques=nm, buts_encaisses=ne)


def applique(x, lue_dom, lue_ext):
    """Enregistrement de l'archive commune : pose x["ecart_division"] et corrige les scores lus par tous les moteurs. Rien à faire : x inchangé."""
    e = ecart(x.get("competition"), lue_dom, lue_ext)
    if e is None: return x
    x["ecart_division"] = e
    if e["ecart"] == 0: return x
    f = facteur() ** e["ecart"] if e["ecart"] is not None else None
    for bloc in (x, x.get("assemblage") or {}):
        for cle, g in (("equipe_dom", f), ("equipe_ext", 1 / f if f else None)):
            q = bloc.get(cle)
            if not isinstance(q, dict) or not isinstance(q.get("matchs"), list): continue
            if g: corrige_matchs(q["matchs"], g)
            else: q.update(matchs=[], statut="ABSENTE", raison="écart de division inconnu")
    if f is None: x["testable"] = False
    return x


def stats_corrigees(signaux, stats):
    """Même correction pour le moteur du pipeline, qui lit ses scores avant l'archive : copie de `stats`, l'original n'est pas touché."""
    out = dict(stats)
    for s in signaux:
        cd, ce = (s.get("domicile"), s.get("competition")), (s.get("exterieur"), s.get("competition"))
        a, b = stats.get(cd) or {}, stats.get(ce) or {}
        e = ecart(s.get("competition"), a.get("competition_lue"), b.get("competition_lue"))
        if e is None or e["ecart"] == 0: continue
        if e["ecart"] is None:
            out[cd] = out[ce] = {"raison_non_traite": "ecart_de_division_inconnu"}
            continue
        for cle, r, f in ((cd, a, facteur() ** e["ecart"]), (ce, b, facteur() ** -e["ecart"])):
            r = copy.deepcopy(r)
            for lieu, L in (("domicile", r.get("matchs_domicile_bruts") or []), ("exterieur", r.get("matchs_exterieur_bruts") or [])):
                for m in L: m.setdefault("domicile", lieu == "domicile")
                corrige_matchs(L, f)
                for k, c in (("gf_", "buts_marques"), ("ga_", "buts_encaisses")):
                    if L: r[k + lieu] = sum(m[c] for m in L) / len(L)
            out[cle] = r
    return out
