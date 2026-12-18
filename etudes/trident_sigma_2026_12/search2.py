import pickle,numpy as np,collections,itertools
D=[d for d in pickle.load(open('/tmp/scen/D.pkl','rb')) if d['k'] is not None]
N=len(D); per=np.array([0 if d['jour']<='2026-11-07' else 1 if d['jour']<='2026-11-28' else 2 for d in D])
SIG=sorted({s for d in D for s in d['sig']}); si={s:i for i,s in enumerate(SIG)}
S=np.zeros((N,len(SIG)),bool)
for n,d in enumerate(D):
    for s in d['sig']: S[n,si[s]]=True
FEAT=sorted(D[0]['feat'])
X=np.array([[np.nan if d['feat'].get(k) is None else float(d['feat'][k]) for k in FEAT] for d in D])
conds=[('aucune',None,None)]; C=[np.ones(N,bool)]
for j,k in enumerate(FEAT):
    v=X[per<2,j]; v=v[~np.isnan(v)]
    for q in sorted(set(np.round(np.quantile(v,[.1,.2,.3,.4,.5,.6,.7,.8,.9]),3))):
        with np.errstate(invalid='ignore'):
            C.append(X[:,j]>=q); conds.append((k,'≥',float(q))); C.append(X[:,j]<=q); conds.append((k,'≤',float(q)))
C=np.array(C).T.astype(np.float32)
TG=sorted({S_ for d in D for S_ in d['of']},key=lambda s:sorted(s)); ti={t:i for i,t in enumerate(TG)}
A=np.zeros((N,len(TG)),np.float32); W=np.zeros_like(A); K=np.zeros_like(A)
for n,d in enumerate(D):
    for t,(l,c) in d['of'].items():
        j=ti[t]; A[n,j]=1; K[n,j]=c; W[n,j]=float(d['k'] in t)
bases=[(s,) for s in SIG]+list(itertools.combinations(SIG,2))
def wil(g,n,z=1.64):
    with np.errstate(invalid='ignore',divide='ignore'):
        p=g/n; d=1+z*z/n; c=p+z*z/(2*n); e=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n)); return np.where(n>0,(c-e)/d,0)
res=[]
for b in bases:
    m=np.all(S[:,[si[x] for x in b]],axis=1)
    if m.sum()<10: continue
    o={}
    for p in (0,1,2):
        mm=m&(per==p); Cm=C[mm]; o[p]=(Cm.T@A[mm],Cm.T@W[mm],Cm.T@(K[mm]*W[mm]),Cm.T@K[mm])
    lb=np.minimum(wil(o[0][1],o[0][0]),wil(o[1][1],o[1][0]))
    for kk,tt in np.argwhere(lb>0.6):
        res.append((b,kk,tt,float(lb[kk,tt]),*[float(o[p][q][kk,tt]) for p in (0,1,2) for q in range(4)]))
pickle.dump(dict(res=res,conds=conds,TG=TG),open('/tmp/scen/res2.pkl','wb')); print(N,len(SIG),len(conds),len(TG),len(res))
