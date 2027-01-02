import sys,pickle,numpy as np,time
sys.path.insert(0,'/home/claude/etude')
from opp import *
from moteur_moteurs import marches as MK
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler,PolynomialFeatures
from sklearn.pipeline import make_pipeline
t0=time.time()
B=pickle.load(open(D+'base.pkl','rb'));O=pickle.load(open(D+'paris_opp.pkl','rb'))
CH={}
for m in B: CH.setdefault((m['competition'],m['saison']),[]).append((m['jour'],m['h'],m['a']))
for k,q in CH.items():
    q.sort();b,nu=[0],[0]
    for _,h,a in q: b.append(b[-1]+h+a);nu.append(nu[-1]+(h==a))
    CH[k]={'dates':[v[0] for v in q],'buts':b,'nuls':nu}
V=['p1','p2','po','SM','SC','h_vM','h_vC','a_vM','a_vC','h_vP','a_vP','dP','dVP','F15','F25','F35','FX1','FX2','FH','FA','h_sInv','a_sSsV','h_P5','a_P5','lT','lX','h_P','a_P']
idx=[];X=[];PN=[]
for i,m in enumerate(B):
    f=feats({'p1':m['p1'],'pN':m['pX'],'p2':m['p2'],'po':m['po25']},m['dom_matchs'],m['ext_matchs'],m['jour'],CH[(m['competition'],m['saison'])])
    if f: idx.append(i);X.append([f[v] for v in V]);PN.append(f['pN'])
X=np.array(X);idx=np.array(idx);pos={i:n for n,i in enumerate(idx)};s=np.array([int(B[i]['saison']) for i in idx]);print(len(idx),time.time()-t0,flush=True)
h=np.array([B[i]['h'] for i in idx]);a=np.array([B[i]['a'] for i in idx])
lg=lambda p:np.log(p/(1-p))
Q=np.c_[lg(X[:,0]),lg(X[:,1]),lg(np.clip(PN,.02,.6)),lg(X[:,2])]
ms=sorted({o['m'] for o in O}|{'ext_plus_0.5','total_moins_4.5'})
Y={m:np.array([MK.gagne(m,int(x),int(y)) for x,y in zip(h,a)],float) for m in ms}
# prix par marche
def prix(m,c):
    g=lambda k,o:(c.get(k) or {}).get(o)
    if m=='1' or m in('N2','1N'): return g('1x2','1') if m=='1' else g('double_chance',m)
    if '&' in m:
        d_,t=m.split('&');_,sn,l=t.split('_');return g('dc_total_'+l,f'{d_}|{sn}')
    q,sn,l=m.split('_');return g({'total':'over_under_','dom':'over_under_domicile_','ext':'over_under_exterieur_'}[q]+l,sn)
C={m:np.array([prix(m,B[i]['cotes']) or np.nan for i in idx],float) for m in ms}
print({m:round(float(np.isfinite(C[m]).mean()),2) for m in ms},flush=True)
def wil(k,n,z=1.64):
    n=np.maximum(n,1);q=k/n;return (q+z*z/2/n-z*np.sqrt(q*(1-q)/n+z*z/4/n/n))/(1+z*z/n)
NOTE={m:np.full(len(idx),np.nan) for m in ms};NC={m:np.full(len(idx),-1) for m in ms};CHO={}
for an in range(2012,2027):
    av=s<an;cur=s==an
    if not cur.any(): continue
    T=[];var=[]
    for n,v in enumerate(V):
        q=np.quantile(X[av,n],[.2,.4,.6,.8])
        for k in q[:2]: T.append(X[:,n]<=k);var.append((v,'<=',k))
        for k in q[2:]: T.append(X[:,n]>k);var.append((v,'>',k))
    M=np.column_stack(T).astype(np.float32);K=M.shape[1]
    for m in ms:
        md=make_pipeline(StandardScaler(),PolynomialFeatures(3),StandardScaler(),LogisticRegression(C=.05,max_iter=600));md.fit(Q[av],Y[m][av]);NOTE[m][cur]=md.predict_proba(Q[cur])[:,1]
        z=(C[m]>=1.255)&(C[m]<1.355);A=np.where(z&av&(s<an-3))[0];N_=np.where(z&av&(s>=an-3))[0]
        if len(A)<600 or len(N_)<150: continue
        So,Sn=M[A],M[N_];yo,yn=Y[m][A].astype(np.float32),Y[m][N_].astype(np.float32);b0,b1=yo.mean(),yn.mean();best=None
        for i in range(K):
            io,jn=So[:,i]>0,Sn[:,i]>0
            if io.sum()<300: continue
            A1,A2=So[io],Sn[jn];n1=A1.T@A1;g1=A1.T@(A1*yo[io][:,None]);n2=A2.T@A2;g2=A2.T@(A2*yn[jn][:,None])
            lb=wil(g1,n1);ok=(n1>=300)&(n2>=60)&(lb>b0)&(g2/np.maximum(n2,1)>=b1+.03)&np.triu(np.ones((K,K),bool));ok[:i]=False
            if ok.any():
                J=np.unravel_index(np.argmax(np.where(ok,lb,0)),lb.shape)
                if best is None or lb[J]>best[0]: best=(lb[J],(i,int(J[0]),int(J[1])))
        if best: NC[m][cur]=M[cur][:,list(best[1])].sum(1);CHO[(an,m)]=[var[k] for k in best[1]]
    print(an,int(time.time()-t0),flush=True)
for o in O:
    n=pos.get(o['i'])
    if n is not None: o['hn']=NOTE[o['m']][n];o['hc']=int(NC[o['m']][n])
pickle.dump((O,CHO),open(D+'hon.pkl','wb'));print('fini')
