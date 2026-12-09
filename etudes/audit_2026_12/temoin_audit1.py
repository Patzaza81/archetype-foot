# Témoin « la cote seule » appliqué au Ticket Accord avec les paramètres ACTUELS (audit 1).
import os, sys, pickle, numpy as np, pandas as pd
ICI = os.path.dirname(os.path.abspath(__file__)); DONNEES = os.environ.get('AUDIT_DONNEES', os.path.join(ICI, 'donnees'))
sys.path.insert(0, os.path.join(ICI, '..', '..')); import moteur_sigma.regle as SR
P, J, T = pickle.load(open(os.path.join(DONNEES, 'audit_accord.pkl'), 'rb')); M = pickle.load(open(os.path.join(DONNEES, 'base.pkl'), 'rb'))
yr = lambda j: int(j[:4]) - (1 if j[5:7] < '07' else 0)
J = J[J.marche.str.contains(r'\|')].copy(); J['Y'] = J.jour.map(yr); MKS = sorted(set(J.marche)); rows = []
for m in M:
    for mk in MKS:
        c = SR.cote(m['cotes'], *mk.split('|', 1))
        if c and 1.26 <= c <= 1.80: rows.append((mk, round(c, 2), yr(m['jour']), SR.gagne(*mk.split('|', 1), m['h'], m['a'])))
B = pd.DataFrame(rows, columns=['marche', 'c', 'Y', 'g']).groupby(['marche', 'c', 'Y']).g.agg(['sum', 'size']).reset_index().sort_values('Y')
B[['cs', 'cn']] = B.groupby(['marche', 'c'])[['sum', 'size']].cumsum() - B[['sum', 'size']].values
tem = {(r.marche, r.c, r.Y): r.cs / r.cn for r in B.itertuples() if r.cn >= 30}
t = np.array([tem.get((a, round(b, 2), y), np.nan) for a, b, y in zip(J.marche, J.cote, J.Y)]); ok = ~np.isnan(t)
for lab, msk in (('2006-16', J.Y.values < 2016), ('2016-21', (J.Y.values >= 2016) & (J.Y.values < 2021)), ('2021-26', J.Y.values >= 2021)):
    k = ok & msk; print(f'audit 1 (paramètres actuels) {lab}: réel {J.gagne.values[k].mean()*100:.1f}% | témoin cote seule {t[k].mean()*100:.1f}% | surplus {(J.gagne.values[k].mean()-t[k].mean())*100:+.1f} pt ({k.sum()})')
