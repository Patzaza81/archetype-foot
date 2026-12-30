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


def m(L):
    n, g = len(L), sum(map(bool, L))
    return f"{g}/{n} = {100 * g / n:.1f} %" if n else "0"


rang = lambda k, c: R.specialiste({"source": k[0], "marche": k[1], "cote": c}, P)
ELITES = next(i for i, s in enumerate(P["specialistes"]) if "cote_max_exclue" in s)              # victoire à domicile d'Élites sous 1,26
base = pickle.load(open(os.path.join(D, "base.pkl"), "rb"))
saison = [int(x["saison"]) for x in base]
H = []
for f in [os.path.join(D, "p_es.pkl"), *sorted(glob.glob(os.path.join(D, "p_cr*.pkl")))]:
    H += [(i, (NOM.get(s, s), MK.canon(mk)), c, bool(g)) for s, i, mk, c, g in pickle.load(open(f, "rb"))]
H = [(i, k, c, g, r) for i, k, c, g in H if (r := rang(k, c)) is not None]
print("règlement ancien :", len(H), "paris,", sum(bool(MK.gagne(k[1], base[i]["h"], base[i]["a"])) != g for i, k, c, g, r in H), "écart(s)")
avant = json.load(open(os.path.join(RACINE, "data", "distribution", "avant_ouverture.json"), encoding="utf-8"))["paris"]
print("règlement des paris gelés :", len(avant), "paris,", sum(bool(MK.gagne(p["marche"], *p["score"])) != p["gagne"] for p in avant), "écart(s)")

def plus_grosse(d):
    """Réussite moyenne des paris à la plus grosse cote du match (plusieurs en cas d'égalité : moyenne, jamais le meilleur après coup)."""
    c = max(v[0] for v in d.values())
    L = [v[1] for v in d.values() if v[0] > c - 1e-9]
    return sum(L) / len(L)


# plusieurs paris possibles : le choix du distributeur contre la cote
M = defaultdict(dict)
for i, k, c, g, r in H:
    if 2017 <= saison[i] <= 2020:
        M[i][r] = (c, g, k[1])
for nom, sans in (("sans Élites sous 1,26", {ELITES}), ("avec", set())):
    N = [{r: v for r, v in d.items() if r not in sans} for d in M.values()]
    X = [d for d in N if len({v[2] for v in d.values()}) > 1]
    print("2017-2020", nom, ": un par match", m([d[min(d)][1] for d in N if d]), "| plusieurs paris possibles : choisi", m([d[min(d)][1] for d in X]),
          "| dernier rang", m([d[max(d)][1] for d in X]), "| plus grosse cote : %.1f %%" % (100 * sum(plus_grosse(d) for d in X) / len(X)))
par_marche, reel = defaultdict(list), Counter(p["marche"] for p in avant)
for d in M.values():
    par_marche[d[min(d)][2]].append(d[min(d)][1])
print("2017-2020 au mélange de marchés des paris gelés : %.1f %%" % (100 * sum(reel[k] / len(avant) * sum(v) / len(v) for k, v in par_marche.items())))

# Élites, victoire à domicile sous 1,26
E = [(saison[i], c, g, i) for i, k, c, g, r in H if r == ELITES]
print("\nÉlites sous 1,26, par période :", {f"{a}-{b}": m([g for y, c, g, i in E if a <= y <= b]) for a, b in ((2005, 2008), (2009, 2012), (2013, 2016), (2017, 2020), (2021, 2025))})
print("par tranche de cote (2005-2020) :", {f"{a}-{b}": m([g for y, c, g, i in E if a <= c < b and y <= 2020]) for a, b in ((1, 1.1), (1.1, 1.15), (1.15, 1.2), (1.2, 1.26))})
passe = lambda i: R.soutenu(MK.au_meme_lieu("1", base[i]["dom_matchs"], base[i]["ext_matchs"]), P)
T = {q: [g for y, c, g, i in E if y <= 2020 and passe(i) is q] for q in (True, False)}
print("contrôle au même lieu (2005-2020) : passe", m(T[True]), "| écarté", m(T[False]))
autres = [(d[ELITES][1], d[min(r for r in d if r != ELITES)][1]) for d in M.values() if ELITES in d and len(d) > 1]
print("matchs 2017-2020 où Élites remplace un autre pari : Élites", m([a for a, _ in autres]), "| pari remplacé", m([b for _, b in autres]))

from pat_selection.suivi import charger_archive  # noqa: E402
A, scores = {str(x.get("match_id")): x for x in charger_archive().values()}, RM.scores()
sources = S.lire_sources(P)
C = R.candidats(sources, P)
G = [p for p in sources if R.specialiste(p, P) == ELITES and str(p["match_id"]) in scores]
g = lambda p: MK.gagne(p["marche"], *scores[str(p["match_id"])])
print("paris gelés, Élites sous 1,26 :", m([g(p) for p in G]), "| publiés par le distributeur :", m([p["gagne"] for p in avant if R.specialiste(p, P) == ELITES]))
print("paris gelés, au total :", m([p["gagne"] for p in avant]), "| sans Élites sous 1,26 :", m([g(c) for k, L in C.items() if k in A and k in scores and P["avant_ouverture_depuis"] <= str(A[k]["date"]) < P["ouverture"]
      and (c := R.choisir(A[k], [c for c in L if c["rang"] != ELITES], P))]))
print("doublons :", R.doublons(avant))
