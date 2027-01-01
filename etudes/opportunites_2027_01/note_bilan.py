import pandas as pd,numpy as np
H=pd.read_pickle('hon.pkl');B=pd.read_pickle('bp.pkl')
print(H.groupby('m').agg(n=('y','size'),y=('y','mean'),p=('p','mean'),c=('c','mean')).round(3).to_string())
print(B.groupby('m').agg(n=('y','size'),y=('y','mean'),p=('p','mean'),c=('c','mean')).round(3).to_string())
def auc(s,y):
    r=pd.Series(s).rank().values;n=y.sum();return (r[y==1].sum()-n*(n+1)/2)/(n*(len(y)-n))
# taux du scenario connu avant la saison (honnete), ramene vers l'ensemble
out=[]
for an in range(2015,2026):
    a=H[H.an<an];g=a.y.mean();t=a.groupby('m').y.agg(['sum','size']);r=((t['sum']+100*g)/(t['size']+100))
    q=H[H.an==an].copy();q['r']=q.m.map(r).fillna(g);out.append(q)
Q=pd.concat(out);t=H.groupby('m').y.agg(['sum','size']);g=H.y.mean();r=(t['sum']+100*g)/(t['size']+100);B['r']=B.m.map(r)
for D,nom in((Q,'honnete 2015-25'),(B,'betpawa')):
    D=D.copy();D['mix']=(D.p+D.r)/2;D['cote']=-D.c
    rng=np.random.default_rng(0)
    print('##',nom,len(D),round(D.y.mean(),3))
    for k in('p','r','mix','cote'):
        best=D.sort_values(k).drop_duplicates(['an','i'],keep='last');y=best.y.values;s=best[k].values
        bs=[auc(s[j],y[j]) for j in (rng.integers(0,len(y),len(y)) for _ in range(300))]
        o=best.sort_values(k,ascending=False).y.values;n=len(o)//3
        print(k,len(best),'auc %.3f (%.3f %.3f)'%(auc(s,y),*np.quantile(bs,[.05,.95])),'haut %.3f milieu %.3f bas %.3f'%(o[:n].mean(),o[n:2*n].mean(),o[2*n:].mean()))
best=H.sort_values('p').drop_duplicates(['an','i'],keep='last')
for a,b in((0,.72),(.72,.74),(.74,.76),(.76,.78),(.78,1)):
    z=best[(best.p>=a)&(best.p<b)];print(a,b,len(z),int(z.y.sum()),round(z.y.mean(),3),round(z.p.mean(),3))
