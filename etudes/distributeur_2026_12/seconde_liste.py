"""Vraie réussite de la seconde liste : jour par jour, avec les seuls paris gelés terminés AVANT ce jour (30/12/2026). Aucune donnée future."""
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
from distributeur import regle as R  # noqa: E402
from distributeur import suivi as S  # noqa: E402
from moteur_moteurs import marches as MK  # noqa: E402
from moteur_moteurs import regle as RM  # noqa: E402
from moteur_moteurs import sources as SRC  # noqa: E402
from pat_selection.suivi import charger_archive  # noqa: E402

P, A, scores, tous = R.charger(), {str(x.get("match_id")): x for x in charger_archive().values()}, RM.scores(), SRC.tous()
C, par, jours = R.candidats(S.lire_sources(P), P), {}, {}
for p in tous:
    par.setdefault(str(p["match_id"]), []).append(p)
for k, x in A.items():
    if k in scores and P["avant_ouverture_depuis"] <= str(x["date"]) < P["ouverture"] and (k in par or k in C):
        jours.setdefault(str(x["date"]), []).append(k)
un, deux, spec = [], [], []
for j in sorted(jours):
    B = R.bilans(tous, scores, f"{j}T00:00:00Z")
    for k in jours[j]:
        c = R.choisir(A[k], C.get(k) or [], P)
        d = None if c else R.second_choix(A[k], C.get(k) or [], par.get(k) or [], B, P)
        if c or d:
            (un if c else deux).append((j, bool(MK.gagne((c or d)["marche"], *scores[k]))))
            if d and (d["source"], d["marche"]) in {(s["source"], s["marche"]) for s in P["specialistes"]}:
                spec.append(deux[-1])
for nom, L in (("première liste", un), ("seconde liste", deux), ("dont spécialistes", spec), ("les deux", un + deux)):
    n, g = len(L), sum(x[1] for x in L)
    print(f"{nom} : {g}/{n} = {100 * g / n:.1f} %, {n / len(jours):.1f} par jour, jour le plus faible {min(Counter(x[0] for x in L).values())}")
print(f"{len(jours)} jours, du {min(jours)} au {max(jours)}")
