"""Contrôles de fiabilité du distributeur (30/12/2026) : règlement identique, ordre contre cotes, mélange des marchés, effet de la cote minimale.
Résultats commentés dans docs/DISTRIBUTEUR.md. AUDIT_DONNEES = dossier des données de validation.py (base.pkl, p_es.pkl, p_cr*.pkl)."""
import glob
import json
import os
import pickle
import sys
from collections import Counter, defaultdict

ICI = os.path.dirname(os.path.abspath(__file__))
RACINE = os.path.join(ICI, "..", "..")
sys.path.insert(0, RACINE)
from distributeur import regle as R  # noqa: E402
from distributeur import suivi as S  # noqa: E402
from moteur_moteurs import marches as MK  # noqa: E402
from moteur_moteurs import regle as RM  # noqa: E402

D = os.environ["AUDIT_DONNEES"]
NOM = {"Catégories": "Analyse Verdict – onglet Catégories", "Robustes": "Pat sélection – Robustes"}
P = R.charger()
RANG = R.rangs(P)


def m(L):
    n, g = len(L), sum(map(bool, L))
    return f"{g}/{n} = {100 * g / n:.1f} %" if n else "0"


assez = lambda k, c: bool(c) and c >= RM.cote_min_de(P, k[1]) - 1e-9
base = pickle.load(open(os.path.join(D, "base.pkl"), "rb"))
saison = [int(x["saison"]) for x in base]
H = []
for f in [os.path.join(D, "p_es.pkl"), *sorted(glob.glob(os.path.join(D, "p_cr*.pkl")))]:
    H += [(i, (NOM.get(s, s), MK.canon(mk)), c, bool(g)) for s, i, mk, c, g in pickle.load(open(f, "rb"))]
H = [h for h in H if h[1] in RANG]
print("règlement ancien :", len(H), "paris,", sum(bool(MK.gagne(k[1], base[i]["h"], base[i]["a"])) != g for i, k, c, g in H), "écart(s)")
avant = json.load(open(os.path.join(RACINE, "data", "distribution", "avant_ouverture.json"), encoding="utf-8"))["paris"]
print("règlement des paris gelés :", len(avant), "paris,", sum(bool(MK.gagne(p["marche"], *p["score"])) != p["gagne"] for p in avant), "écart(s)")

M = defaultdict(dict)
for i, k, c, g in H:
    if assez(k, c) and 2017 <= saison[i] <= 2020:
        M[i].setdefault(k, (c, g))
X = [d for d in M.values() if len({k[1] for k in d}) > 1]
print("2017-2020, plusieurs paris possibles : choisi", m([d[min(d, key=RANG.get)][1] for d in X]), "| dernier rang", m([d[max(d, key=RANG.get)][1] for d in X]),
      "| plus grosse cote", m([max(d.values(), key=lambda t: t[0])[1] for d in X]))
par_marche, reel = defaultdict(list), Counter(p["marche"] for p in avant)
for d in M.values():
    k = min(d, key=RANG.get)
    par_marche[k[1]].append(d[k][1])
print("2017-2020 au mélange de marchés des paris gelés : %.1f %%" % (100 * sum(reel[k] / len(avant) * sum(v) / len(v) for k, v in par_marche.items())))
sous = defaultdict(list)
for i, k, c, g in H:
    if c and not assez(k, c) and saison[i] <= 2020:
        sous[k].append(g)
print("anciennes saisons, sous la cote minimale :", {k: m(v) for k, v in sous.items()})
scores, sous = RM.scores(), defaultdict(list)
for p in S.lire_sources(P):
    k = (p["source"], p["marche"])
    if k in RANG and p["cote"] and not assez(k, p["cote"]) and str(p["match_id"]) in scores:
        sous[k].append(MK.gagne(k[1], *scores[str(p["match_id"])]))
print("paris gelés sous la cote minimale :", {k: m(v) for k, v in sous.items()})
