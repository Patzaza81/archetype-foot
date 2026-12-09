# Étude du 09/12/2026 : le moteur Europe (probabilités non plafonnées) contre les vraies cotes BetPawa, matchs européens joués de l'archive.
# Lancer depuis la racine : python etudes/europe_2026_12/sigma_europe_moteur.py (archive lue par moteur_sigma_europe.suivi.charger_matchs).
import sys, json, pickle, collections
sys.path.insert(0,'.')
from moteur_europe.model import build_model_europe
from moteur_europe.socle.markets import derive_markets, gagne
from moteur_europe.core import marche_exclu
d=json.load(open('data/europe/entrees_europe.json'))
from moteur_sigma_europe.suivi import charger_matchs
A={str(m.get('match_id') or m.get('id')):m for m in charger_matchs(avec_futurs=False)}
R=[]; nj=0
for m in d['matchs']:
    a=A.get(m['match_id']); sc=m.get('score') or {}
    h,aa=(sc.get('buts_dom'),sc.get('buts_ext'))
    if h is None and a and a.get('h') is not None: h,aa=a['h'],a['a']
    if h is None: continue
    nj+=1; e=m['entree']
    try: mod=build_model_europe(e['europe_dom'],e['europe_ext'],e['ligue_dom'],e['ligue_ext'])
    except ValueError as x: continue
    P=derive_markets(mod,[x for x in e.get('handicap_lines',()) if abs(float(x))<=2])
    for k,p in P.items():
        if marche_exclu(k) or k not in e['odds']: continue
        c=float(e['odds'][k])
        if c<=1: continue
        R.append(dict(mid=m['match_id'],jour=m['date'],comp=m['competition_code'],k=k,p=p,c=c,w=bool(gagne(k,h,aa)),lh=mod.lambda_home if hasattr(mod,'lambda_home') else None))
print('joués',nj,'évalués',len({r['mid'] for r in R}))
import pandas as pd
T=pd.DataFrame(R); T['pb']=1/T.c; T['ecart']=T.p-T.pb
B=T[(T.c>=1.26)]
print('\nTous paris cote>=1.26 : par écart moteur Europe - cote BetPawa')
for lo,hi in ((-1,-.1),(-.1,0),(0,.05),(.05,.10),(.10,.15),(.15,1)):
    s=B[(B.ecart>=lo)&(B.ecart<hi)]; print(f' écart {lo:+.2f}..{hi:+.2f}: {s.w.mean()*100:5.1f}% ({len(s)}) cote moy {s.c.mean():.2f}')
print('\ncote 1.26-1.60, proba moteur Europe >= seuil')
C=T[(T.c>=1.26)&(T.c<=1.60)]
for s in (.6,.65,.7,.75,.8,.85):
    x=C[C.p>=s]; print(f' p>={s}: {x.w.mean()*100:5.1f}% ({len(x)}, {x.mid.nunique()} matchs) cote moy {x.c.mean():.2f}')
print('\npar marché (cote 1.26-1.60, p moteur >= 0.70)')
x=C[C.p>=.70]
for k,g in sorted(x.groupby('k'),key=lambda t:-len(t[1])):
    if len(g)>=5: print(f'  {k:18s} {g.w.mean()*100:5.1f}% ({len(g)})  cote {g.c.mean():.2f}  p {g.p.mean():.2f}')
