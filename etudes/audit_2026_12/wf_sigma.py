import os; ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.join(ICI, '..', '..'); DONNEES = os.environ.get('AUDIT_DONNEES', os.path.join(ICI, 'donnees'))
# Sigma en walk-forward : pour chaque saison testée Y, la procédure de recherche de Sigma (millions -> choisir -> portefeuille)
# est relancée avec SEULEMENT le passé : recherche sur Y-6..Y-2 (5 saisons), validation sur Y-1 (rôle de l'archive), test sur Y.
# Seuils identiques à la production : stockage pire saison >= 0,70 (n >= 20/saison) ; choix pire >= 0,75 et validation >= 0,72 (>= 30) ;
# portefeuille validation >= 0,75 (>= 40), ordre = réussite des 5 saisons, un pari par match, première règle remplie (avec sa cote).
import sys, pickle, numpy as np, pandas as pd, time
sys.path.insert(0, RACINE); sys.path.insert(0, ICI)
import moteur_sigma.regle as SR
from selections import predicat
M = pickle.load(open(os.path.join(DONNEES, 'base.pkl'), 'rb'))
F = pd.read_pickle(os.path.join(DONNEES, 'F.pkl')); import json; MARCHES = json.load(open(os.path.join(ICI, 'marches_fiables.json')))   # marchés dont la cote reconstruite concorde avec la vraie (controle_cotes.py)   # marchés BetPawa calibrés (accord >= 0,93), liste de la recherche d'origine
FEAT = ['hM','hC','hV','hN','hD','hT2','hF2','hZ','hCS','aM','aC','aV','aN','aD','aT2','aF2','aZ','aCS','dM','dC','SM','TOT','pN','pO','p1']
FENETRES = [1.30, 1.35, 1.40, 1.50, 1.60, 1.80]; EPS = 1e-9
ok = F[FEAT[0]].notna().values; sais = F.saison.values; H, A = F.h.values, F.a.values; X = F[FEAT].values.astype(float)
MK = []
for mk in MARCHES:
    k, s = mk.split('|', 1); f = predicat(k, s)
    if f is None: continue
    c = np.array([SR.cote(m['cotes'], k, s) or np.nan for m in M], float)
    MK.append((f'{k}|{s}', f(H, A), c))
print(len(MK), 'marchés', flush=True)
def chercher(Y):
    tr = [Y-6, Y-5, Y-4, Y-3, Y-2]; va = Y-1; res = []
    for mk, w, c in MK:
        for cmax in FENETRES:
            base = ok & (c >= 1.26 - EPS) & (c <= cmax + EPS)
            itr = base & np.isin(sais, tr)
            if itr.sum() < 500: continue
            idx = np.where(base & (np.isin(sais, tr) | (sais == va)))[0]; Xi = X[idx]; ftr = np.isin(sais[idx], tr)
            conds, lab = [], []
            for j, cname in enumerate(FEAT):
                v = Xi[:, j]; q = np.unique(np.round(np.nanquantile(v[ftr], np.arange(.1, .91, .1)), 3))
                for t in q: conds.append(v >= t); lab.append((cname, '>=', float(t))); conds.append(v <= t); lab.append((cname, '<=', float(t)))
            C = np.array(conds, dtype=np.float32); wi = w[idx]; si = sais[idx]
            pr = lambda a, b: C[:, a] @ C[:, b].T                     # comptages restreints aux colonnes utiles (identique, plus rapide)
            nS = np.stack([pr(si == y, si == y) for y in tr]); wS = np.stack([pr((si == y) & wi, (si == y) & wi) for y in tr])
            nA = pr(si == va, si == va); wA = pr((si == va) & wi, (si == va) & wi)
            r = wS / np.maximum(nS, 1); good = (nS.min(0) >= 20) & (r.min(0) >= 0.70)
            good &= (r.min(0) >= 0.75) & (nA >= 30) & (wA >= 0.72 * nA)        # filtres de choisir.py appliqués tout de suite (même résultat, moins de mémoire)
            iu = np.triu_indices(C.shape[0]); sel = good[iu]
            for i, j in zip(iu[0][sel], iu[1][sel]):
                res.append((mk, cmax, lab[i], lab[j] if j != i else None, nS[:, i, j].tolist(), wS[:, i, j].tolist(), float(nA[i, j]), float(wA[i, j])))
    R = pd.DataFrame(res, columns=['marche', 'cmax', 'c1', 'c2', 'n', 'w', 'na', 'wa'])
    if R.empty: return R
    n = np.array(R.n.tolist()); w = np.array(R.w.tolist()); R['pire'] = (w / n).min(1); R['tot'] = n.sum(1); R['taux'] = w.sum(1) / n.sum(1)
    R['arch'] = R.wa / R.na.replace(0, np.nan)
    B = R[(R.pire >= 0.75) & (R.na >= 30) & (R.arch >= 0.72)]                      # choisir.py
    B = B.sort_values('tot', ascending=False).groupby('marche').head(1)
    return B[(B.arch >= 0.75) & (B.na >= 40)].sort_values('taux', ascending=False)  # portefeuille.py (seuil 0,75)
def appliquer(Pf, Y):
    te = np.where(ok & (sais == Y))[0]; choix = np.full(len(te), -1); out = []
    D = {mk: (w, c) for mk, w, c in MK}
    for j, r in enumerate(Pf.itertuples()):
        w, c = D[r.marche]; m = (c[te] >= 1.26 - EPS) & (c[te] <= r.cmax + EPS)
        for cc in (r.c1, r.c2):
            if cc: v = X[te, FEAT.index(cc[0])]; m &= (v >= cc[2] - EPS) if cc[1] == '>=' else (v <= cc[2] + EPS)
        nv = m & (choix < 0); choix[nv] = j
        out += [(int(te[k]), r.marche, float(c[te[k]]), bool(w[te[k]]), j) for k in np.where(nv)[0]]
    return out
P, PF = [], {}; t0 = time.time()
for Y in range(2011, 2026):
    Pf = chercher(Y); PF[Y] = Pf; b = appliquer(Pf, Y) if len(Pf) else []; P += [(Y,) + x for x in b]
    g = np.mean([x[3] for x in b]) if b else float('nan')
    print(f'test {Y}-{(Y+1)%100:02d} : {len(Pf)} règles (choisies sur {Y-6}-{Y-2}, validées sur {Y-1}) -> {len(b)} paris, {g*100:.1f}% ({time.time()-t0:.0f} s)', flush=True)
    pickle.dump((P, PF), open(os.path.join(DONNEES, 'wf_sigma.pkl'), 'wb'))
