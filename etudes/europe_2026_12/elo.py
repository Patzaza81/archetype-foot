# Elo des clubs en coupes d'Europe : départ = moyenne des clubs du même pays (moins un écart), avantage du terrain, marge de buts.
import json, math, numpy as np, collections, itertools
import glob
M = [m for f in sorted(glob.glob('data/historique_europe/coupes/*.json')) for m in json.load(open(f))]; M.sort(key=lambda m: (m['date'], m['competition']))
def run(K=30, H=60, NEW=60, BASE=1350, avec_proba=None):
    R = {}; pays = collections.defaultdict(list); rows = []
    def r0(t, p):
        if t not in R:
            v = [R[x] for x in pays[p]]; R[t] = (np.mean(v) - NEW) if v else BASE; pays[p].append(t)
        return R[t]
    for m in M:
        rh, ra = r0(m['dom_id'], m['pays_dom']), r0(m['ext_id'], m['pays_ext'])
        d = rh - ra + (0 if m['neutre'] else H)
        rows.append((d, m))
        e = 1 / (1 + 10 ** (-d / 400)); s = 1 if m['h'] > m['a'] else 0.5 if m['h'] == m['a'] else 0
        g = abs(m['h'] - m['a']); mult = 1 if g <= 1 else 1.5 if g == 2 else (11 + g) / 8
        R[m['dom_id']] += K * mult * (s - e); R[m['ext_id']] -= K * mult * (s - e)
    return rows, R
def ajuste(rows, saisons):
    # logit ordonné : P(dom ne perd pas) = sig(a1 + b d), P(dom gagne) = sig(a2 + b d) ; moindres carrés de log-vraisemblance par recherche
    d = np.array([r[0] for r in rows if r[1]['saison'] in saisons]); h = np.array([r[1]['h'] for r in rows if r[1]['saison'] in saisons]); a = np.array([r[1]['a'] for r in rows if r[1]['saison'] in saisons])
    best = None
    for b in np.arange(0.002, 0.012, 0.0005):
        for a1 in np.arange(0.4, 1.6, 0.05):
            for a2 in np.arange(-0.8, 0.4, 0.05):
                pn = 1 / (1 + np.exp(-(a1 + b * d))); pw = 1 / (1 + np.exp(-(a2 + b * d)))
                p = np.where(h > a, pw, np.where(h == a, pn - pw, 1 - pn)); ll = np.log(np.clip(p, 1e-9, 1)).mean()
                if best is None or ll > best[0]: best = (ll, a1, a2, b)
    return best
APP = {f'{y}-{str(y+1)[2:]}' for y in range(1999, 2016)} | {'1999-00'}
if __name__ == '__main__':
    res = []
    for K, H, NEW in itertools.product((20, 30, 40), (40, 60, 80, 100), (50, 100, 150)):
        rows, _ = run(K, H, NEW); b = ajuste([r for r in rows if r[1]['saison'] >= '2003-04'], APP)
        res.append((b[0], K, H, NEW, b[1:]))
    res.sort(reverse=True)
    for r in res[:5]: print('log-vraisemblance %.4f K=%d H=%d nouveau=-%d  a1=%.2f a2=%.2f b=%.4f' % (r[0], r[1], r[2], r[3], *r[4]))
    json.dump(dict(K=res[0][1], H=res[0][2], NEW=res[0][3], a1=res[0][4][0], a2=res[0][4][1], b=res[0][4][2]), open('elo_params.json', 'w'))
