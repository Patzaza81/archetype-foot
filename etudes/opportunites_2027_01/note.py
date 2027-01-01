import sys;sys.path.insert(0,'/tmp/w')
from mk import *
import pickle,json,time
F,B,OB,res=pickle.load(open('/tmp/w/ml.pkl','rb'));YF=Y(F);s=F.s.values
S=json.load(open('/tmp/w/main/moteur_opportunites/scenarios.json'))['scenarios']
K={'1N':'X1','total_moins_3.5':'-3.5','dom_moins_2.5':'D-2.5','12':'12','N2':'X2','ext_moins_1.5':'E-1.5','1':'V1','1N&total_moins_4.5':'X1-4.5','1N&total_plus_1.5':'X1+1.5'}
h_,a_=F.h.values,F.a.values;hb,ab=B.h.values,B.a.values
import pandas as pd
dd=pd.read_pickle('/tmp/w/D.pkl').set_index('id').loc[B.id].reset_index()
YF=dict(YF);OB=dict(OB)
YF['X1-4.5']=((h_>=a_)&(h_+a_<5)).astype(float);YF['X1+1.5']=((h_>=a_)&(h_+a_>1)).astype(float)
YBB={'X1-4.5':((hb>=ab)&(hb+ab<5)).astype(float),'X1+1.5':((hb>=ab)&(hb+ab>1)).astype(float)}
for n_,l_,k_ in(('X1-4.5','4.5','moins'),('X1+1.5','1.5','plus')):
    o_=dd['dc_total_%s|1N|%s'%(l_,k_)];i_=1/(1/dd['1x2_total_%s|1|%s'%(l_,k_)]+1/dd['1x2_total_%s|N|%s'%(l_,k_)]);OB[n_]=o_.where((o_/i_).between(.9,1.1)).values

P={};C={}
for m in set(K.values()):
    md=base().fit(X(F),YF[m]);P[m]=md.predict_proba(X(F))[:,1];C[m]=price(md.predict_proba(X(B))[:,1],OB[m])(P[m])
def un(masks):     # un pari par match : la plus forte chance
    b=np.full(len(F),-1.);y=np.zeros(len(F));c=np.zeros(len(F))
    for m,w in masks:
        z=w&(P[m]>b);b[z]=P[m][z];y[z]=YF[m][z];c[z]=C[m][z]
    return b>=0,y,b,c
def rap(w,y,p,c,t):
    print(t,'n%d gagnes %d %.1f%% | attendu %.1f%% | cote %.2f | rend %+.1f%%'%(w.sum(),y[w].sum(),100*y[w].mean(),100*p[w].mean(),c[w].mean(),100*(y[w]*c[w]-1).mean()))
Mk=[]
for q in S:
    m=K[q['marche']];w=(C[m]>=q['cote_de'])&(C[m]<q['cote_a'])
    for v,o,x in q['conditions']:w&=(F[v].values<=x) if o=='<=' else (F[v].values>x)
    Mk.append((m,w))
w,y,p,c=un(Mk);print('### LES 8 SCENARIOS, SAISON PAR SAISON');rap(w,y,p,c,'total')
for a in range(2005,2026):rap(w&(s==a),y,p,c,'%d-%02d'%(a,(a+1)%100))
for i,(m,u) in enumerate(Mk,1):
    g=[YF[m][u&(s==a)].mean() for a in range(2005,2026) if (u&(s==a)).sum()>=15];e=YF[m][u]-P[m][u];rap(u,YF[m],P[m],C[m],'sc%d %s'%(i,m));print('   saisons: min %.0f%% max %.0f%% , au dessus de l attendu %d/%d, z %.1f'%(100*min(g),100*max(g),sum((YF[m][u&(s==a)].mean()>P[m][u&(s==a)].mean()) for a in range(2005,2026) if (u&(s==a)).sum()>0),sum((u&(s==a)).sum()>0 for a in range(2005,2026)),e.mean()/(e.std()/u.sum()**.5)))
# ---- test honnete : scenarios choisis sur les saisons d avant seulement
V=['p1','p2','po','SM','SC','h_vM','h_vC','a_vM','a_vC','h_vP','a_vP','dP','dVP','F15','F25','F35','FX1','FX2','FH','FA','h_sInv','a_sSsV','h_P5','a_P5','lT','lX','h_P','a_P']
def wil(k,n,z=1.64):
    n=np.maximum(n,1);q=k/n;return (q+z*z/2/n-z*np.sqrt(q*(1-q)/n+z*z/4/n/n))/(1+z*z/n)
t0=time.time();TO=[];MA=[]
for an in range(2013,2026):
    T=[];var=[];av=s<an
    for v in V:
        for k in(.1,.2,.35,.5):T.append((F[v]<=np.quantile(F[v][av],k)).values);var.append(v+'<')
        for k in(.5,.65,.8,.9):T.append((F[v]>np.quantile(F[v][av],k)).values);var.append(v+'>')
    M=np.column_stack(T).astype(np.float32);KK=M.shape[1];Mk2=[]
    d1=av&(s<an-3);d2=av&(s>=an-3)                      # decouverte, puis verification sur les 3 dernieres saisons connues
    for q in S:
        m=K[q['marche']]
        md=base().fit(X(F)[av],YF[m][av]);pp=md.predict_proba(X(F))[:,1];cc=C[m];z=(cc>=q['cote_de'])&(cc<q['cote_a']);a,b=np.where(z&d1)[0],np.where(z&d2)[0]
        So,Sn=M[a],M[b];yo,yn=YF[m][a].astype(np.float32),YF[m][b].astype(np.float32);b0,b1=yo.mean(),yn.mean();cand=[]
        for i in range(KK):
            io,jn=So[:,i]>0,Sn[:,i]>0
            if io.sum()<300:continue
            A1,A2=So[io],Sn[jn];N=A1.T@A1;G=A1.T@(A1*yo[io][:,None]);N2=A2.T@A2;G2=A2.T@(A2*yn[jn][:,None]);lb=wil(G,N);ok=(N>=300)&(N2>=60)&(lb>b0)&(G2/np.maximum(N2,1)>=b1+.03)&(np.arange(KK)[:,None]>=i)&np.triu(np.ones((KK,KK),bool))
            if ok.any():
                J=np.unravel_index(np.argmax(np.where(ok,lb,0)),lb.shape);cand.append((lb[J],(i,)+tuple(int(x) for x in J)))
        if cand:
            bs=max(cand)[1];Mk2.append((m,z&(s==an)&(M[:,bs[0]]>0)&(M[:,bs[1]]>0)&(M[:,bs[2]]>0)))
    w,y,p,c=un(Mk2);TO.append((w,y,p,c));MA.append(Mk2);rap(w,y,p,c,'choisi avant, joue en %d-%02d'%(an,(an+1)%100));print('   ',int(time.time()-t0),'s',flush=True)
W=np.logical_or.reduce([t[0] for t in TO]);Yy,Pp,Cc=[sum(np.where(t[0],t[k],0) for t in TO) for k in(1,2,3)];rap(W,Yy,Pp,Cc,'TOTAL test honnete')
for lo,hi in((1.26,1.36),(1.36,1.5),(1.5,1.8)):rap(W&(Cc>=lo)&(Cc<hi),Yy,Pp,Cc,'  cote %.2f'%lo)


L=[]
for an,Mk2 in zip(range(2013,2026),MA):
    for m,w in Mk2:
        for i in np.where(w)[0]:L.append((an,i,m,P[m][i],C[m][i],YF[m][i]))
pd.DataFrame(L,columns=['an','i','m','p','c','y']).to_pickle('/tmp/w/hon.pkl')
YB=dict(Y(B));YB.update(YBB);L=[]
for q in S:
    m=K[q['marche']];md=base().fit(X(F),YF[m]);pb=md.predict_proba(X(B))[:,1];w=np.isfinite(OB[m])&(OB[m]>=q['cote_de'])&(OB[m]<q['cote_a'])
    for v,o,x in q['conditions']:w&=(B[v].values<=x) if o=='<=' else (B[v].values>x)
    for i in np.where(w)[0]:L.append((2026,i,m,pb[i],OB[m][i],YB[m][i]))
pd.DataFrame(L,columns=['an','i','m','p','c','y']).to_pickle('/tmp/w/bp.pkl')
