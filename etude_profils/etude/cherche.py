"""Recherche des profils gagnants récurrents : conditions simples et croisées (2 mesures), seuils = déciles des données,
découverte sur la 1re période, contrôle sur la période suivante (jamais vue pendant la recherche). Seuls les paris à cote >= 1.26."""
import numpy as np, pandas as pd, json, math, sys
df = pd.read_pickle('/tmp/etude/ds.pkl')
h, a = df.h.values, df.a.values
MARCHES = {   # nom: (gagne, colonne cote)
 'Victoire domicile': (h > a, 'c_1'), 'Nul': (h == a, 'c_N'), 'Victoire extérieur': (h < a, 'c_2'),
 'Domicile ou nul': (h >= a, 'c_1N'), 'Extérieur ou nul': (h <= a, 'c_N2'), 'Pas de nul': (h != a, 'c_12'),
 'Plus de 1,5 buts': (h + a >= 2, 'c_o1.5'), 'Plus de 2,5 buts': (h + a >= 3, 'c_o2.5'), 'Moins de 2,5 buts': (h + a <= 2, 'c_u2.5'),
 'Moins de 3,5 buts': (h + a <= 3, 'c_u3.5'), 'Moins de 4,5 buts': (h + a <= 4, 'c_u4.5'), 'Plus de 3,5 buts': (h + a >= 4, 'c_o3.5'),
 'Les deux marquent : oui': ((h > 0) & (a > 0), 'c_btts_oui'), 'Les deux marquent : non': ((h == 0) | (a == 0), 'c_btts_non'),
 'Domicile marque 1+': (h >= 1, 'c_ho0.5'), 'Domicile marque 2+': (h >= 2, 'c_ho1.5'), 'Domicile marque moins de 2,5': (h <= 2, 'c_hu2.5'),
 'Extérieur marque 1+': (a >= 1, 'c_ao0.5'), 'Extérieur marque 2+': (a >= 2, 'c_ao1.5'), 'Extérieur marque moins de 1,5': (a <= 1, 'c_au1.5'),
 'Extérieur marque moins de 2,5': (a <= 2, 'c_au2.5'), 'Domicile marque moins de 1,5': (h <= 1, 'c_hu1.5'),
 'Domicile +1,5 (ne perd pas par 2)': (h - a >= -1, 'c_hcp1.5_dom'), 'Extérieur +1,5 (ne perd pas par 2)': (a - h >= -1, 'c_hcp-1.5_ext'),
 'Domicile −1,5 (gagne par 2+)': (h - a >= 2, 'c_hcp-1.5_dom'), 'Extérieur −1,5 (gagne par 2+)': (a - h >= 2, 'c_hcp1.5_ext'),
 'Dom. ou nul + moins de 3,5': ((h >= a) & (h + a <= 3), 'c_1N_u3.5'), 'Dom. ou nul + plus de 1,5': ((h >= a) & (h + a >= 2), 'c_1N_o1.5'),
 'Ext. ou nul + moins de 3,5': ((h <= a) & (h + a <= 3), 'c_N2_u3.5'), 'Ext. ou nul + plus de 1,5': ((h <= a) & (h + a >= 2), 'c_N2_o1.5'),
 'Dom. ou nul + moins de 4,5': ((h >= a) & (h + a <= 4), 'c_1N_u4.5'), 'Ext. ou nul + moins de 4,5': ((h <= a) & (h + a <= 4), 'c_N2_u4.5'),
 'Pas de nul + plus de 1,5': ((h != a) & (h + a >= 2), 'c_12_o1.5'), 'Pas de nul + plus de 2,5': ((h != a) & (h + a >= 3), 'c_12_o2.5'),
}
FEAT = {
 'h_GF': 'buts marqués par match du domicile chez lui', 'h_GA': 'buts encaissés du domicile chez lui', 'h_V': 'victoires du domicile chez lui',
 'h_N': 'nuls du domicile chez lui', 'h_D': 'défaites du domicile chez lui', 'h_CS': 'matchs sans encaisser du domicile chez lui',
 'h_ZM': 'matchs sans marquer du domicile chez lui', 'h_M2': 'matchs à 2 buts marqués+ du domicile chez lui', 'h_E2': 'matchs à 2 buts encaissés+ du domicile chez lui',
 'h_O25': 'matchs à 3 buts+ chez le domicile', 'h_U35': 'matchs à 3 buts max chez le domicile', 'h_BT': 'matchs où les deux marquent chez le domicile',
 'h_PPG': 'points par match du domicile chez lui', 'h_DIFF': 'différence de buts par match du domicile chez lui',
 'a_GF': "buts marqués par match de l'extérieur en déplacement", 'a_GA': "buts encaissés de l'extérieur en déplacement", 'a_V': "victoires de l'extérieur en déplacement",
 'a_N': "nuls de l'extérieur en déplacement", 'a_D': "défaites de l'extérieur en déplacement", 'a_CS': "matchs sans encaisser de l'extérieur en déplacement",
 'a_ZM': "matchs sans marquer de l'extérieur en déplacement", 'a_M2': "matchs à 2 buts marqués+ de l'extérieur en déplacement", 'a_E2': "matchs à 2 buts encaissés+ de l'extérieur en déplacement",
 'a_O25': "matchs à 3 buts+ de l'extérieur en déplacement", 'a_U35': "matchs à 3 buts max de l'extérieur en déplacement", 'a_BT': "matchs où les deux marquent, extérieur en déplacement",
 'a_PPG': "points par match de l'extérieur en déplacement", 'a_DIFF': "différence de buts par match de l'extérieur en déplacement",
 'td_PPG': 'points par match du domicile (saison)', 'te_PPG': "points par match de l'extérieur (saison)", 'td_DIFF': 'différence de buts par match du domicile (saison)',
 'te_DIFF': "différence de buts par match de l'extérieur (saison)", 'f5d_PPG': 'points par match du domicile sur 5 derniers', 'f5e_PPG': "points par match de l'extérieur sur 5 derniers",
 'ecart_pts': 'écart de points (domicile − extérieur)', 'ecart_ppg': 'écart de points par match (domicile − extérieur)', 'ecart_ppg_lieu': 'écart de points par match, chacun à son lieu',
 'att_dom': 'buts marqués du domicile chez lui + encaissés de l\'extérieur dehors', 'att_ext': 'buts marqués de l\'extérieur dehors + encaissés du domicile chez lui',
 'total_croise': 'total croisé (les deux croisements additionnés)', 'ecart_croise': 'écart croisé (croisement domicile − croisement extérieur)',
 'somme_marques': 'buts marqués des deux équipes, chacune à son lieu', 'somme_encaisses': 'buts encaissés des deux équipes, chacune à son lieu',
 'ch_buts': 'buts par match du championnat', 'ch_vdom': 'victoires à domicile dans le championnat', 'h_n': 'matchs du domicile chez lui', 'a_n': "matchs de l'extérieur dehors",
}
dates = np.sort(df.date.unique()); COUPE = df.date.quantile(0.7, interpolation='nearest') if False else sorted(df.date)[int(len(df)*0.7)]
dec = (df.date < COUPE).values; val = ~dec
conds, noms = [], []
for f in FEAT:
    x = df[f].values.astype(float); q = np.unique(np.nanquantile(x[dec], np.linspace(0.1, 0.9, 9)))
    for t in q:
        conds.append(np.nan_to_num(x, nan=-1e9) >= t); noms.append((f, '>=', round(float(t), 3)))
        conds.append(np.nan_to_num(x, nan=1e9) <= t); noms.append((f, '<=', round(float(t), 3)))
C = np.array(conds).T.astype(np.float32)          # matchs x conditions
def wilson(k, n, z=1.96):
    n = np.maximum(n, 1e-9); p = k/n
    return (p + z*z/(2*n) - z*np.sqrt(p*(1-p)/n + z*z/(4*n*n)))/(1 + z*z/n)
res = []
for nom, (y, cc) in MARCHES.items():
    c = df[cc].values.astype(float); jouable = np.nan_to_num(c) >= 1.26
    D = dec & jouable; V = val & jouable
    if D.sum() < 50: continue
    yD = (y & D).astype(np.float32); base_d, base_v = y[D].mean(), y[V].mean() if V.sum() else math.nan
    CD = C * D[:, None]
    n2 = CD.T @ C; k2 = (CD * yD[:, None]).T @ C   # paires (diagonale = simples)
    lb = wilson(k2, n2); lb[n2 < 30] = 0
    iu = np.triu_indices(len(noms))
    ordre = np.argsort(-lb[iu])[:4000]
    vus = []
    for o in ordre:
        i, j = iu[0][o], iu[1][o]
        if noms[i][0] == noms[j][0] and i != j: continue
        m = (C[:, i] > 0) & (C[:, j] > 0)
        nv = (m & V).sum(); kv = (y & m & V).sum()
        if nv < 15: continue
        # profil trop semblable à un déjà retenu (mêmes matchs à plus de 80 %) : écarté
        if any(((m & D) & (w & D)).sum() >= 0.8*min((m & D).sum(), (w & D).sum()) for w in vus): continue
        vus.append(m)
        ct = c[m & V]; g = y[m & V]
        res.append(dict(marche=nom, base_decouverte=round(float(base_d), 3), base_controle=round(float(base_v), 3),
                        conds=[noms[i]] + ([noms[j]] if i != j else []), n_d=int(n2[i, j]), taux_d=round(float(k2[i, j]/n2[i, j]), 3), lb_d=round(float(lb[i, j]), 3),
                        n_v=int(nv), taux_v=round(float(kv/nv), 3), cote_v=round(float(ct.mean()), 3), rend_v=round(float(np.where(g, ct-1, -1).mean()), 3),
                        cote_d=round(float(c[m & D].mean()), 3), rend_d=round(float(np.where(y[m & D], c[m & D]-1, -1).mean()), 3)))
        if len(vus) >= 12: break
json.dump(dict(coupe=COUPE, n_dec=int(dec.sum()), n_val=int(val.sum()), res=res), open('/tmp/etude/res.json', 'w'), ensure_ascii=False)
print(COUPE, dec.sum(), val.sum(), len(res))
