"""Sélecteur en walk-forward sur 15 saisons (2011-12 à 2025-26) : pour chaque saison Y, tout est appris sur les saisons < Y
(pénalité par validation chronologique sur Y-3, Y-2, Y-1 ; référence et seuil sur ces mêmes saisons prédites hors échantillon),
puis gelé et appliqué à Y. Le témoin « la cote seule » (prix + marché, sans moteurs) est appris de la même façon.
Sortie : wf_selecteur.pkl (probabilités de chaque pronostic de chaque saison testée) et wf_meta.json."""
import os, sys, json, time
import numpy as np, pandas as pd
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(ICI, '..', '..'))
D = os.environ.get('SELECTEUR_DONNEES', os.path.join(ICI, 'donnees'))
from archetype_selector.modele import Modele, choisir_lambda
from archetype_selector.selecteur import reference, un_par_match, apprendre_seuil
P = pd.read_pickle(os.path.join(D, 'pronostics_rejeu.pkl')); P = P[P.gagne.notna()].copy()
OUT, META, t = [], {}, time.time()
for Y in range(2011, 2026):
    A = P[P.saison < Y]; vals = [Y - 3, Y - 2, Y - 1]
    lam, pertes, q = choisir_lambda(A, vals)
    V = A[A.saison.isin(vals)]
    ref_nom, ref_taux, det = reference(V)
    U = un_par_match(V, q.loc[V.index].values); s = apprendre_seuil(U.p.values, U.gagne.values, ref_taux)
    m = Modele(lam).ajuster(A); T = P[P.saison == Y].copy()
    T['p'] = m.proba(T); T['temoin'] = Modele(lam, avec_moteurs=False).ajuster(A).proba(T); T['seuil'] = s; T['Y'] = Y
    OUT.append(T)
    META[Y] = {"lambda": lam, "pertes": {str(k): round(v, 5) for k, v in pertes.items()}, "reference": ref_nom, "reference_reussite": round(ref_taux, 4),
               "moteurs_validation": {k: {kk: round(vv, 4) for kk, vv in v.items()} for k, v in det.items()}, "seuil": round(s, 4),
               "retenus_validation": int((U.p >= s).sum()), "effets": {k: v for k, v in m.effets().items() if not k.startswith('marché')}}
    u = un_par_match(T, T.p.values); r = u[u.p >= s]
    print(f"{Y}: lambda {lam} | réf. {ref_nom} {ref_taux*100:.1f}% | seuil {s:.3f} | retenus {len(r)} ({r.jour.nunique()} jours) réussite {r.gagne.mean()*100:.1f}% ({time.time()-t:.0f} s)", flush=True)
    pd.concat(OUT).to_pickle(os.path.join(D, 'wf_selecteur.pkl')); json.dump(META, open(os.path.join(D, 'wf_meta.json'), 'w'), ensure_ascii=False, indent=1)
