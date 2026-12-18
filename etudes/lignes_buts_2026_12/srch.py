import pickle,numpy as np,collections,itertools
O=pickle.load(open('/tmp/buts/ds.pkl','rb'))
per=np.array([0 if o['jour']<='2026-11-07' else 1 if o['jour']<='2026-11-28' else 2 for o in O])
FE=sorted(O[0]['f']); X=np.array([[np.nan if o['f'][k] is None else float(o['f'][k]) for k in FE] for o in O])
hf=np.array([o['hf'] for o in O]); ha=np.array([o['ha'] for o in O]); t=hf+ha; dc=hf>=ha
mot=np.array([o['src']=='moteur' for o in O])
LIG={'1.5_plus':dc&(t>=2),'2.5_plus':dc&(t>=3),'3.5_moins':dc&(t<=3),'4.5_moins':dc&(t<=4)}
conds=[('aucune',None,None)]; C=[np.ones(len(O),bool)]
for j,k in enumerate(FE):
    v=X[per<2,j]; v=v[~np.isnan(v)]
    for q in sorted(set(np.round(np.quantile(v,[.1,.2,.3,.4,.5,.6,.7,.8,.9]),3))):
        with np.errstate(invalid='ignore'):
            C.append(X[:,j]>=q); conds.append((k,'≥',float(q))); C.append(X[:,j]<=q); conds.append((k,'≤',float(q)))
C=np.array(C).T.astype(np.float32); K=C.shape[1]
def wil(g,n,z=1.64):
    with np.errstate(invalid='ignore',divide='ignore'):
        p=g/n; d=1+z*z/n; c=p+z*z/(2*n); e=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n)); return np.where(n>0,(c-e)/d,0)
res=[]
for nom,(sub) in [('tous',np.ones(len(O),bool)),('moteur',mot)]:
    for k,y in LIG.items():
        cote=np.array([o['cotes'].get(k) or 0 for o in O]); av=(cote>=1.26)&sub
        st={}
        for p in (0,1,2):
            m=av&(per==p); Cm=C[m]; w=y[m].astype(np.float32); cm=cote[m].astype(np.float32)
            st[p]=(Cm.T@Cm, Cm.T@(Cm*w[:,None]), Cm.T@(Cm*(cm*w)[:,None]))   # n, gagnés, somme cotes gagnantes (paires de conditions)
        lb=np.minimum(wil(st[0][1],st[0][0]),wil(st[1][1],st[1][0]))
        iu=np.triu_indices(K)
        L=lb[iu]; best=np.argsort(-L)[:400]
        for b in best:
            i,j=iu[0][b],iu[1][b]
            res.append((nom,k,i,j,float(L[b]),*[float(st[p][q][i,j]) for p in (0,1,2) for q in range(3)]))
pickle.dump(dict(res=res,conds=conds),open('/tmp/buts/srch.pkl','wb')); print(len(res),K)
