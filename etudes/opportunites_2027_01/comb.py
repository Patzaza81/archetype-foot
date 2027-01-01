import sys;sys.path.insert(0,'/tmp/w')
from mk import *
import pickle,json,time
part=sys.argv[1]
F,B,OB,res=pickle.load(open('/tmp/w/ml.pkl','rb'));s=F.s.values
D=pd.read_pickle('/tmp/w/D.pkl').set_index('id').loc[B.id].reset_index()
def yy(Z):
    h,a=Z.h.values,Z.a.values;t=h+a;dc={'1X':h>=a,'X2':h<=a,'12':h!=a};li={'-4.5':t<5,'-3.5':t<4,'+1.5':t>1}
    return {d+' '+l:(u&v).astype(float) for d,u in dc.items() for l,v in li.items()}
YF,YB=yy(F),yy(B);O={}
for d,c in(('1X','1N'),('X2','N2'),('12','12')):
    for l,(n,q) in {'-4.5':('4.5','moins'),'-3.5':('3.5','moins'),'+1.5':('1.5','plus')}.items():
        k='dc_total_%s|%s|%s'%(n,c,q);imp=1/sum(1/D['1x2_total_%s|%s|%s'%(n,j,q)] for j in c);r=D[k]/imp;ok=r.between(.9,1.1)|imp.isna()
        if part=='0':print(d,l,'cotes',D[k].notna().sum(),'coherentes',int((D[k].notna()&ok&imp.notna()).sum()),'incoherentes',int((D[k].notna()&~ok).sum()),'sans controle',int((D[k].notna()&imp.isna()).sum()))
        O[d+' '+l]=D[k].where(ok&imp.notna()).values
V=['p1','p2','po','SM','SC','h_vM','h_vC','a_vM','a_vC','h_vP','a_vP','dP','dVP','F15','F25','F35','FX1','FX2','FH','FA','h_sInv','a_sSsV','h_P5','a_P5','lT','lX','h_P','a_P']
def wil(k,n,z=1.64):
    n=np.maximum(n,1);q=k/n;return (q+z*z/2/n-z*np.sqrt(q*(1-q)/n+z*z/4/n/n))/(1+z*z/n)
MM={}
def lits(an):
    if an in MM:return MM[an]
    av=s<an;T=[];nm=[]
    for v in V:
        x=F[v].values
        for k in(.1,.2,.35,.5):q=np.quantile(x[av],k);T.append(x<=q);nm.append((v,'<=',q))
        for k in(.5,.65,.8,.9):q=np.quantile(x[av],k);T.append(x>q);nm.append((v,'>',q))
    MM[an]=(np.column_stack(T).astype(np.float32),nm);return MM[an]
def choix(m,z,an,cut,nmin):
    M,nm=lits(an);KK=M.shape[1];a,b=np.where(z&(s<cut))[0],np.where(z&(s>=cut)&(s<an))[0]
    if len(a)<600 or len(b)<150:return None
    So,Sn=M[a],M[b];yo,yn=YF[m][a].astype(np.float32),YF[m][b].astype(np.float32);b0,b1=yo.mean(),yn.mean();best=None
    for i in range(KK):
        io,jn=So[:,i]>0,Sn[:,i]>0
        if io.sum()<nmin:continue
        A1,A2=So[io],Sn[jn];N=A1.T@A1;G=A1.T@(A1*yo[io][:,None]);N2=A2.T@A2;G2=A2.T@(A2*yn[jn][:,None]);lb=wil(G,N);ok=(N>=nmin)&(N2>=60)&(lb>b0)&(G2/np.maximum(N2,1)>=b1+.03)&np.triu(np.ones((KK,KK),bool))&(np.arange(KK)[:,None]>=i)
        if ok.any():
            J=np.unravel_index(np.argmax(np.where(ok,lb,0)),lb.shape)
            if best is None or lb[J]>best[0]:best=(lb[J],(i,int(J[0]),int(J[1])))
    return best
L=list(YF);L=L[int(part)::2]
for m in L:
    md=base().fit(X(F),YF[m]);pF=md.predict_proba(X(F))[:,1];pB=md.predict_proba(X(B))[:,1];c=price(pB,O[m])(pF)
    for lo,hi in((1.26,1.36),(1.36,1.5)):
        z=(c>=lo)&(c<hi);W=np.zeros(len(F),bool)
        for an in range(2013,2026):
            q=choix(m,z,an,an-3,300)
            if q:M=lits(an)[0];W|=z&(s==an)&(M[:,q[1][0]]>0)&(M[:,q[1][1]]>0)&(M[:,q[1][2]]>0)
        g=lambda w:'%d/%d %.1f%%'%(YF[m][w].sum(),w.sum(),100*YF[m][w].mean()) if w.any() else '-'
        zb=np.isfinite(O[m])&(O[m]>=lo)&(O[m]<hi);q=choix(m,z,2026,2019,400);tx=''
        if q:
            M,nm=lits(2026);cs=[nm[i] for i in sorted(set(q[1]))];w=z.copy();wb=zb.copy()
            for v,o,x in cs:
                w&=(F[v].values<=x) if o=='<=' else (F[v].values>x);wb&=(B[v].values<=x) if o=='<=' else (B[v].values>x)
            tx='SCENARIO 21 saisons %s | 2019+ %s | BP %d/%d | %s'%(g(w),g(w&(s>=2019)),YB[m][wb].sum(),wb.sum(),['%s%s%.2f'%k for k in cs])
        print('\n##',m,lo,'| marche entier',g(z),'| BP marche %d/%d'%(YB[m][zb].sum(),zb.sum()),'| TEST HONNETE',g(W),'attendu %.1f%% cote %.2f rend %+.1f'%(100*pF[W].mean(),c[W].mean(),100*(YF[m][W]*c[W]-1).mean()) if W.any() else '','\n  ',tx,flush=True)
