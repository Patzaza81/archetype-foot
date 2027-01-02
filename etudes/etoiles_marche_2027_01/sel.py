import sys;sys.argv=['x','0'];sys.path[:0]=['/home/claude/etude','/home/claude/patzaba']
import pandas as pd,numpy as np,pickle,math
sys.path.insert(0,'/home/claude/patzaza81/archetype-foot')
import scen2 as Z
from archetype_selector.selecteur import un_par_match
W=pd.read_pickle('/home/claude/etude/wf_selecteur.pkl');W=W[W.gagne.notna()]
U=un_par_match(W,W.p.values);U=U[U.p>=0.714091]
print('retenus',U.groupby('canon').size().reindex(['cage_dom_non','ext_plus_0.5','total_moins_4.5']).to_dict(),'officiel 5610 / 1276')
pos={i:n for n,i in enumerate(Z.idx)}
mid=[c for c in U.columns if 'match' in c][0]
t=lambda i,m:f"{int(Z.Y[m][i].sum())}/{len(i)} {100*Z.Y[m][i].mean():.1f}%" if len(i) else '-'
def z(a,b,m):
    a1,n,b1,k=Z.Y[m][a].sum(),len(a),Z.Y[m][b].sum(),len(b)
    if not n or not k:return 0
    p=(a1+b1)/(n+k);return (a1/n-b1/k)/math.sqrt(p*(1-p)*(1/n+1/k))
s=Z.s;last=int(W.saison.max());print('derniere saison',last);RES={}
for m,cs in(('ext_plus_0.5',('cage_dom_non','ext_plus_0.5')),('total_moins_4.5',('total_moins_4.5',))):
    P=np.zeros(len(Z.idx),bool);q=U[U.canon.isin(cs)&(U.cote>=1.255)]
    for x in q[mid]:
        n=pos.get(int(str(x)[2:]))
        if n is not None:P[n]=True
    band=(Z.C[m]>=1.255)&(Z.C[m]<1.405);print('##',m,'vrais choix Selector',t(np.where(P&(s>=2014)&(s<2020))[0],m),'|',t(np.where(P&(s>=2020))[0],m))
    for nom,pop in(('ses choix',P),('meme cote',band)):
        out={}
        for a_,b_ in((2014,2015),(2016,2017),(2018,2019),(2020,2021),(2022,2023),(2024,2026)):
            av=s<a_
            if (av&pop).sum()<150:continue
            for f,(c,mask) in Z.cherche(m,av,pop).items(): out.setdefault(f,[]).append((a_,c,np.where(mask&(s>=a_)&(s<=b_)&P)[0]))
        fin=Z.cherche(m,s<2100,pop)
        for f,l in out.items():
            i=np.concatenate([x[2] for x in l]);a,b=i[s[i]<2020],i[s[i]>=2020];ra=np.setdiff1d(np.where(P&(s>=2014)&(s<2020))[0],a);rb=np.setdiff1d(np.where(P&(s>=2020))[0],b)
            c=fin.get(f);RES[(m,nom,f)]=c[0] if c else None
            print(f'  {nom:10}{f:13} {t(a,m):19} z{z(a,ra,m):5.1f} | JUGE {t(b,m):19} reste {t(rb,m):19} z{z(b,rb,m):5.1f}',[(u,o,round(k,3)) for u,o,k in (c[0] if c else [])])
pickle.dump(RES,open('/home/claude/etude/sel_res.pkl','wb'))
