import pickle,numpy as np,math
from sklearn.linear_model import PoissonRegressor,LogisticRegression
from sklearn.metrics import log_loss
O=[o for o in pickle.load(open('/tmp/b2/F.pkl','rb'))]
per=np.array([0 if o['jour']<='2026-11-07' else 1 if o['jour']<='2026-11-28' else 2 if o['jour']<='2026-12-16' else 3 for o in O])
joue=np.array([o['h'] is not None for o in O])
def v(o,side):
    me,op=(o['hp'],o['ap']) if side=='h' else (o['ap'],o['hp'])
    ch=o['ch'] if o['ch'] else 2.7
    r=[me['GF'],op['GA'],me['atk'],op['dfn'],me['xg'],op['xga'],ch/2,me['deux'],me['zero'],1.0 if side=='h' else 0.0]
    return r
Xh=np.array([v(o,'h') for o in O],float); Xa=np.array([v(o,'a') for o in O],float)
X=np.vstack([Xh,Xa]); tr=np.concatenate([(per<2)&joue]*2)
med=np.nanmedian(X[tr],0); M=np.isnan(X); X=np.where(M,med,X); X=np.hstack([X,M[:,[2,3,4,5]].astype(float)])
y=np.concatenate([[o['h'] if o['h'] is not None else 0 for o in O],[o['a'] if o['a'] is not None else 0 for o in O]])
mu=X[tr].mean(0); sd=X[tr].std(0)+1e-9; Z=(X-mu)/sd
pr=PoissonRegressor(alpha=0.01,max_iter=3000).fit(Z[tr],y[tr])
lam=pr.predict(Z); n=len(O); lh,la=lam[:n],lam[n:]
def pois(l,k): return math.exp(-l)*l**k/math.factorial(k)
def ptot(lh,la,cond):
    s=0
    for i in range(11):
        for j in range(11):
            if cond(i,j): s+=pois(lh,i)*pois(la,j)
    return s
EV={'plus de 1,5':lambda i,j:i+j>=2,'moins de 3,5':lambda i,j:i+j<=3,'moins de 4,5':lambda i,j:i+j<=4}
BPK={'plus de 1,5':('1.5',True),'moins de 3,5':('3.5',False),'moins de 4,5':('4.5',False)}
res={}
for k,f in EV.items():
    pm=np.array([ptot(lh[i],la[i],f) for i in range(n)])
    L,up=BPK[k]; b=np.array([o['bp'][L] for o in O]); b=b if up else 1-b
    yy=np.array([f(o['h'],o['a']) if o['h'] is not None else False for o in O])
    lg=lambda p:np.log(np.clip(p,1e-4,1-1e-4)/(1-np.clip(p,1e-4,1-1e-4)))
    ok=~np.isnan(b)
    Zb=np.column_stack([lg(pm),lg(np.where(ok,b,pm)),ok.astype(float)])
    m2=(per<2)&joue&ok
    bl=LogisticRegression(C=1.0).fit(Zb[m2],yy[m2]); pb=bl.predict_proba(Zb)[:,1]
    te=(per==2)&joue&ok
    print(f"{k}: P3 ({te.sum()} matchs) log-loss modèle buts {log_loss(yy[te],pm[te]):.4f} | BetPawa {log_loss(yy[te],np.clip(b[te],1e-4,1-1e-4)):.4f} | mélange {log_loss(yy[te],pb[te]):.4f} | coefs {bl.coef_.round(2)}")
    res[k]=dict(pm=pm,b=b,pb=pb,y=yy)
pickle.dump(dict(res=res,per=per,joue=joue,lh=lh,la=la),open('/tmp/b2/model.pkl','wb'))
