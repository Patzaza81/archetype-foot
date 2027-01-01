import sys;sys.path.insert(0,'/tmp/w')
from mk import *
import pickle
F,B,OB,res=pickle.load(open('/tmp/w/ml.pkl','rb'));out,nm=pickle.load(open('/tmp/w/op.pkl','rb'));YF,YB=Y(F),Y(B);s=F.s.values
hi={1.26:1.36,1.36:1.5};EX={'+2.5','BTTS'};rec=np.where(s>=2019)[0];FR=F.iloc[rec];c_={};cb={}
def lit(Z,i):
    v,o,x=nm[i];return (Z[v]<=x).values if o=='<=' else (Z[v]>x).values
LR={i:lit(FR,i) for i in range(len(nm))};LB={i:lit(B,i) for i in range(len(nm))};LO={}
Rr,Bb=[],[]
for m in {k[0] for k in out}-EX:
    md=base().fit(X(F),YF[m]);pf=md.predict_proba(X(F))[:,1];pb=md.predict_proba(X(B))[:,1];PF=price(pb,OB[m])(pf);yr=YF[m][rec]
    for lo in hi:
        if (m,lo) not in out:continue
        b0=out[(m,lo)][0];z=(PF[rec]>=lo)&(PF[rec]<hi[lo]);zb=np.isfinite(OB[m])&(OB[m]>=lo)&(OB[m]<hi[lo]);S=[]
        bestR=np.zeros(len(rec));nR=np.zeros(len(rec));bestB=np.zeros(len(B));nB=np.zeros(len(B))
        for lb,bs,n,t,*_ in out[(m,lo)][5][:200]:
            bs=set(bs);w=z&np.logical_and.reduce([LR[i] for i in bs]);u=zb&np.logical_and.reduce([LB[i] for i in bs]);bestR=np.where(w,np.maximum(bestR,lb),bestR);nR+=w;bestB=np.where(u,np.maximum(bestB,lb),bestB);nB+=u
        for arr,Z,best,n,y,p,c,ok in((Rr,FR,bestR,nR,yr,pf[rec],PF[rec],z),(Bb,B,bestB,nB,YB[m],pb,OB[m],zb)):
            i=np.where(ok)[0];arr.append(pd.DataFrame(dict(i=i,d=Z.d.values[i],m=m,lo=lo,y=y[i],p=p[i],c=c[i],lb=best[i],n=n[i])))
Rr,Bb=pd.concat(Rr),pd.concat(Bb)
def top(A,key,k,lo=None,scen=True):
    Q=A if lo is None else A[A.lo==lo]
    if scen:Q=Q[Q.lb>0]
    Q=Q.assign(v=key(Q)).sort_values('v',ascending=False).drop_duplicates(['i']);T=Q.groupby('d').head(k);g=T.groupby('d').filter(lambda q:len(q)==k).groupby('d');return '%d %.3f c%.3f r%+.3f t%d %.2f ret%.2f'%(len(T),T.y.mean(),T.c.mean(),(T.y*T.c-1).mean(),g.ngroups,(g.y.min()).mean(),(g.y.min()*g.c.prod()).mean())
K={'plancher scen':lambda q:q.lb,'chance cote':lambda q:q.p,'somme':lambda q:q.lb+q.p,'nb scen':lambda q:q.n+q.lb,'scen x cote':lambda q:q.lb*q.c,'valeur p*c':lambda q:q.p*q.c,'nb+p':lambda q:np.minimum(q.n,10)/100+q.p}
for lo in(1.26,1.36):
    for nmk,k in K.items():
        for sc in(True,False):
            if not sc and ('scen' in nmk or nmk in('somme','nb+p')):continue
            print(lo,'%-14s'%nmk,'scen' if sc else 'tous',' | '.join('top%d HIST %s / BP %s'%(n,top(Rr,k,n,lo,sc),top(Bb,k,n,lo,sc)) for n in(3,5)))
# calage regression : chance = f(cote, plancher, n) apprise sur moitie ancienne recente 2019-22, test 23+
import statsmodels.api as sm
E=Rr[(Rr.lb>0)];a=E.d<'2022-07-01';Xx=lambda q:sm.add_constant(pd.DataFrame({'lp':L(q.p),'lb':L(q.lb),'n':np.log(q.n)}));g=sm.Logit(E.y[a],Xx(E[a])).fit(disp=0);print(g.params.round(3).to_dict(),g.tvalues.round(2).to_dict())
for lo in(1.26,1.36):
    for n in(3,5):print(lo,n,'regle apprise : 2022-26',top(E[~a].assign(q=g.predict(Xx(E[~a]))),lambda q:q.q,n,lo),'| BP',top(Bb[Bb.lb>0].assign(q=lambda z:g.predict(Xx(z))),lambda q:q.q,n,lo))
