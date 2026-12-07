import json, numpy as np, pandas as pd, collections
import sys, os; sys.path.insert(0, os.path.dirname(__file__)); from elo import run
P = json.load(open(os.path.join(os.path.dirname(__file__), 'elo_params.json'))); rows, _ = run(P['K'], P['H'], P['NEW'])
sig = lambda x: 1 / (1 + np.exp(-x))
H = collections.defaultdict(list)          # (club, lieu) -> [(marqués, encaissés)] en coupe d'Europe
L = []
for d, m in rows:
    pnl = sig(P['a1'] + P['b'] * d); pw = sig(P['a2'] + P['b'] * d); pn = pnl - pw; pl = 1 - pnl; h, a = m['h'], m['a']
    O = {'1X': (pnl, h >= a), 'X2': (pn + pl, h <= a)}
    k = max(O, key=lambda x: O[x][0]); fav_dom = k == '1X'
    fav, out = (m['dom_id'], m['ext_id']) if fav_dom else (m['ext_id'], m['dom_id'])
    lf = H[(fav, 'D' if fav_dom else 'E')][-6:]; lo = H[(out, 'E' if fav_dom else 'D')][-6:]
    f = lambda l, i: np.mean([x[i] for x in l]) if len(l) >= 3 else np.nan
    pts = lambda l: np.mean([3 if x[0] > x[1] else 1 if x[0] == x[1] else 0 for x in l]) if len(l) >= 3 else np.nan
    L.append(dict(saison=m['saison'], marche=k, p=O[k][0], win=O[k][1], d=abs(d), ko=not str(m['tour']).startswith(('Group', 'Gruppe', 'League', 'Groupe')) ,
                  out_marq=f(lo, 0), out_enc=f(lo, 1), out_pts=pts(lo), fav_marq=f(lf, 0), fav_enc=f(lf, 1), fav_pts=pts(lf),
                  meme_pays=m['pays_dom'] == m['pays_ext'], neutre=m['neutre']))
    if not m['neutre']: H[(m['dom_id'], 'D')].append((h, a)); H[(m['ext_id'], 'E')].append((a, h))
T = pd.DataFrame(L); T = T[(T.saison >= '2016-17') & (T.p >= 0.80)].reset_index(drop=True); T['ko'] = T.ko.astype(float)

F = ['p', 'out_marq', 'out_enc', 'out_pts', 'fav_marq', 'fav_enc', 'fav_pts', 'ko']
S1 = ['2016-17', '2017-18', '2018-19', '2019-20', '2020-21']; S2 = ['2021-22', '2022-23', '2023-24', '2024-25', '2025-26']
def cherche(choix, nmin=25):
    sel = np.ones(len(T), bool); conds = []
    def sc(m):
        r = [T.win[m & (T.saison == y)] for y in choix]
        return None if min(len(x) for x in r) < nmin else min(x.mean() for x in r)
    best = sc(sel)
    for _ in range(3):
        cand = None
        for c in F:
            v = T[c].values
            for q in np.unique(np.round(np.nanquantile(v[sel & T.saison.isin(choix)], np.arange(.1, .91, .1)), 2)):
                for op in ('>=', '<='):
                    mm = sel & ((v >= q) if op == '>=' else (v <= q)); r = sc(mm)
                    if r is not None and (cand is None or r > cand[0]): cand = (r, (c, op, float(q)), mm)
        if not cand or cand[0] < best + 0.005: break
        best, sel = cand[0], cand[2]; conds.append(cand[1])
    return conds
def appl(co):
    mm = np.ones(len(T), bool)
    for c, op, q in co: mm &= (T[c].values >= q) if op == '>=' else (T[c].values <= q)
    return mm
for ch, te in ((S1, S2), (S2, S1)):
    co = cherche(ch); mm = appl(co); a, b = mm & T.saison.isin(ch), mm & T.saison.isin(te)
    print(f'choix {ch[0]}..{ch[-1]} : {co}\n   choix {T.win[a].mean()*100:.1f}% ({a.sum()}) -> TEST {T.win[b].mean()*100:.1f}% ({b.sum()}) | saisons test', ' '.join(f'{T.win[b & (T.saison == y)].mean()*100:.0f}' for y in te))
