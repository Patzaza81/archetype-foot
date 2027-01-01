import sys;sys.path.insert(0,'/tmp/w')
from mk import *
import pickle
D=pd.read_pickle('/tmp/w/D.pkl').sort_values('d').reset_index(drop=True);O=odds(D);Yy=Y(D);p=(D.d<'2026-11-18').values
print('cout par pari, cotes 1.20-1.30 / 1.20-1.40 / 1.30-1.50')
S=[]
for m in O:
    r=[m]
    for lo,hi in((1.2,1.3),(1.2,1.4),(1.3,1.5)):
        z=np.isfinite(O[m])&(O[m]>=lo)&(O[m]<=hi);e=Yy[m][z]*O[m][z]-1;r+=[z.sum(),Yy[m][z].mean() if z.any() else 0,e.mean() if z.any() else 0,e[p[z]].mean() if (p&z).any() else 0,e[~p[z]].mean() if (~p&z).any() else 0]
    S.append(r)
T=pd.DataFrame(S,columns=['m']+[x+k for k in('_a','_b','_c') for x in('n','t','r','r1','r2')]);print(T[T.n_a>100].sort_values('r_b',ascending=False).round(3).to_string())
# 20 saisons au prix BetPawa moyen
F,B,OB,res=pickle.load(open('/tmp/w/ml.pkl','rb'));YF=Y(F);s=F.s.values;print('20 saisons, prix type BetPawa')
for m in('V1','V2','X1','X2','12','+1.5','-3.5','-4.5','X1-4.5','X2-4.5','E-2.5','D-2.5','D+.5'):
    md=base().fit(X(F),YF[m]);c=price(md.predict_proba(X(B))[:,1],OB[m])(md.predict_proba(X(F))[:,1]);o=[]
    for lo,hi in((1.2,1.3),(1.2,1.4)):
        z=(c>=lo)&(c<=hi);e=YF[m][z]*c[z]-1;o.append('n%d %.1f%% %+.1f (%s)'%(z.sum(),100*YF[m][z].mean(),100*e.mean(),' '.join('%+.1f'%(100*e[(s[z]>=a)&(s[z]<b)].mean()) for a,b in((2005,2012),(2012,2019),(2019,2026)))))
    print(m,' | '.join(o))
# coupons reels tires au sort : favoris (V1,V2,X1,X2) 1.20-1.30, un pari par match, un jour a la fois
rng=np.random.default_rng(0);L_=[]
for m in('X1','X2','V1','V2'):
    z=np.isfinite(O[m])&(O[m]>=1.2)&(O[m]<=1.3);L_.append(pd.DataFrame({'id':D.id[z],'d':D.d[z],'m':m,'c':O[m][z],'y':Yy[m][z]}))
Q=pd.concat(L_);Q=Q.sample(frac=1,random_state=1).drop_duplicates('id');print('paris favoris 1.20-1.30',len(Q),Q.y.mean(),Q.c.mean(),(Q.y*Q.c-1).mean(),Q.groupby('d').size().describe().round(1).to_dict())
for nm,Q2 in(('favoris',Q),('+1.5',pd.DataFrame({'id':D.id,'d':D.d,'c':O['+1.5'],'y':Yy['+1.5']})[lambda q:(q.c>=1.2)&(q.c<=1.3)])):
    for n,b in((9,.24),(17,.77)):
        R=[];wd={}
        for d,g in Q2.groupby('d'):
            if len(g)<n:continue
            g=g[['c','y']].values;r=[]
            for _ in range(3000):
                k=rng.choice(len(g),n,replace=False);r.append(np.prod(g[k,0])*(1+b) if g[k,1].all() else 0)
            R.append(np.mean(r));wd[d]=np.mean(np.array(r)>0)
        R=np.array(R);print(nm,n,'matchs, jours',len(R),'retour moyen pour 100 : %.0f'%(100*R.mean()),'jours au dessus de 100 : %.0f%%'%(100*(R>1).mean()),'ticket gagnant %.1f%%'%(100*np.mean(list(wd.values()))),'se %.0f'%(100*R.std()/len(R)**.5))
