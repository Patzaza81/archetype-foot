"""Garde-fou par marché : règle du commit 7aa1294 contre règle corrigée, en walk-forward 2014-25 et sur le réel A.

Variantes (toutes avec le modèle global et son seuil global, gelés avant chaque saison testée) :
  G   seuil global seul, aucun garde-fou ;
  V1  garde-fou du commit 7aa1294 : marché suspendu dès que la borne haute à 95 % de ses retenus passés est sous la cible,
      quel que soit leur nombre ; marché sans historique jamais retenu ;
  V2  garde-fou corrigé (archetype_selector.selecteur.controle_marches) : au moins 100 retenus réglés, borne haute sous la cible,
      ET déficit confirmé sur 2 périodes chronologiques successives ; historique insuffisant ou absent : sélectionnable.
Pour chaque saison Y, l'historique du garde-fou est fait des prédictions hors échantillon des saisons 2011 à Y-1 (wf_selecteur.pkl).
Mesures : réussite, retenus, gagnants par jour, cote, par marché, par saison ; gagnants et perdants supprimés (et ajoutés : quand un
pari est écarté, un autre pari du même match peut passer) par rapport à G.
Réel A : mêmes journées, mêmes entrées (journaux gelés, vraies cotes BetPawa), tables gelées avant la période :
V1 = celle de data/selector/modele.json au commit 7aa1294 (fichier modele_7aa1294.json), V2 = celle du modèle corrigé.
Sortie : resultats_garde_fou_marches.json."""
import os, sys, json
import numpy as np, pandas as pd
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(ICI, '..', '..'))
D = os.environ.get('SELECTEUR_DONNEES', os.path.join(ICI, 'donnees'))
from archetype_selector import candidats as K, sources as S
from archetype_selector.modele import Modele, wilson
from archetype_selector.selecteur import avis_marche, controle_marches, probas, un_par_match

W = pd.read_pickle(os.environ.get('WF', os.path.join(D, 'wf_selecteur.pkl'))); META = json.load(open(os.path.join(D, 'wf_meta.json')))
W = W[W.gagne.notna()].copy(); W['g'] = W.gagne.astype(float)
TESTS = list(range(2014, 2026))


def regle_v1(UH, seuil, cible):
    """Règle du commit 7aa1294, gelée ici telle quelle pour la comparaison."""
    out = {}
    for m, x in UH.groupby('canon'):
        r = x[x.p >= seuil]; nr, kr = len(r), r.g.sum()
        out[m] = {"suspendu": bool(nr and 1 - wilson(nr - kr, nr) < cible)}
    return out


def bloque(canon, table, sans_historique_exclu):
    return np.array([(c in table and table[c]['suspendu']) or (c not in table and sans_historique_exclu) for c in canon])


def mesures(x, jours):
    n, k = len(x), float(x.g.sum())
    return {"retenus": n, "gagnants": int(k), "perdants": int(n - k), "reussite": round(k / n, 4), "wilson": round(wilson(k, n), 4),
            "par_jour": round(n / jours, 3), "gagnants_par_jour": round(k / jours, 3), "cote_moyenne": round(float(x.cote.mean()), 4)}


def comparer_a_G(base, v):
    kb = set(zip(base.match, base.sig)); kv = set(zip(v.match, v.sig))
    sup = base[[(a, b) not in kv for a, b in zip(base.match, base.sig)]]; ajo = v[[(a, b) not in kb for a, b in zip(v.match, v.sig)]]
    return {"supprimes": len(sup), "gagnants_supprimes": int(sup.g.sum()), "perdants_supprimes": int(len(sup) - sup.g.sum()),
            "ajoutes": len(ajo), "gagnants_ajoutes": int(ajo.g.sum()), "perdants_ajoutes": int(len(ajo) - ajo.g.sum()),
            "gagnants_nets": int(ajo.g.sum() - sup.g.sum()),
            "marches_supprimes": sup.groupby('canon').g.agg(['size', 'sum']).astype(int).rename(columns={'size': 'n', 'sum': 'gagnants'}).to_dict('index')}


rows, susp = {v: [] for v in ('G', 'V1', 'V2')}, {'V1': {}, 'V2': {}}
for Y in TESTS:
    H = W[W.saison < Y]; UH = un_par_match(H, H.p.values); cible = META[str(Y)]['reference_reussite']
    T = W[W.saison == Y]; s0 = T.seuil.iloc[0]
    t1 = regle_v1(UH, s0, cible); t2 = controle_marches(UH.canon.values, UH.p.values, UH.g.values, s0, cible, UH.jour.values)
    susp['V1'][Y] = sorted(m for m, t in t1.items() if t['suspendu']); susp['V2'][Y] = sorted(m for m, t in t2.items() if t['suspendu'])
    for v, b in (('G', np.zeros(len(T), bool)), ('V1', bloque(T.canon.values, t1, True)), ('V2', bloque(T.canon.values, t2, False))):
        s = np.where(b, np.inf, s0)
        u = un_par_match(T, T.p.values, s) if b.any() else un_par_match(T, T.p.values).assign(seuil_ligne=s0)
        rows[v].append(u[u.p >= u.seuil_ligne].assign(Y=Y))
R = {v: pd.concat(x) for v, x in rows.items()}
jours = int(W[W.saison.isin(TESTS)].jour.nunique())
out = {"periode": "walk-forward 2014-25", "jours": jours, "regle_V2": {"n_min_suspension": 100, "periodes_confirmation": 2}, "variantes": {}}
for v, x in R.items():
    pm = x.groupby('canon').g.agg(['size', 'mean'])
    out['variantes'][v] = {**mesures(x, jours), "par_saison": {int(y): mesures(z, z.jour.nunique()) for y, z in x.groupby('Y')},
                           "par_marche": {m: {"n": int(r['size']), "reussite": round(float(r['mean']), 4), "wilson": round(wilson(r['size'] * r['mean'], r['size']), 4)}
                                          for m, r in pm.sort_values('size', ascending=False).iterrows()},
                           **({"contre_G": comparer_a_G(R['G'], x), "marches_suspendus_par_saison": {int(k): s for k, s in susp[v].items()}} if v != 'G' else {})}

# ---------------------------------------------------------------- réel A : mêmes journées, mêmes entrées
F = S.flux(); L, _ = S.journaux(F); C = K.table(L)
m2 = json.load(open(os.path.join(D, 'modele_rejeu.json'))); m1 = json.load(open(os.path.join(D, 'modele_7aa1294.json')))
assert m1['modele'] == m2['modele'] and m1['seuil'] == m2['seuil']           # même modèle, même seuil : seul le garde-fou change
P = K.regrouper(C, m2['moteurs_calibres']); P = P[P.gagne.notna()].copy(); mod = Modele.depuis_json(m2['modele'])
RA = {}
for v, tab, excl in (('G', {}, False), ('V1', m1['controle_marches'], True), ('V2', m2['controle_marches'], False)):
    T = P.copy()
    if v != 'G':
        T['eligible'] = T.eligible.astype(bool).values & ~bloque(T.canon.values, tab, excl)
    T['p'] = probas(T, mod); u = un_par_match(T, T.p.values); RA[v] = u[u.p >= m2['seuil']].assign(g=lambda z: z.gagne.astype(float))
jA = int(P.jour.nunique())
out['reel_A'] = {"jours": jA, "du": P.jour.min(), "au": P.jour.max(), "pronostics_regles": len(P),
                 "variantes": {v: {**mesures(x, jA), **({"contre_G": comparer_a_G(RA['G'], x)} if v != 'G' else {})} for v, x in RA.items()},
                 "suspendus_V1": sorted(k for k, t in m1['controle_marches'].items() if t['suspendu']),
                 "suspendus_V2": sorted(k for k, t in m2['controle_marches'].items() if t['suspendu'])}
json.dump(out, open(os.path.join(ICI, 'resultats_garde_fou_marches.json'), 'w'), ensure_ascii=False, indent=1, default=str)

for titre, bloc in (("WALK-FORWARD 2014-25", out['variantes']), ("RÉEL A", out['reel_A']['variantes'])):
    print(f"\n== {titre}\nvariante réussite  Wilson   retenus  /jour  gagnants/jour  cote   | supprimés (gagnants/perdants)  ajoutés (g/p)  gagnants nets")
    for v, r in bloc.items():
        c = r.get('contre_G')
        print(f"{v:4s}   {r['reussite']*100:6.2f}% {r['wilson']*100:6.2f}% {r['retenus']:8d} {r['par_jour']:6.2f} {r['gagnants_par_jour']:8.3f}   {r['cote_moyenne']:.3f}"
              + (f" | {c['supprimes']:4d} ({c['gagnants_supprimes']}/{c['perdants_supprimes']})  {c['ajoutes']:4d} ({c['gagnants_ajoutes']}/{c['perdants_ajoutes']})  {c['gagnants_nets']:+d}" if c else ''))
print('\nsuspensions V1 :', {k: s for k, s in susp['V1'].items() if s}); print('suspensions V2 :', {k: s for k, s in susp['V2'].items() if s})
print('réel : suspendus V1', out['reel_A']['suspendus_V1'], '| V2', out['reel_A']['suspendus_V2'])
for v in ('V1', 'V2'):
    print(v, 'marchés supprimés (walk-forward) :', out['variantes'][v]['contre_G']['marches_supprimes'])
print('par saison (réussite G / V1 / V2) :', {y: tuple(round(out['variantes'][v]['par_saison'][y]['reussite'] * 100, 2) for v in ('G', 'V1', 'V2')) for y in TESTS})
