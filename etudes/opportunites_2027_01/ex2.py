import sys;sys.path.insert(0,'/tmp/w')
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
from mk import *
import pickle,time,itertools
mode,seed,NL,DMAX=sys.argv[1],int(sys.argv[2]),sys.argv[3],int(sys.argv[4])
F,B,OB,res=pickle.load(open('/tmp/w/ml.pkl','rb'));s=F.s.values
MK=['V1','X1','X2','12','+1.5','+2.5','-2.5','-3.5','-4.5','BTTS','D+.5','D-2.5','E-1.5','E-2.5','X1-4.5','X1+1.5','X2+1.5','1&-4.5','V2','D+1.5','E+.5'] if DMAX<=4 else ['V1','X1','X2','+1.5','+2.5','-2.5','-3.5','-4.5','D+.5','E-1.5','X1-4.5','X1+1.5']
F=F.copy()
if seed:
    rng=np.random.default_rng(seed);g=pd.qcut(F.p1.rank(method='first'),60,labels=False).values*10+(s//7)%10;k=F.po.values+rng.normal(0,.008,len(F));o=np.lexsort((k,g));pm=np.arange(len(F))
    for j in range(0,len(o),10):
        J=o[j:j+10];J2=J[g[J]==g[J[0]]];pm[J2]=rng.permutation(J2)
    h,a=F.h.values[pm],F.a.values[pm];F['h']=h;F['a']=a
YF=Y(F);YB=Y(B)
# prix type BetPawa a partir de la chance de la cote (modele appris sur toutes les saisons)
W,Yy,Cc=[],[],[]
for m in MK:
    md=base().fit(X(F),YF[m]);p0=md.predict_proba(X(F))[:,1];c=price(md.predict_proba(X(B))[:,1],OB[m])(p0);ok=(c>=1.15)&(c<=2.2);W.append(np.where(ok,YF[m]*c-1,0));Yy.append(np.where(ok,YF[m],0));Cc.append(ok)
V=['SM','SC','ST','EH','EA','dP','dVP','dGD','F15','F25','F35','FX1','FX2','FH','FA','h_vM','h_vC','a_vM','a_vC','h_vP','a_vP','h_P5','a_P5','h_sInv','a_sSsV','h_sOv','a_sOv','lT','h_rest','a_rest','dR','h_n','x_elo','x_shd','x_sott','x_h2d','x_psd','dP5'] if NL in 'LM' else ['SM','SC','EH','EA','dP','dVP','F25','FX1','FH','FA','h_P5','a_P5','lT','x_elo','x_shd','dR']
Lt=[];nm=[]
def add(v,lab,z): Lt.append(z);nm.append((v,lab))
q=lambda v,k:np.nanquantile(F[v][s<2012],k)
for v,ks in((('p1',(.15,.3,.5,.7,.85)),('po',(.2,.4,.6,.8)),('p2',(.3,.7))) if NL in 'LM' else (('p1',(.35,.65)),('po',(.35,.65)))):
    for k in ks: add(v+'<','<=%.3f'%q(v,k),(F[v]<=q(v,k)).values);add(v+'>','>%.3f'%q(v,k),(F[v]>q(v,k)).values)
if NL=='T': V=['SM','SC','dP','dVP','F25','x_elo','h_P5','a_P5','dR']
for v in V:
    for k in((.25,.5) if NL=='L' else (.3,)): add(v+'<','<=%.2f'%q(v,k),(F[v]<=q(v,k)).values)
    for k in((.5,.75) if NL=='L' else (.7,)): add(v+'>','>%.2f'%q(v,k),(F[v]>q(v,k)).values)
M=np.column_stack(Lt).astype(np.float32);K=M.shape[1];per=[s<2012,(s>=2012)&(s<2019),s>=2019]
A=[(M[p],np.column_stack([w[p] for w in W]).astype(np.float32),np.column_stack([y[p] for y in Yy]).astype(np.float32),np.column_stack([c[p] for c in Cc]).astype(np.float32)) for p in per];MIN=(300,200,200)
var=np.array([n[0] for n in nm]);same=var[:,None]==var[None,:]
st={d:np.zeros(7) for d in range(1,DMAX+1)};keep=[];t0=time.time()
def sums(P,idx,lo):
    m,w,y,c=A[P];S=m[idx][:,lo:] if idx is not None else m[:,lo:];w,y,c=(w,y,c) if idx is None else (w[idx],y[idx],c[idx]);return S,w,y,c
def evalb(bs,idx):
    # bs: base (tuple croissant) ; ajoute 2 litteraux > max
    lo=bs[-1]+1 if bs else 0
    if K-lo<2:return
    S,w,y,c=sums(0,idx[0],lo);d=len(bs)+2;iu=np.triu(np.ones((K-lo,K-lo),bool),1)&~same[lo:,lo:]
    for b in bs: iu&=~(same[b,lo:][:,None]|same[b,lo:][None,:])
    N0=S.T@S;iu&=N0>=MIN[0]
    if not iu.any():return
    sec=None
    for k in range(len(MK)):
        n=S.T@(S*c[:,k:k+1]);g=iu&(n>=MIN[0]);ng=g.sum()
        if not ng: continue
        r=(S.T@(S*w[:,k:k+1]))[g]/n[g];t=(S.T@(S*y[:,k:k+1]))[g]/n[g];st[d][0]+=ng;ok=(r>.0)&(t>=.70);no=ok.sum()
        if not no: continue
        st[d][1]+=no;I,J=np.where(g);I,J,r,t,nn=I[ok],J[ok],r[ok],t[ok],n[g][ok]
        if sec is None: sec=[sums(P,idx[P],lo) for P in(1,2)]
        R=[r];TT=[t];NN=[nn]
        for P in(0,1):
            S2,w2,y2,c2=sec[P];
            if no>400:
                n2=(S2.T@(S2*c2[:,k:k+1]))[I,J];r2=(S2.T@(S2*w2[:,k:k+1]))[I,J];t2=(S2.T@(S2*y2[:,k:k+1]))[I,J]
            else:
                Q=S2[:,I]*S2[:,J];n2=c2[:,k]@Q;r2=w2[:,k]@Q;t2=y2[:,k]@Q
            z=np.maximum(n2,1);R.append(r2/z);TT.append(t2/z);NN.append(n2)
        o1=(NN[1]>=MIN[1])&(NN[2]>=MIN[2]);st[d][2]+=o1.sum();st[d][3]+=R[1][o1].sum();c1=o1&(R[1]>0)&(TT[1]>=.7);st[d][4]+=c1.sum();st[d][5]+=R[2][c1].sum();f=c1&(R[2]>0)&(TT[2]>=.7);st[d][6]+=f.sum()
        for q_ in np.where(f)[0]:
            mi=min(R[0][q_],R[1][q_],R[2][q_])
            if mi>.015: keep.append((mi,bs+(lo+I[q_],lo+J[q_]),MK[k],[float(x[q_]) for x in R],[float(x[q_]) for x in TT],[int(x[q_]) for x in NN]))
def rec(bs,idx):
    evalb(bs,idx)
    if len(bs)+2>=DMAX:return
    for j in range((bs[-1]+1) if bs else 0,K-2):
        if any(same[b,j] for b in bs):continue
        i2=[ (np.where(A[P][0][:,j]>0)[0] if idx[P] is None else idx[P][A[P][0][idx[P],j]>0]) for P in(0,1,2)]
        if len(i2[0])<MIN[0]:continue
        rec(bs+(j,),i2)
        if not bs: print(j,K,nm[j],int(time.time()-t0),{d:int(v[0]) for d,v in st.items()},file=sys.stderr,flush=True)
rec((),[None]*3)
keep.sort(reverse=True,key=lambda x:x[0])
print(mode,'graine',seed,'criteres',K,'marches',len(MK),'duree',int(time.time()-t0))
for d in range(2,DMAX+1):
    v=st[d];print('profondeur %d : testees %d | gagnantes periode 1 %d | rend periode 2 %.4f | tiennent 1+2 %d | rend periode 3 %.4f | tiennent les 3 %d'%(d,v[0],v[1],v[3]/max(v[2],1),v[4],v[5]/max(v[4],1),v[6]),flush=True)
pickle.dump((keep[:20000],nm,st,len(keep)),open('/tmp/w/ex_%s_%d.pkl'%(mode,seed),'wb'))
for x in keep[:12]: print('%.3f'%x[0],x[2],[nm[i] for i in x[1]],np.round(x[3],3),np.round(x[4],3),x[5])
