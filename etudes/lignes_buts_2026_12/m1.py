import pickle,numpy as np,collections
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import log_loss,brier_score_loss
O=pickle.load(open('/tmp/buts/ds.pkl','rb'))
per=np.array([0 if o['jour']<='2026-11-07' else 1 if o['jour']<='2026-11-28' else 2 for o in O])
FE=sorted(O[0]['f']); X=np.array([[np.nan if o['f'][k] is None else float(o['f'][k]) for k in FE] for o in O])
med=np.nanmedian(X[per<2],axis=0); Xi=np.where(np.isnan(X),med,X)
hf=np.array([o['hf'] for o in O]); ha=np.array([o['ha'] for o in O]); tot=hf+ha; dc=hf>=ha
T={'1.5_plus':dc&(tot>=2),'2.5_plus':dc&(tot>=3),'2.5_moins':dc&(tot<=2),'3.5_moins':dc&(tot<=3),'4.5_moins':dc&(tot<=4)}
BP={k:'p_dc_'+k for k in ('1.5_plus','2.5_plus','2.5_moins','3.5_moins','4.5_moins')}
src=np.array([o['src'] for o in O])
print('fréquence réelle (tous / moteur) :',{k:(f'{v.mean():.1%}',f'{v[src=="moteur"].mean():.1%}') for k,v in T.items()})
M={}
for k,y in T.items():
    tr=per<2; te=per==2
    sc=StandardScaler().fit(Xi[tr]); lr=LogisticRegression(C=0.3,max_iter=2000).fit(sc.transform(Xi[tr]),y[tr])
    p=lr.predict_proba(sc.transform(Xi))[:,1]; M[k]=p
    s=f'{k}: modèle P3 logloss {log_loss(y[te],p[te]):.4f} brier {brier_score_loss(y[te],p[te]):.4f}'
    if k in BP:
        b=X[:,FE.index(BP[k])]; ok=te&~np.isnan(b)
        s+=f' | sur {ok.sum()} avec cote: modèle {log_loss(y[ok],p[ok]):.4f} BetPawa {log_loss(y[ok],np.clip(b[ok],1e-3,1-1e-3)):.4f}'
    print(s)
pickle.dump(dict(M=M,T=T,per=per,src=src,FE=FE,X=X),open('/tmp/buts/m1.pkl','wb'))
