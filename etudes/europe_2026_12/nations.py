import json, glob, numpy as np, pandas as pd, collections
AF = 'data/historique_europe/internationaux'
M = sorted([m for f in sorted(glob.glob(f'{AF}/*.json')) for m in json.load(open(f))], key=lambda m: m['date'])
def kf(c):
    c = c.lower()
    if c == 'fifa world cup': return 60
    if c in ('uefa euro', 'copa américa', 'african cup of nations', 'afc asian cup', 'gold cup'): return 50
    if 'qualification' in c or 'nations league' in c: return 40
    if c == 'friendly': return 20
    return 30
sig = lambda x: 1 / (1 + np.exp(-x))
R = collections.defaultdict(lambda: 1500.0); rows = []
H = collections.defaultdict(list)
for m in M:
    d = R[m['domicile']] - R[m['exterieur']] + (0 if m['neutre'] else 100)
    rows.append((d, m, H[(m['exterieur'], 'E')][-6:], H[(m['domicile'], 'D')][-6:]))
    e = 1 / (1 + 10 ** (-d / 400)); s = 1 if m['h'] > m['a'] else .5 if m['h'] == m['a'] else 0; g = abs(m['h'] - m['a'])
    mult = 1 if g <= 1 else 1.5 if g == 2 else (11 + g) / 8; k = kf(m['competition']) * mult
    R[m['domicile']] += k * (s - e); R[m['exterieur']] -= k * (s - e)
    if not m['neutre']: H[(m['domicile'], 'D')].append((m['h'], m['a'])); H[(m['exterieur'], 'E')].append((m['a'], m['h']))
# logit ordonné appris sur 2000-2017, matchs officiels (hors amicaux)
tr = [(d, m) for d, m, _, _ in rows if '2000' <= m['date'][:4] <= '2017' and m['competition'] != 'Friendly']
dd = np.array([x[0] for x in tr]); hh = np.array([x[1]['h'] for x in tr]); aa = np.array([x[1]['a'] for x in tr]); best = None
for b in np.arange(0.002, 0.012, 0.0005):
    for a1 in np.arange(0.2, 1.6, 0.05):
        for a2 in np.arange(-1, 0.4, 0.05):
            pn, pw = sig(a1 + b * dd), sig(a2 + b * dd); p = np.where(hh > aa, pw, np.where(hh == aa, pn - pw, 1 - pn)); ll = np.log(np.clip(p, 1e-9, 1)).mean()
            if best is None or ll > best[0]: best = (ll, a1, a2, b)
_, a1, a2, b = best; print('logit appris 2000-2017 : a1 %.2f a2 %.2f b %.4f' % (a1, a2, b))
L = []
for d, m, lo, lh in rows:
    if m['date'] < '2018-01-01': continue
    pnl, pw = sig(a1 + b * d), sig(a2 + b * d); pn = pnl - pw; pl = 1 - pnl; h, a = m['h'], m['a']
    O = {'1X': (pnl, h >= a), 'X2': (pn + pl, h <= a)}; k = max(O, key=lambda x: O[x][0])
    adv = lo if k == '1X' else lh
    L.append(dict(comp=m['competition'], annee=m['date'][:4], marche=k, p=O[k][0], win=O[k][1], neutre=m['neutre'], adv_marq=np.mean([x[0] for x in adv]) if len(adv) >= 3 else np.nan))
T = pd.DataFrame(L)
for lbl, sel in (('Ligue des nations (UEFA)', T.comp == 'UEFA Nations League'), ('Éliminatoires de l\'Euro', T.comp == 'UEFA Euro qualification'), ('Tous matchs officiels 2018-2026', T.comp != 'Friendly')):
    X = T[sel]; print(f'== {lbl} : {len(X)} matchs')
    for t in (0.80, 0.85, 0.88, 0.90):
        x = X[X.p >= t]; y = x[x.adv_marq <= 1.0]
        print(f'   favori >= {t}: {x.win.mean()*100:5.1f}% ({len(x)}) prévu {x.p.mean()*100:.1f}% | + adversaire <= 1 but dans son lieu : {y.win.mean()*100:5.1f}% ({len(y)})')
