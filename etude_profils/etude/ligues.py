import numpy as np, pandas as pd, math, json
exec(open('cherche.py').read().split("FEAT = {")[0])
D_=sorted(df.date); C1,C2=D_[int(len(df)*0.5)],D_[int(len(df)*0.75)]
per=np.where(df.date<C1,1,np.where(df.date<C2,2,3))
def lb(k,n,z=1.96):
    if not n: return 0
    p=k/n; return (p+z*z/(2*n)-z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)))/(1+z*z/n)
out=[]
for nom,(y,cc) in MARCHES.items():
    c=df[cc].values.astype(float); j=np.nan_to_num(c)>=1.26
    base=[y[j&(per==p)].mean() for p in (1,2,3)]
    for comp,g in df[j].groupby('comp'):
        idx=g.index.values
        if len(idx)<40: continue
        r=[]; ok=True
        for p in (1,2,3):
            ii=idx[per[idx]==p]
            if len(ii)<8: ok=False; break
            r.append((int(y[ii].sum()),len(ii)))
        if not ok: continue
        k=sum(a for a,b in r); n=sum(b for a,b in r); mn=min(a/b for a,b in r)
        bt=np.mean(base)
        if lb(k,n)>bt and mn>bt:
            out.append(dict(marche=nom,comp=comp,taux=round(k/n,3),n=n,lb=round(lb(k,n),3),periodes=[f"{a}/{b}" for a,b in r],base=round(bt,3),cote=round(float(c[idx].mean()),2),rend=round(float(np.where(y[idx],c[idx]-1,-1).mean()),3)))
out.sort(key=lambda x:-(x['lb']-x['base']))
for o in out[:60]: print(o['marche'],'|',o['comp'],'|',o['taux'],o['n'],o['periodes'],'base',o['base'],'cote',o['cote'],'rend',o['rend'])
print(len(out)); json.dump(out,open('ligues.json','w'),ensure_ascii=False)
