"""La règle de l'avance au classement (+1,0 point par match) testée sur les marchés de BUTS et « les deux équipes marquent »
(Patrick, 16/12/2026 : « on devrait tester cette même règle aux buts et aux deux équipes marquent »).

Mêmes pronostics et même lecture que `bilan_verdict.py` : VRAIS pronostics gelés d'Analyse Verdict avant le coup d'envoi (journal des
sélections, dernier état gelé de chaque match et de chaque onglet), matchs terminés ; un même pronostic (match, marché) présent dans plusieurs
onglets compte une fois. Avance = `pat_selection.classement.classement` (points par match de l'équipe qui reçoit − de celle qui se déplace,
toute la saison avant le match ; 6 matchs joués minimum).

Un marché de buts du match (plus / moins de buts, les deux marquent) ne favorise aucune équipe : on regarde l'ÉCART au classement, dans un
sens comme dans l'autre (|avance|), et aussi le sens (l'équipe qui reçoit devant ou derrière). Un marché de buts d'UNE équipe (« domicile
plus de 1,5 », « extérieur plus de 0,5 »…) favorise cette équipe : l'avance est comptée pour elle, comme pour la double chance.
Usage : python etudes/ecart_classement_2026_12/bilan_buts.py [sortie.json]
"""
import json
import os
import sys
from collections import defaultdict

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RACINE)

import archive_donnees_test as ADT  # noqa: E402
import p1_page_donnees as PD  # noqa: E402
import verif_pronostic as V  # noqa: E402
from pat_selection import classement as CL  # noqa: E402

MATCH = {"total_plus_1.5": "Plus de 1,5 buts", "total_plus_2.5": "Plus de 2,5 buts", "total_moins_2.5": "Moins de 2,5 buts",
         "total_moins_3.5": "Moins de 3,5 buts", "total_moins_4.5": "Moins de 4,5 buts", "btts_oui": "Les deux équipes marquent",
         "btts_non": "Les deux ne marquent pas"}
EQUIPE = {"dom_plus_0.5": ("Domicile marque", False), "dom_plus_1.5": ("Domicile plus de 1,5", False),
          "dom_moins_1.5": ("Domicile moins de 1,5", False), "ext_plus_0.5": ("Extérieur marque", True),
          "ext_moins_1.5": ("Extérieur moins de 1,5", True)}
PALIER = 1.0


def pronostics():
    etat = {}
    for r in V.lire_journal(V.JOURNAL_SELECTIONS):
        if r.get("gele_le", "") < r.get("coup_d_envoi_utc", ""):
            etat[(r["match_id"], r["selection"])] = r
    P = {}
    for (mid, sel), r in etat.items():
        for p in r["paris"]:
            if p["marche"] in MATCH or p["marche"] in EQUIPE:
                q = P.setdefault((mid, p["marche"]), {"cote": p["cote"], "onglets": set(), "date": r["date"]})
                q["onglets"].add(sel)
    return P


def st(L):
    n = len(L); g = sum(l["gagne"] for l in L)
    gain = sum((l["cote"] - 1) if l["gagne"] else -1 for l in L)
    return {"paris": n, "gagnes": g, "reussite": round(g / n, 4) if n else None, "rendement": round(gain / n, 4) if n else None}


def main():
    S = PD.scores(V.FLUX)
    A = ADT.lire_archive(V.FLUX, None, None)
    lignes = []
    for (mid, m), q in pronostics().items():
        sc, x = S.get(mid), A.get(mid)
        if sc is None or x is None:
            continue
        C = CL.classement(x)
        av = None if min(C["dom"]["joues"], C["ext"]["joues"]) < 6 or C["avance"] is None else C["avance"]
        g = bool(V.TABLE[min(sc["buts_dom"], V.CAP), min(sc["buts_ext"], V.CAP), V.IDX[m]])
        lignes.append({"match_id": mid, "date": q["date"], "marche": m, "cote": q["cote"], "onglets": sorted(q["onglets"]), "avance": av, "gagne": g})
    connus = [l for l in lignes if l["avance"] is not None]
    out = {"periode": [min(l["date"] for l in lignes), max(l["date"] for l in lignes)], "matchs": len({l["match_id"] for l in lignes}),
           "palier": PALIER, "match": {}, "equipe": {}}

    def moities(L, garde):
        L = sorted(L, key=lambda l: (l["date"], l["match_id"])); h = len(L) // 2
        return [{"gardes": st([l for l in P if garde(l)]), "ecartes": st([l for l in P if not garde(l)])} for P in (L[:h], L[h:])]

    par = defaultdict(list)
    for l in connus:
        par[l["marche"]].append(l)
    tous_match = [l for l in connus if l["marche"] in MATCH]
    for cle, L, lib in [("tous", tous_match, "Tous les marchés de buts du match")] + [(m, par[m], MATCH[m]) for m in MATCH if par[m]]:
        grand = lambda l: abs(l["avance"]) >= PALIER - 1e-9
        out["match"][cle] = {
            "libelle": lib, "tous": st(L),
            "ecart_grand": st([l for l in L if grand(l)]), "ecart_petit": st([l for l in L if not grand(l)]),
            "domicile_devant": st([l for l in L if l["avance"] >= PALIER - 1e-9]), "exterieur_devant": st([l for l in L if l["avance"] <= -PALIER + 1e-9]),
            "tranches": {t: st([l for l in L if lo <= abs(l["avance"]) + 1e-9 < hi]) for lo, hi, t in
                         [(0, 0.3, "|écart| 0 à 0,2"), (0.3, 0.6, "0,3 à 0,5"), (0.6, 1.0, "0,6 à 0,9"), (1.0, 1.5, "1,0 à 1,4"), (1.5, 99, "1,5 et plus")]},
            "moities": moities(L, grand)}
    tous_eq = []
    for m, (lib, ext) in EQUIPE.items():
        L = [{**l, "avance": -l["avance"] if ext else l["avance"]} for l in par[m]]
        tous_eq += L
        if L:
            out["equipe"][m] = {"libelle": lib, "tous": st(L), "gardes": st([l for l in L if l["avance"] >= PALIER - 1e-9]),
                                "ecartes": st([l for l in L if l["avance"] < PALIER - 1e-9])}
    out["equipe"]["tous"] = {"libelle": "Tous les marchés de buts d'une équipe", "tous": st(tous_eq),
                             "gardes": st([l for l in tous_eq if l["avance"] >= PALIER - 1e-9]),
                             "ecartes": st([l for l in tous_eq if l["avance"] < PALIER - 1e-9]),
                             "moities": moities(tous_eq, lambda l: l["avance"] >= PALIER - 1e-9)}
    if len(sys.argv) > 1:
        json.dump({**out, "pronostics": lignes}, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: out[k] for k in ("periode", "matchs", "palier")}, ensure_ascii=False))
    for k, r in out["match"].items():
        print(f"\n{r['libelle']} : tous {r['tous']}\n  écart >= 1,0 {r['ecart_grand']}\n  écart < 1,0  {r['ecart_petit']}"
              f"\n  domicile devant {r['domicile_devant']}\n  extérieur devant {r['exterieur_devant']}")
        for t, s in r["tranches"].items():
            print(f"    {t:16s} {s}")
        print("  moitiés", r["moities"])
    for k, r in out["equipe"].items():
        print(f"\n{r['libelle']} : tous {r['tous']}\n  avance >= 1,0 pour l'équipe {r['gardes']}\n  moins {r['ecartes']}")
        if "moities" in r:
            print("  moitiés", r["moities"])


if __name__ == "__main__":
    main()
