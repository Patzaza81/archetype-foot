import sys;sys.path.insert(0,'/tmp/w')
from mk import *
import pickle,time
F,B,OB,res=pickle.load(open('/tmp/w/ml.pkl','rb'));s=F.s.values;YF,YB=Y(F),Y(B)
MK=['V1','V2','X1','X2','12','+1.5','+2.5','-2.5','-3.5','-4.5','BTTS','D+.5','D+1.5','D-1.5','D-2.5','E+.5','E-1.5','E-2.5','X1-4.5','X1+1.5','X2-4.5','X2+1.5']
V=['p1','p2','po','SM','SC','h_vM','h_vC','a_vM','a_vC','h_vP','a_vP','dP','dVP','F15','F25','F35','FX1','FX2','FH','FA','h_sInv','a_sSsV','h_P5','a_P5','lT','lX','h_P','a_P']
T=[];nm=[]
for v in V:
    for k in(.1,.2,.35,.5):x=np.quantile(F[v],k);T.append((F[v]<=x).values);nm.append((v,'<=',x))
    for k in(.5,.65,.8,.9):x=np.quantile(F[v],k);T.append((F[v]>x).values);nm.append((v,'>',x))
M=np.column_stack(T).astype(np.float32);K=M.shape[1];var=np.array([n[0]+n[1] for n in nm]);same=var[:,None]==var[None,:]
LB=np.column_stack([(B[v]<=x) if o=='<=' else (B[v]>x) for v,o,x in nm])
def wil(k,n,z=1.64):
    n=np.maximum(n,1);p=k/n;return (p+z*z/2/n-z*np.sqrt(p*(1-p)/n+z*z/4/n/n))/(1+z*z/n)
tiers=[(1.26,1.36),(1.36,1.50),(1.50,1.80)];out={}
old=s<2019;t0=time.time()
for m in MK:
    md=base().fit(X(F),YF[m]);c=price(md.predict_proba(X(B))[:,1],OB[m])(md.predict_proba(X(F))[:,1])
    for lo,hi in tiers:
        z=(c>=lo-.02)&(c<hi+.02);zo=np.where(z&old)[0];zn=np.where(z&~old)[0]
        if len(zo)<800:continue
        b=np.isfinite(OB[m])&(OB[m]>=lo)&(OB[m]<hi);So,Sn=M[zo],M[zn];yo,yn=YF[m][zo].astype(np.float32),YF[m][zn].astype(np.float32);cand=[]
        bsr=yo.mean()
        for i in range(K):
            io,in_=So[:,i]>0,Sn[:,i]>0
            if io.sum()<400:continue
            A,C=So[io],Sn[in_];N=A.T@A;G=A.T@(A*yo[io][:,None]);N2=C.T@C;G2=C.T@(C*yn[in_][:,None]);iu=np.triu(np.ones((K,K),bool),0)&(N>=400)&(N2>=150)&(np.arange(K)[:,None]>=i)
            lb=wil(G,N);ok=iu&(lb>bsr+.005)
            for j,k in zip(*np.where(ok)): cand.append((lb[j,k],(i,j,k),int(N[j,k]),G[j,k]/N[j,k],int(N2[j,k]),G2[j,k]/N2[j,k]))
        cand.sort(reverse=True,key=lambda x:x[0]);R=[]
        for q in cand[:400]:
            w=b&LB[:,q[1][0]]&LB[:,q[1][1]]&LB[:,q[1][2]];R.append(q+(int(w.sum()),YB[m][w].mean() if w.any() else np.nan,OB[m][w].mean() if w.any() else np.nan))
        out[(m,lo)]=(bsr,yn.mean(),YB[m][b].mean(),int(b.sum()),OB[m][b].mean() if b.any() else 0,R)
pickle.dump((out,nm),open('/tmp/w/op.pkl','wb'));print(int(time.time()-t0),'s')
for lo,hi in tiers:
    print('\n=== cote',lo,hi)
    L_=[(v[5][0][0],k[0],v) for k,v in out.items() if k[1]==lo and v[5]]
    for _,m,v in sorted(L_,reverse=True,key=lambda x:x[0]):
        print('%-7s base %.3f/%.3f BetPawa %.3f (n%d)'%(m,v[0],v[1],v[2],v[3]),'| top50: recent %.3f BetPawa %.3f'%(np.mean([r[5] for r in v[5][:50]]),np.nansum([r[6]*(r[7] if r[6] else 0) for r in v[5][:50]])/max(1,sum(r[6] for r in v[5][:50]))))
        for r in v[5][:2]:print('     ',[ '%s%s%.2f'%nm[i] for i in sorted(set(r[1]))],'n%d %.3f | recent n%d %.3f | BetPawa n%d %.3f cote %.2f'%r[2:])
