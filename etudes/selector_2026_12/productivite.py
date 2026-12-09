"""Productivité : maximiser les GAGNANTS par jour sans dégrader la fiabilité. Walk-forward 2014-25, règles gelées avant chaque saison.

Règles de seuil comparées (modèle global inchangé ; historique = prédictions hors échantillon des saisons d'avant, wf_selecteur.pkl) :
  UNITAIRE  règle actuelle : chaque retenu, pris seul (calibration isotonique), au moins aussi fiable que le meilleur moteur seul ;
            seuil du pli (3 saisons de validation), comme en production ;
  ENSEMBLE  le plus grand volume dont la réussite D'ENSEMBLE, sur l'historique, reste au moins celle du meilleur moteur seul :
            plus petit seuil s tel que réussite(p >= s) >= cible sur toutes les saisons d'avant ;
  ENSEMBLE+PLANCHER  idem, et aucun retenu dont la réussite réelle passée à sa probabilité (calibration isotonique) est sous un plancher
            égal à la réussite du moteur seul le plus RÉUSSI en volume (Verdict TIENT/Catégories, ~68-70 %) : pas de pronostic moins fiable
            que ce qu'un moteur propose déjà seul.
Mesures sur chaque saison testée : retenus et gagnants par jour, réussite, cote, stabilité par saison, championnat, marché et journée.
Sortie : resultats_productivite.json."""
import os, sys, json
import numpy as np, pandas as pd
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(ICI, '..', '..'))
D = os.environ.get('SELECTEUR_DONNEES', os.path.join(ICI, 'donnees'))
from archetype_selector.modele import wilson
from archetype_selector.selecteur import plancher_moteurs, seuil_ensemble, seuil_productif, un_par_match

W = pd.read_pickle(os.path.join(D, 'wf_selecteur.pkl')); META = json.load(open(os.path.join(D, 'wf_meta.json')))
W = W[W.gagne.notna()].copy(); W['g'] = W.gagne.astype(float)
TESTS = list(range(2014, 2026)); JOURS = int(W[W.saison.isin(TESTS)].jour.nunique())
rows, seuils = {k: [] for k in ('UNITAIRE', 'ENSEMBLE', 'ENSEMBLE+PLANCHER')}, {}
for Y in TESTS:
    H = W[W.saison < Y]; UH = un_par_match(H, H.p.values); cible = META[str(Y)]['reference_reussite']
    plancher = plancher_moteurs(META[str(Y)]['moteurs_validation'], META[str(Y)]['reference'])
    sE = seuil_ensemble(UH.p.values, UH.g.values, cible)
    sP = seuil_productif(UH.p.values, UH.g.values, cible, plancher)
    T = W[W.saison == Y]; U = un_par_match(T, T.p.values)
    seuils[Y] = {"cible": cible, "plancher": round(plancher, 4), "UNITAIRE": round(float(T.seuil.iloc[0]), 4), "ENSEMBLE": round(sE, 4), "ENSEMBLE+PLANCHER": round(sP, 4)}
    for k, s in (('UNITAIRE', T.seuil.iloc[0]), ('ENSEMBLE', sE), ('ENSEMBLE+PLANCHER', sP)):
        rows[k].append(U[U.p >= s].assign(Y=Y, cible=cible))


def stab(x, col, nmin):
    g = x.groupby(col).g.agg(['size', 'mean']); g = g[g['size'] >= nmin]
    return {"n_groupes": len(g), "pire": [str(g['mean'].idxmin()), round(float(g['mean'].min()), 4), int(g.loc[g['mean'].idxmin(), 'size'])] if len(g) else None,
            "ecart_type": round(float(np.sqrt(np.average((g['mean'] - x.g.mean()) ** 2, weights=g['size']))), 4) if len(g) else None}


out = {"jours": JOURS, "seuils_par_saison": seuils, "regles": {}}
for k, x in ((k, pd.concat(v)) for k, v in rows.items()):
    n, w = len(x), float(x.g.sum()); jr = x.groupby('jour').g.agg(['size', 'sum'])
    ps = x.groupby('Y').agg(n=('g', 'size'), r=('g', 'mean'), j=('jour', 'nunique'))
    out['regles'][k] = {"retenus": n, "gagnants": int(w), "par_jour": round(n / JOURS, 2), "gagnants_par_jour": round(w / JOURS, 2), "reussite": round(w / n, 4),
                        "wilson": round(wilson(w, n), 4), "cote_moyenne": round(float(x.cote.mean()), 3), "cote_sous_1_30": round(float((x.cote < 1.30).mean()), 3),
                        "par_saison": {int(y): {"retenus": int(r.n), "par_jour": round(r.n / r.j, 2), "reussite": round(float(r.r), 4)} for y, r in ps.iterrows()},
                        "pire_saison": round(float(ps.r.min()), 4), "meilleure_saison": round(float(ps.r.max()), 4),
                        "championnats_200_plus": stab(x, 'competition', 200), "marches_300_plus": stab(x, 'canon', 300),
                        "jours_avec_selection": len(jr), "jours_sans_selection": JOURS - len(jr),
                        "jours_sous_60_pct_avec_5_retenus_ou_plus": int(((jr['sum'] / jr['size'] < 0.6) & (jr['size'] >= 5)).sum()),
                        "jours_avec_5_retenus_ou_plus": int((jr['size'] >= 5).sum())}
json.dump(out, open(os.path.join(ICI, 'resultats_productivite.json'), 'w'), ensure_ascii=False, indent=1, default=str)
print(f"{'règle':18s} {'/jour':>6s} {'gagnants/j':>10s} {'réussite':>8s} {'Wilson':>7s} {'cote':>6s} {'pire saison':>11s} {'pire champ.':>28s} {'pire marché':>30s} jours<60% (>=5)")
for k, r in out['regles'].items():
    print(f"{k:18s} {r['par_jour']:6.2f} {r['gagnants_par_jour']:10.2f} {r['reussite']*100:7.2f}% {r['wilson']*100:6.2f}% {r['cote_moyenne']:6.3f} {r['pire_saison']*100:10.2f}% "
          f"{str(r['championnats_200_plus']['pire']):>28s} {str(r['marches_300_plus']['pire']):>30s} {r['jours_sous_60_pct_avec_5_retenus_ou_plus']}/{r['jours_avec_5_retenus_ou_plus']}")
print('par saison (réussite, /jour) :')
for y in TESTS:
    print(y, ' | '.join(f"{k}: {out['regles'][k]['par_saison'][y]['reussite']*100:.1f}% {out['regles'][k]['par_saison'][y]['par_jour']}/j" for k in out['regles']), '| seuils', seuils[y])
