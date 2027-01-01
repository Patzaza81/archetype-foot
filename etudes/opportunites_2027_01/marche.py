import pandas as pd,numpy as np
LF=pd.read_pickle('LF.pkl');LB=pd.read_pickle('LB.pkl');MK=['X1','X2','-3.5','X1-4.5']
def deux(L):
    st=set(zip(L[L.nc==3].i,L[L.nc==3].s));z=L[(L.nc==2)&L.m.isin(MK)];return z[[k not in st for k in zip(z.i,z.s)]].copy()
F,B=deux(LF),deux(LB);un=lambda z:z.sort_values('p').drop_duplicates(['i','s'],keep='last')
T=lambda q:'%d/%d %.1f%%'%(q.y.sum(),len(q),100*q.y.mean()) if len(q) else '-'
E=[0,.70,.715,.725,.735,.745,.755,.765,1]
for m in MK:
    print('##',m)
    for a,b in zip(E,E[1:]):
        print('  note %.3f-%.3f'%(a,b),*[T(q[(q.m==m)&(q.p>=a)&(q.p<b)]) for q in(F,F[F.s<2019],F[F.s>=2019],B)],sep=' | ')
# limite par marche apprise sur les saisons d'avant seulement : plus petite note a partir de laquelle la reussite des paris voisins (+-1 point) atteint la cible
G=np.round(np.arange(.69,.781,.005),3)
def seuil(h,cible,nmin=150):
    for g in G:
        v=h[(h.p>=g-.01)&(h.p<g+.01)]
        r=h[h.p>=g]
        if len(v)>=nmin and v.y.mean()>=cible and r.y.mean()>=cible:return g
    return 1.
for cible in(.72,.74,.75):
    a,b,c=[],[],[]
    for an in range(2013,2026):
        h=F[F.s<an];q=F[F.s==an];S={m:seuil(h[h.m==m],cible) for m in MK};S0=seuil(h,cible);a.append(un(q[q.p>=q.m.map(S)]));b.append(un(q[q.p>=.715]));c.append(un(q[q.p>=S0]))
    h=F;S={m:seuil(h[h.m==m],cible) for m in MK};S0=seuil(h,cible)
    print('cible',cible,'| par marche',T(pd.concat(a)),'| 72 pour tous',T(pd.concat(b)),'| limite unique apprise',T(pd.concat(c)),'| seuils',S,S0,'| BP par marche',T(un(B[B.p>=B.m.map(S)])),'BP 72',T(un(B[B.p>=.715])))
    A,C=pd.concat(a),pd.concat(b);g=A.groupby('s').y.mean()-C.groupby('s').y.mean();print('   saisons ou par marche est mieux',(g>0).sum(),'/',len(g),'ecart',round(100*g.mean(),2))
q=un(F[F.s>=2013]);print('sans limite',T(q));
# a volume egal : note la plus haute pour tous, meme nombre de paris
for cible in(.72,.74,.75):
    a=pd.concat([un((lambda q,S:q[q.p>=q.m.map(S)])(F[F.s==an],{m:seuil(F[(F.s<an)&(F.m==m)],cible) for m in MK})) for an in range(2013,2026)]);d=q.sort_values('p',ascending=False).head(len(a));print('volume egal',cible,T(a),'note unique',round(d.p.min(),4),T(d))
