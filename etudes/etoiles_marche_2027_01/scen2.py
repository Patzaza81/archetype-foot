import pickle,numpy as np,time,sys,json
G=pickle.load(open('/home/claude/etude/scen_data.pkl','rb'));globals().update(G);t0=time.time()
MS=list(page);FV=V+['note']
def wil(k,n,z=1.64):
    n=np.maximum(n,1);q=k/n;return (q+z*z/2/n-z*np.sqrt(np.maximum(q*(1-q),0)/n+z*z/4/n/n))/(1+z*z/n)
SEL=('ext_plus_0.5','total_moins_4.5')
def conds(m,av):
    XX=np.c_[X,NT[m]];T=[];va=[]
    for n,v in enumerate(FV):
        q=np.unique(np.quantile(XX[av,n],[.15,.3,.5,.7,.85]))
        for k in q: T.append(XX[:,n]<=k);va.append((v,'<=',float(k)));T.append(XX[:,n]>k);va.append((v,'>',float(k)))
    return np.column_stack(T).astype(np.float32),va
def cherche(m,av,pop):
    """meilleur filtre de chaque famille, appris sur av seulement ; stable sur trois tiers de saisons ; garde au moins 15% des paris"""
    M,va=conds(m,av&pop);ii=np.where(av&pop)[0];S_=M[ii];y=Y[m][ii].astype(np.float32);ss=s[ii];b0=y.mean();K=S_.shape[1]
    cut=np.quantile(ss,[1/3,2/3]);tiers=[ss<=cut[0],(ss>cut[0])&(ss<=cut[1]),ss>cut[1]];nm=max(60,.15*len(ii))
    def matr(mask):
        A=S_[mask];yy=y[mask];TN=[];TG=[]
        for t in tiers:
            a=A[t[mask]];TN.append(a.T@a);TG.append(a.T@(a*yy[t[mask]][:,None]))
        return TN,TG
    base=[y[t].mean() for t in tiers];R={}
    TN,TG=matr(np.ones(len(ii),bool));N=sum(TN);Gg=sum(TG)
    ok=(N>=nm)
    for n_,g_,b in zip(TN,TG,base): ok&=(n_>=15)&(g_/np.maximum(n_,1)>b+.005)
    lb=np.where(ok,wil(Gg,N),0);note=[i for i,c in enumerate(va) if c[0]=='note' and c[1]=='>'];d=np.diag(lb)
    def put(f,val,J):
        if val>0: R[f]=(float(val),[int(j) for j in J])
    j=max(note,key=lambda i:d[i]);put('note',d[j],[j])
    dd=d.copy();dd[[i for i,c in enumerate(va) if c[0]=='note']]=0;j=int(dd.argmax());put('1 stat',dd[j],[j])
    sub=lb[note];k=np.unravel_index(sub.argmax(),sub.shape);put('note+1 stat',sub[k],[note[k[0]],k[1]])
    L=lb.copy();nn=[i for i,c in enumerate(va) if c[0]=='note'];L[nn]=0;L[:,nn]=0;k=np.unravel_index(L.argmax(),L.shape);put('2 stats',L[k],k)
    best=(0,None)
    for i in range(K):
        mk=S_[:,i]>0
        if mk.sum()<nm: continue
        TN,TG=matr(mk);N=sum(TN);ok=N>=nm
        for n_,g_,b in zip(TN,TG,base): ok&=(n_>=15)&(g_/np.maximum(n_,1)>b+.005)
        l=np.where(ok,wil(sum(TG),N),0);k=np.unravel_index(l.argmax(),l.shape)
        if l[k]>best[0]: best=(l[k],(i,*k))
    if best[1]: put('3 conditions',best[0],best[1])
    return {f:([va[j] for j in J],M[:,J].all(1)) for f,(v_,J) in R.items()}
if __name__=='__main__':
    ms=[m for k,m in enumerate(MS) if k%2==int(sys.argv[1])]
    out={}
    for m in ms:
        band=(C[m]>=1.255)&(C[m]<1.405);P=page[m] if m not in SEL else (C[m]>=1.255)&(C[m]<1.355)
        for nom,pop in (('appris sur paris du moteur',P),('appris sur tous les matchs',band)):
            if m in SEL and pop is P: continue
            for a_,b_ in((2014,2015),(2016,2017),(2018,2019),(2020,2021),(2022,2023),(2024,2026)):
                av=s<a_;cur=(s>=a_)&(s<=b_)&P
                if (av&pop).sum()<150: continue
                for f,(c,mask) in cherche(m,av,pop).items(): out.setdefault((m,nom,f),[]).append((a_,c,np.where(mask&cur)[0]))
        print(m,int(time.time()-t0),flush=True)
        for nom,pop in (('appris sur paris du moteur',P),('appris sur tous les matchs',band)):
            if m in SEL and pop is P: continue
            out[('FINAL',m,nom)]={f:c for f,(c,_) in cherche(m,s<2100,pop).items()}
        pickle.dump(out,open(f'/home/claude/etude/scen_{sys.argv[1]}.pkl','wb'))
    print('fini')
