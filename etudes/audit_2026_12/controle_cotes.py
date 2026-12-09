# Contrôle des cotes reconstruites, marché par marché, avant toute recherche :
# (a) archive ARCHETYPE (vraies cotes BetPawa) : quand la cote reconstruite est dans 1,26-1,80, la vraie est-elle aussi >= 1,26 ?
# (b) base de rejeu : réussite réelle à cote reconstruite 1,26-1,80 comparée à la probabilité annoncée par cette cote (1/cote).
import sys, os, pickle, json, numpy as np, pandas as pd
ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.join(ICI, '..', '..'); DONNEES = os.environ.get('AUDIT_DONNEES', os.path.join(ICI, 'donnees'))
sys.path[:0] = [ICI, RACINE]
import cotes as C, moteur_sigma.regle as SR
MARCHES = json.load(open(os.path.join(ICI, 'marches_sigma.json')))
A = pickle.load(open(os.path.join(DONNEES, 'archive.pkl'), 'rb')); rows = []
for m in A:
    c = m.get('cotes') or {}
    try: cH, cD, cA = (float(c['1x2'][k]) for k in ('1', 'N', '2')); cO, cU = float(c['over_under_2.5']['plus']), float(c['over_under_2.5']['moins'])
    except Exception: continue
    s = 1/cH + 1/cD + 1/cA; syn, _, _ = C.cotes_betpawa(1/cH/s, 1/cD/s, 1/cA/s, (1/cO)/(1/cO + 1/cU))
    for mk in MARCHES:
        k, i = mk.split('|', 1); cs = SR.cote(syn, k, i)
        if cs and 1.26 <= cs <= 1.80: rows.append((mk, cs, SR.cote(c, k, i)))
R = pd.DataFrame(rows, columns=['mk', 'syn', 'reel'])
a = R.groupby('mk').apply(lambda x: pd.Series({'n_arch': len(x), 'reel_connu': x.reel.notna().mean(), 'accord': (x.reel.dropna() >= 1.26).mean(), 'ecart_med': (x.syn - x.reel).abs().median()}))
M = pickle.load(open(os.path.join(DONNEES, 'base.pkl'), 'rb')); rows = []
for m in M[::3]:
    for mk in MARCHES:
        k, i = mk.split('|', 1); cs = SR.cote(m['cotes'], k, i)
        if cs and 1.26 <= cs <= 1.80: rows.append((mk, cs, SR.gagne(k, i, m['h'], m['a'])))
B = pd.DataFrame(rows, columns=['mk', 'c', 'g'])
b = B.groupby('mk').apply(lambda x: pd.Series({'n_base': len(x), 'reussite': x.g.mean(), 'annonce': (1/x.c).mean()}))
T = a.join(b, how='outer'); T['surplus'] = T.reussite - T.annonce
T['fiable'] = (T.n_arch >= 30) & (T.accord >= 0.93) & (T.surplus.abs() <= 0.06)
pd.set_option('display.width', 200); print(T.round(3).sort_values('surplus').to_string())
print('fiables :', int(T.fiable.sum()), 'sur', len(T))
json.dump(sorted(T.index[T.fiable]), open(os.path.join(ICI, 'marches_fiables.json'), 'w'), indent=0)
T.round(4).to_csv(os.path.join(ICI, 'controle_cotes.csv'))
