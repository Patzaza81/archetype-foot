import os; ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.join(ICI, '..', '..'); DONNEES = os.environ.get('AUDIT_DONNEES', os.path.join(ICI, 'donnees'))
# Ticket Accord rejoué avec Sigma en walk-forward (règles gelées avant chaque saison) ; Verdict TIENT = départage (aucun réglage saisonnier).
# Élites : (a) absent, (b) paramètres actuels (choisis sur 2021-26 : contaminé, montré à part).
import sys, pickle, math, numpy as np, pandas as pd
sys.path.insert(0, RACINE)
import moteur_sigma.regle as SR
Gr = [(h, a) for h in range(6) for a in range(6)]
sig = lambda f: sum(1 << k for k, (h, a) in enumerate(Gr) if f(h, a))
P, PF = pickle.load(open(os.path.join(DONNEES, 'wf_sigma.pkl'), 'rb'))
A = pd.read_pickle(os.path.join(DONNEES, 'accord.pkl')); A = A[A.cote >= 1.26]
S = pd.DataFrame(P, columns=['Y', 'i', 'marche', 'cote', 'gagne', 'regle']); S['moteur'] = 'Sigma'
S['s'] = S.marche.map(lambda mk: sig(SR.predicat(*mk.split('|', 1)))); J = dict(zip(A.i, A.jour))
M = pickle.load(open(os.path.join(DONNEES, 'base.pkl'), 'rb')); S['jour'] = [M[i]['jour'] for i in S.i]
Ys = set(S.Y); yr = lambda j: int(j[:4]) - (1 if j[5:7] < '07' else 0)
E = A[A.moteur == 'Élites'].copy(); E = E[E.jour.map(yr).isin(Ys)]
V = set(map(tuple, A[A.moteur == 'Verdict'][['i', 's']].values))
def wil(k, n, z=1.96):
    p = k / n; return (p + z*z/(2*n) - z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))) / (1 + z*z/n)
def boot(x, jours, B=2000, seed=0):
    rng = np.random.default_rng(seed); u = pd.Series(np.asarray(x, float)).groupby(np.asarray(jours)).agg(['sum', 'size']); s, n = u['sum'].values, u['size'].values
    r = [s[k].sum() / n[k].sum() for k in (rng.integers(0, len(s), len(s)) for _ in range(B))]; return np.percentile(r, [2.5, 97.5])
def ticket(src, V=V):
    g = src.groupby(['i', 's']).agg(srcs=('moteur', lambda x: frozenset(x)), cote=('cote', 'min'), gagne=('gagne', 'first'), jour=('jour', 'first'), marche=('marche', 'first')).reset_index()
    g['n'] = g.srcs.map(len); g['el'] = g.srcs.map(lambda s: 'Élites' in s); g['v'] = [(i, s) in V for i, s in zip(g.i, g.s)]
    g = g.sort_values(['i', 'n', 'el', 'v', 'cote'], ascending=[True, False, False, False, True]).drop_duplicates('i')
    g = g.sort_values(['jour', 'n', 'el', 'v', 'cote'], ascending=[True, False, False, False, True]); L, T = [], []
    for j, x in g.groupby('jour', sort=True):
        tot, legs = 1, []
        for r in x.itertuples():
            legs.append(r.Index); tot *= r.cote
            if tot >= 5: break
        if tot >= 5: L += legs; T.append((j, len(legs), tot, bool(x.loc[legs].gagne.all())))
    return g.loc[L].assign(Y=lambda d: d.jour.map(yr)), pd.DataFrame(T, columns=['jour', 'jambes', 'cote', 'gagne'])
def ligne(nom, x):
    lo, hi = boot(x.gagne, x.jour)
    return f'{nom}: {x.gagne.mean()*100:.1f}% sur {len(x)} paris ({x.i.nunique()} matchs, {x.jour.nunique()} jours) | Wilson {wil(x.gagne.sum(), len(x))*100:.1f}% | IC95 jours {lo*100:.1f}-{hi*100:.1f}% | cote {x.cote.mean():.2f}'
out = {}
SE = pd.concat([S, E[S.columns.intersection(E.columns)]])
for nom, src, vv in (('Accord WF strict (Sigma walk-forward seul, sans départage Verdict)', S, set()), ('Accord WF (Sigma walk-forward + départage Verdict)', S, V), ('Accord WF + Élites actuel (contaminé)', SE, V)):
    Lg, T = ticket(src[['i', 's', 'moteur', 'cote', 'gagne', 'jour', 'marche']], vv); out[nom] = (Lg, T)
    print('\n==', nom); print(ligne('jambes 2011-26', Lg))
    for a, b, lab in ((2011, 2016, '2011-16'), (2016, 2021, '2016-21'), (2021, 2026, '2021-26')): print('  ' + ligne(lab, Lg[(Lg.Y >= a) & (Lg.Y < b)]))
    print('  par saison :', ' '.join(f'{y}:{x.gagne.mean()*100:.0f}({len(x)})' for y, x in Lg.groupby('Y')))
    print(f'  tickets entiers : {T.gagne.mean()*100:.1f}% sur {len(T)} | {T.jambes.mean():.1f} jambes, cote {T.cote.mean():.2f}')
    print('  par marché (≥ 100 paris) :'); m = Lg.groupby('marche').gagne.agg(['mean', 'size']); m = m[m['size'] >= 100].sort_values('size', ascending=False)
    for k, r in m.iterrows(): print(f'     {k:35s} {r["mean"]*100:5.1f}% ({int(r["size"])})')
# Sigma walk-forward seul (tous ses paris) et contrôle « la cote seule » : même marché, même fenêtre de cote, sans conditions
print('\n== Sigma walk-forward, tous ses paris :', ligne('', S.assign(jour=S.jour)))
pickle.dump((S, out), open(os.path.join(DONNEES, 'accord_wf.pkl'), 'wb'))
# ---- Témoin « la cote seule » : pour chaque pari, réussite de TOUS les matchs du même marché à la même cote (au centime) dans les saisons
# précédentes seulement. Surplus = réussite réelle - témoin : ce que les conditions apportent au-delà du prix.
import json
MKS = sorted(set(S.marche)); rows = []
for k, m in enumerate(M):
    for mk in MKS:
        c = SR.cote(m['cotes'], *mk.split('|', 1))
        if c and 1.26 <= c <= 1.80: rows.append((mk, round(c, 2), yr(m['jour']), SR.gagne(*mk.split('|', 1), m['h'], m['a'])))
B = pd.DataFrame(rows, columns=['marche', 'c', 'Y', 'g']).groupby(['marche', 'c', 'Y']).g.agg(['sum', 'size']).reset_index().sort_values('Y')
B[['cs', 'cn']] = B.groupby(['marche', 'c'])[['sum', 'size']].cumsum() - B[['sum', 'size']].values   # cumul des saisons ANTÉRIEURES
tem = {(r.marche, r.c, r.Y): r.cs / r.cn for r in B.itertuples() if r.cn >= 30}
def temoin(x): return np.array([tem.get((mk, round(c, 2), y), np.nan) for mk, c, y in zip(x.marche, x.cote, x.Y)])
print('\n== Témoin « la cote seule » (saisons antérieures, même marché, même cote)')
for nom, (Lg, T) in out.items():
    t = temoin(Lg); ok = ~np.isnan(t)
    print(f'{nom}: réel {Lg.gagne.values[ok].mean()*100:.1f}% | témoin {t[ok].mean()*100:.1f}% | surplus {(Lg.gagne.values[ok].mean()-t[ok].mean())*100:+.1f} pt ({ok.sum()} paris)')
t = temoin(S); ok = ~np.isnan(t); print(f'Sigma WF tous paris: réel {S.gagne.values[ok].mean()*100:.1f}% | témoin {t[ok].mean()*100:.1f}% | surplus {(S.gagne.values[ok].mean()-t[ok].mean())*100:+.1f} pt ({ok.sum()})')
# ---- Mêmes matchs : sur les matchs du ticket strict, ce que disent Élites (actuel) et Verdict TIENT (n'importe quel marché) s'ils jouent aussi ce match
Lg = out['Accord WF strict (Sigma walk-forward seul, sans départage Verdict)'][0]; ids = set(Lg.i)
Vd = A[(A.moteur == 'Verdict') & A.i.isin(ids)].sort_values('cote').drop_duplicates('i'); Ed = E[E.i.isin(ids)].sort_values('cote').drop_duplicates('i')
print('\n== Mêmes matchs que le ticket strict')
for nom, x in (('Verdict TIENT (son pari le moins coté)', Vd), ('Élites actuel', Ed)):
    y = Lg[Lg.i.isin(x.i)]
    print(f'{nom}: {len(x)} matchs communs | moteur seul {x.gagne.mean()*100:.1f}% (cote {x.cote.mean():.2f}) | Sigma WF sur ces matchs {y.gagne.mean()*100:.1f}% (cote {y.cote.mean():.2f}) | Sigma WF hors de ces matchs {Lg[~Lg.i.isin(x.i)].gagne.mean()*100:.1f}%')
# ---- Tickets de chaque moteur seul, mêmes jours
Vt = A[A.moteur == 'Verdict'].copy(); Vt = Vt[Vt.jour.map(yr).isin(Ys)]
for nom, src in (('Verdict TIENT seul', Vt), ('Élites seul (actuel)', E)):
    L2, T2 = ticket(src[['i', 's', 'moteur', 'cote', 'gagne', 'jour', 'marche']], set())
    print(ligne(f'ticket {nom}', L2), f'| tickets entiers {T2.gagne.mean()*100:.1f}% sur {len(T2)}')
