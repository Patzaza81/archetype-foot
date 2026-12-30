"""Choix et vérification des spécialistes du distributeur sur les anciennes saisons (30/12/2026).

Base : 156 549 matchs de championnat, 2005 à 2026 (`etudes/audit_2026_12/base.py`, cotes de type BetPawa reconstruites). Les règles de
production des quatre sources sont rejouées avec les seuls matchs déjà joués à la date de chaque match.
Chaque source n'est jugée que sur des saisons que ses règles n'avaient jamais vues :
  Sigma et Élites (réglés sur 2021-2026)     : 2005-2012 puis 2013-2020
  Catégories (intervalles cherchés jusqu'en 2016) : 2017-2020 puis 2021-2025
  Robustes (matrice qui ne lit que le passé ; ses limites ont été fixées en décembre 2026 au vu de 2012-2026 : pas de période vierge) : 2012-2018, 2019-2025
Admis : plus de 70 % sur les DEUX périodes et borne basse de Wilson à 95 % au-dessus de 70 % sur les deux réunies.

Ordre : audit_2026_12/base.py, audit_2026_12/rejeu_es.py, rejeu_categories_robustes.py 0 1, puis ce fichier (AUDIT_DONNEES = dossier des données)."""
import glob
import json
import os
import pickle
import sys
from collections import defaultdict

ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ICI, "..", ".."))
from moteur_moteurs import marches as MK  # noqa: E402
from moteur_moteurs import regle as RM  # noqa: E402

D = os.environ["AUDIT_DONNEES"]
CFG = json.load(open(os.path.join(ICI, "..", "..", "config", "distributeur.json"), encoding="utf-8"))
NOM = {"Catégories": "Analyse Verdict – onglet Catégories", "Robustes": "Pat sélection – Robustes"}
PERIODES = {"Sigma": ((2005, 2012), (2013, 2020)), "Élites": ((2005, 2012), (2013, 2020)), "Catégories": ((2017, 2020), (2021, 2025)), "Robustes": ((2012, 2018), (2019, 2025))}

# Victoire à domicile d'Élites : validée par le moteur à toute cote sous 1,40. Sous 1,26, elle est jugée à part (Patrick, 30/12/2026).
SANS_COTE_MIN = {("Élites", "1")}


def mesure(L):
    n, g = len(L), sum(bool(x["gagne"]) for x in L)
    if not n:
        return {"paris": 0}
    return {"paris": n, "gagnes": g, "reussite": round(g / n, 4), "borne_basse": round(RM.wilson(g, n), 4), "cote_moyenne": round(sum(x["cote"] for x in L) / n, 3),
            "reussite_necessaire": round(sum(1 / x["cote"] for x in L) / n, 4), "solde_pour_100": round(100 * sum(x["cote"] * bool(x["gagne"]) - 1 for x in L) / n, 1)}


base = pickle.load(open(os.path.join(D, "base.pkl"), "rb"))
saison = [int(m["saison"]) for m in base]
P = []
for f in [os.path.join(D, "p_es.pkl"), *sorted(glob.glob(os.path.join(D, "p_cr*.pkl")))]:
    for s, i, mk, c, g in pickle.load(open(f, "rb")):
        m = MK.canon(mk)
        basse = bool(m and c and c < RM.cote_min_de(CFG, m) - 1e-9)
        if m and c and (not basse or (s, m) in SANS_COTE_MIN) and not RM.exclu(m, CFG):
            P.append({"source": s, "match": i, "marche": m, "cote": c, "gagne": g, "basse": basse})
G = defaultdict(list)
for x in P:
    G[(x["source"], x["marche"], x["basse"])].append(x)
T = []
for (s, m, basse), L in G.items():
    a, b = PERIODES[s]
    e = [mesure([x for x in L if u <= saison[x["match"]] <= v]) for u, v in (a, b, (a[0], b[1]))]
    ok = all(x["paris"] and x["reussite"] > CFG["reussite_min"] for x in e[:2]) and e[2]["borne_basse"] > CFG["reussite_min"]
    T.append({"source": NOM.get(s, s), "marche": m, "admis": ok, "periodes": [list(a), list(b)], "periode_1": e[0], "periode_2": e[1], "ensemble": e[2],
              **({"cote_min": 1, "cote_max_exclue": RM.cote_min_de(CFG, m)} if basse else {}), "_k": (s, m, basse)})
T.sort(key=lambda t: -t["ensemble"].get("borne_basse", 0))
rang = {t["_k"]: i for i, t in enumerate(t for t in T if t["admis"])}
par_match = {}
for x in P:                                                    # un pari par match, 2017-2020 : saisons jamais vues par Sigma, Élites et Catégories
    k = (x["source"], x["marche"], x["basse"])
    if k in rang and 2017 <= saison[x["match"]] <= 2020 and (x["match"] not in par_match or rang[k] < rang[tuple(par_match[x["match"]][c] for c in ("source", "marche", "basse"))]):
        par_match[x["match"]] = x
un = list(par_match.values())
attendu = [{"source": t["source"], "marche": t["marche"], **{k: t[k] for k in ("cote_min", "cote_max_exclue") if k in t},
            "histoire": [t["ensemble"]["gagnes"], t["ensemble"]["paris"]], "saisons": [t["periodes"][0][0], t["periodes"][1][1]]} for t in T if t["admis"]]
sortie = {"specialistes": [{k: v for k, v in t.items() if k != "_k"} for t in T],
          "un_pari_par_match_2017_2020": {"ensemble": mesure(un), **{str(y): mesure([x for x in un if saison[x["match"]] == y]) for y in range(2017, 2021)}}}
json.dump(sortie, open(os.path.join(ICI, "resultats.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
json.dump(attendu, open(os.path.join(D, "attendu.json"), "w"), ensure_ascii=False)
print("liste identique à config/distributeur.json :", attendu == CFG["specialistes"])
print(sortie["un_pari_par_match_2017_2020"]["ensemble"])
