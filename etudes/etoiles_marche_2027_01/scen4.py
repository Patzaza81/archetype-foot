import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): from scen3 import *
CH={};tot=[];rst=[]
for m in MS:
    P=page[m] if m not in SEL else (C[m]>=1.255)&(C[m]<1.355)
    A=np.where(P&(s>=2014)&(s<2020))[0];B_=np.where(P&(s>=2020))[0];best=None
    for k,l in R.items():
        if k[0]!=m: continue
        i=np.concatenate([x[2] for x in l]);a=i[s[i]<2020];r=np.setdiff1d(A,a)
        if len(a)<20: continue
        v=z(Y[m][a].sum(),len(a),Y[m][r].sum(),len(r))
        if best is None or v>best[0]: best=(v,k,i)
    v,k,i=best;b=i[s[i]>=2020];r=np.setdiff1d(B_,b);CH[m]=k
    print(f'{m:22}{k[1][11:]:18}{k[2]:13} choix {t(i[s[i]<2020],m):18} JUGE 2020+ {t(b,m):20} reste {t(r,m):20} z {z(Y[m][b].sum(),len(b),Y[m][r].sum(),len(r)):.1f}')
    tot+=[(m,x) for x in b];rst+=[(m,x) for x in r]
f=lambda L:(sum(Y[m][x] for m,x in L),len(L))
for nom,ex in(('tous',()),('sans marches Selector',SEL)):
    a,n=f([q for q in tot if q[0] not in ex]);b,k=f([q for q in rst if q[0] not in ex]);print(nom,'etoiles',int(a),n,round(100*a/n,1),'reste',int(b),k,round(100*b/k,1),'z',round(z(a,n,b,k),2))
print('FILTRES FINAUX (appris sur tout)')
FN={m:R[('FINAL',m,CH[m][1])].get(CH[m][2]) for m in MS}
for m in MS: print(m,CH[m][1:],[(a,b,round(c,3)) for a,b,c in (FN[m] or [])])
print('conditions par periode, marche 1',[ (x[0],[(a,b,round(c,3)) for a,b,c in x[1]],t(x[2],'1')) for x in R[CH['1']]])
pickle.dump((CH,FN),open('choix.pkl','wb'))
