"""Test de l'avance au classement sur les VRAIS pronostics d'Analyse Verdict (Patrick, 15/12/2026 : « je dois d'abord tester sur les
anciens matchs d'Analyse Verdict pour confirmer qu'il y a un progrès »).

Pronostics = journal des sélections gelées avant le coup d'envoi (`data/verif_pronostics/journal_selections.jsonl`, même lecture que
`verif_pronostic.bilan_selections` : dernier état gelé de chaque match et de chaque onglet, matchs terminés). Marchés : victoire domicile
(« 1 »), victoire extérieur (« 2 »), double chance X1 (« 1N ») et X2 (« N2 »), et les combinés X1 / X2. Un même pronostic (match, marché)
présent dans plusieurs onglets compte une fois.
Avance au classement = `pat_selection.classement.classement` sur l'enregistrement du match dans l'archive de test (listes des équipes
figées avant le match ; seuls les matchs d'une date antérieure comptent). Avance minimum par marché = celle de l'onglet Classement
(`etudes/ecart_classement_2026_12/seuils.json`, apprise sur Football-Data, jamais sur ces pronostics).
Usage : python etudes/ecart_classement_2026_12/bilan_verdict.py [sortie.json]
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

# marché Analyse Verdict -> (marché de l'onglet Classement dont l'avance minimum s'applique, avance comptée pour l'extérieur ?)
MARCHES = {"1": ("victoire_dom", False), "1N": ("dc_x1", False), "N2": ("dc_x2", True),
           "1N&total_plus_1.5": ("x1_plus15", False), "1N&total_moins_4.5": ("x1_moins45", False), "2": (None, True)}
LIBELLES = {"1": "Victoire domicile", "2": "Victoire extérieur", "1N": "Double chance X1", "N2": "Double chance X2",
            "1N&total_plus_1.5": "X1 + plus de 1,5", "1N&total_moins_4.5": "X1 + moins de 4,5"}
TRANCHES = [(-99, 0.0, "derrière (< 0)"), (0.0, 0.3, "0 à +0,2"), (0.3, 0.6, "+0,3 à +0,5"), (0.6, 1.0, "+0,6 à +0,9"), (1.0, 99, "+1,0 et plus")]


def pronostics():
    """{(match_id, marché): {cote, onglets, date}} : dernier état gelé avant le coup d'envoi, par onglet."""
    etat = {}
    for r in V.lire_journal(V.JOURNAL_SELECTIONS):
        if r.get("gele_le", "") < r.get("coup_d_envoi_utc", ""):
            etat[(r["match_id"], r["selection"])] = r
    P = {}
    for (mid, sel), r in etat.items():
        for p in r["paris"]:
            if p["marche"] in MARCHES or p["marche"].startswith(("1N&", "N2&")):
                q = P.setdefault((mid, p["marche"]), {"cote": p["cote"], "onglets": set(), "date": r["date"]})
                q["onglets"].add(sel)
    return P


def main():
    S = PD.scores(V.FLUX)
    A = ADT.lire_archive(V.FLUX, None, None)
    lignes = []
    for (mid, m), q in pronostics().items():
        sc, x = S.get(mid), A.get(mid)
        if sc is None or x is None:
            continue
        C = CL.classement(x)
        if min(C["dom"]["joues"], C["ext"]["joues"]) < 6 or C["avance"] is None:
            av = None
        else:
            ext = MARCHES.get(m, (None, m.startswith("N2&")))[1]
            av = -C["avance"] if ext else C["avance"]
        g = bool(V.TABLE[min(sc["buts_dom"], V.CAP), min(sc["buts_ext"], V.CAP), V.IDX[m]])
        lignes.append({"match_id": mid, "date": q["date"], "marche": m, "cote": q["cote"], "onglets": sorted(q["onglets"]), "avance": av, "gagne": g})
    seuils = {k: v["avance_min"] for k, v in json.load(open(os.path.join(RACINE, "etudes", "ecart_classement_2026_12", "seuils.json"), encoding="utf-8"))["marches"].items()}

    def st(L):
        n = len(L); g = sum(l["gagne"] for l in L)
        gain = sum((l["cote"] - 1) if l["gagne"] else -1 for l in L)
        return {"paris": n, "gagnes": g, "reussite": round(g / n, 4) if n else None, "rendement": round(gain / n, 4) if n else None}

    out = {"periode": [min(l["date"] for l in lignes), max(l["date"] for l in lignes)], "matchs": len({l["match_id"] for l in lignes}), "marches": {}}
    par = defaultdict(list)
    for l in lignes:
        par[l["marche"]].append(l)
    for m, L in sorted(par.items(), key=lambda kv: -len(kv[1])):
        connus = [l for l in L if l["avance"] is not None]
        cle = MARCHES.get(m, (None,))[0]
        mini = seuils.get(cle) if cle else None
        r = {"libelle": LIBELLES.get(m, m), "tous": st(L), "classement_connu": st(connus),
             "tranches": {t: st([l for l in connus if lo <= l["avance"] + 1e-9 < hi]) for lo, hi, t in TRANCHES}}
        if cle:
            r["avance_min"] = mini
            r["gardes"] = st([l for l in connus if mini is not None and l["avance"] >= mini - 1e-9])
            r["ecartes"] = st([l for l in connus if not (mini is not None and l["avance"] >= mini - 1e-9)])
        out["marches"][m] = r
    if len(sys.argv) > 1:
        json.dump({**out, "pronostics": lignes}, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps({k: v for k, v in out.items() if k != "marches"}, ensure_ascii=False))
    for m, r in out["marches"].items():
        print(f"\n{r['libelle']} ({m}) : tous {r['tous']} ; classement connu {r['classement_connu']}")
        if "avance_min" in r:
            print(f"   règle (avance >= {r['avance_min']}) : gardés {r['gardes']} ; écartés {r['ecartes']}")
        for t, s in r["tranches"].items():
            if s["paris"]:
                print(f"   {t:14s} {s}")


if __name__ == "__main__":
    main()
