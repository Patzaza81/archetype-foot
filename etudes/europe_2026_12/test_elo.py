import json, numpy as np, pandas as pd, collections
import sys, os; sys.path.insert(0, os.path.dirname(__file__)); from elo import run
P = json.load(open(os.path.join(os.path.dirname(__file__), 'elo_params.json'))); rows, R = run(P['K'], P['H'], P['NEW'])
sig = lambda x: 1 / (1 + np.exp(-x))
L = []
hist = collections.defaultdict(list)                                    # matchs européens à l'extérieur de chaque club (buts marqués)
hist_dom = collections.defaultdict(list)
for d, m in rows:
    pnl = sig(P['a1'] + P['b'] * d); pw = sig(P['a2'] + P['b'] * d); pn = pnl - pw; pl = 1 - pnl
    h, a = m['h'], m['a']
    O = {'1': (pw, h > a), '2': (pl, h < a), '1X': (pnl, h >= a), 'X2': (pn + pl, h <= a), '12': (pw + pl, h != a)}
    k = max(O, key=lambda x: O[x][0])
    va = [x for x in hist[m['ext_id']]][-6:]; vh = hist_dom[m['dom_id']][-6:]
    L.append(dict(saison=m['saison'], comp=m['competition'], date=m['date'], match=f"{m['domicile']} - {m['exterieur']}", marche=k, p=O[k][0], win=O[k][1],
                  vis_ext_marques=np.mean([x[0] for x in va]) if len(va) >= 3 else np.nan, vis_ext_n=len(va),
                  dom_dom_encaisses=np.mean([x[1] for x in vh]) if len(vh) >= 3 else np.nan, neutre=m['neutre'], tour=m['tour']))
    if not m['neutre']:
        hist[m['ext_id']].append((a, h)); hist_dom[m['dom_id']].append((h, a))
T = pd.DataFrame(L); 
TEST = T[(T.saison >= '2016-17')]
print(f"Test 2016-17 -> 2025-26 (jamais utilisé pour régler l'Elo) : {len(TEST)} matchs")
for t in (0.70, 0.75, 0.80, 0.85, 0.88, 0.90):
    x = TEST[TEST.p >= t]
    print(f'  favori Elo >= {t}: {x.win.mean()*100:5.1f}% ({len(x)})  prévu {x.p.mean()*100:.1f}% | marchés {x.marche.value_counts().to_dict()}')
print('\n  + visiteur marque <= 1 but par match à l\'extérieur en coupe d\'Europe (6 derniers, 3 min) :')
for t in (0.75, 0.80, 0.85, 0.88):
    x = TEST[(TEST.p >= t) & (TEST.vis_ext_marques <= 1.0)]; y = TEST[(TEST.p >= t) & (TEST.vis_ext_marques > 1.0)]
    print(f'  favori >= {t}: avec la condition {x.win.mean()*100:5.1f}% ({len(x)}) | visiteur qui marque plus {y.win.mean()*100:5.1f}% ({len(y)})')
