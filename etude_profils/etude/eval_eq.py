import pandas as pd, numpy as np, math
df=pd.read_pickle('eq.pkl')
D_=sorted(pd.read_pickle('ds.pkl').date); C1,C2=D_[int(len(D_)*0.5)],D_[int(len(D_)*0.75)]
df['P']=np.where(df.date<C1,1,np.where(df.date<C2,2,3))
def lb(k,n,z=1.96):
    if not n: return 0
    p=k/n; return (p+z*z/(2*n)-z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)))/(1+z*z/n)
rows=[]
for (side,mk),g in df.groupby(['side','marche']):
    base=g[g.P==3].gagne.mean()
    best=None
    for r in (0.75,0.8,0.85,0.9,1.0):
        for nmin in range(4,13):
            s=g[(g.taux>=r)&(g.n>=nmin)]
            a=s[s.P<3]; b=s[s.P==3]
            if len(a)<40 or len(b)<20: continue
            sc=lb(a.gagne.sum(),len(a))
            if best is None or sc>best[0]: best=(sc,r,nmin,a,b)
    if best:
        sc,r,nmin,a,b=best
        rows.append(dict(cote_lieu=side,marche=mk,regle=f"≥{int(r*100)}% sur ≥{nmin} matchs",base3=round(base,3),t12=round(a.gagne.mean(),3),n12=len(a),t3=round(b.gagne.mean(),3),n3=len(b),lb3=round(lb(b.gagne.sum(),len(b)),3),cote3=round(b.cote.mean(),2),rend3=round(np.where(b.gagne,b.cote-1,-1).mean(),3)))
R=pd.DataFrame(rows).sort_values('t3',ascending=False)
pd.set_option('display.width',250); pd.set_option('display.max_rows',100)
print(R.to_string(index=False))
R.to_pickle('eq_regles.pkl')
