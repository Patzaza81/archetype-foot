import pickle,numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
O=pickle.load(open('/tmp/buts/ds.pkl','rb'))
per=np.array([0 if o['jour']<='2026-11-07' else 1 if o['jour']<='2026-11-28' else 2 for o in O])
FE=[k for k in sorted(O[0]['f']) if not k.startswith('p_')]
X=np.array([[np.nan if o['f'][k] is None else float(o['f'][k]) for k in FE] for o in O]); med=np.nanmedian(X[per<2],0); X=np.where(np.isnan(X),med,X)
hf=np.array([o['hf'] for o in O]); ha=np.array([o['ha'] for o in O]); t=hf+ha; dc=hf>=ha
mot=np.array([o['src']=='moteur' for o in O])
LIG={'1.5_plus':dc&(t>=2),'2.5_plus':dc&(t>=3),'3.5_moins':dc&(t<=3),'4.5_moins':dc&(t<=4)}
lg=lambda p:np.log(np.clip(p,1e-3,1-1e-3)/(1-np.clip(p,1e-3,1-1e-3)))
for k,y in LIG.items():
    bp=np.array([o['f'].get('p_dc_'+k) for o in O],float); cote=np.array([o['cotes'].get(k) or 0 for o in O],float)
    ok=~np.isnan(bp)&(cote>=1.26)
    Z=np.column_stack([lg(bp[ok]),X[ok]]); y2=y[ok]; p2=per[ok]; m2=mot[ok]; c2=cote[ok]; b2=bp[ok]
    sc=StandardScaler().fit(Z[p2<2]); lr=LogisticRegression(C=0.1,max_iter=3000).fit(sc.transform(Z[p2<2]),y2[p2<2])
    pm=lr.predict_proba(sc.transform(Z))[:,1]; ed=pm*c2-1   # valeur attendue selon le modèle
    for nom,sel in [('valeur modèle > 0',ed>0),('valeur > 5 %',ed>0.05),('valeur > 10 %',ed>0.10),('proba modèle ≥ 0,75',pm>=0.75)]:
        for pp in (2,):
            s=sel&(p2==pp)
            if s.sum(): print(k,nom,f'P3 {int(y2[s].sum())}/{s.sum()} {y2[s].mean():.0%} cote {c2[s].mean():.2f} rend {np.mean(np.where(y2[s],c2[s]-1,-1)):+.0%} | proba BetPawa moy {b2[s].mean():.0%}')
