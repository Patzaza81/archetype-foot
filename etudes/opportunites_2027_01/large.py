import sys;sys.path.insert(0,'/tmp/w')
from mk import *
import pickle,json,time
F,B,OB,res=pickle.load(open('/tmp/w/ml.pkl','rb'));YF=Y(F);s=F.s.values
S=json.load(open('/tmp/w/main/moteur_opportunites/scenarios.json'))['scenarios']
K={'1N':'X1','total_moins_3.5':'-3.5','dom_moins_2.5':'D-2.5','12':'12','N2':'X2','ext_moins_1.5':'E-1.5','1':'V1','1N&total_moins_4.5':'X1-4.5','1N&total_plus_1.5':'X1+1.5'}
h_,a_=F.h.values,F.a.values;hb,ab=B.h.values,B.a.values
import pandas as pd
dd=pd.read_pickle('/tmp/w/D.pkl').set_index('id').loc[B.id].reset_index()
YF=dict(YF);OB=dict(OB)
YF['X1-4.5']=((h_>=a_)&(h_+a_<5)).astype(float);YF['X1+1.5']=((h_>=a_)&(h_+a_>1)).astype(float)
YBB={'X1-4.5':((hb>=ab)&(hb+ab<5)).astype(float),'X1+1.5':((hb>=ab)&(hb+ab>1)).astype(float)}
for n_,l_,k_ in(('X1-4.5','4.5','moins'),('X1+1.5','1.5','plus')):
    o_=dd['dc_total_%s|1N|%s'%(l_,k_)];i_=1/(1/dd['1x2_total_%s|1|%s'%(l_,k_)]+1/dd['1x2_total_%s|N|%s'%(l_,k_)]);OB[n_]=o_.where((o_/i_).between(.9,1.1)).values

P={};C={}
for m in set(K.values()):
    md=base().fit(X(F),YF[m]);P[m]=md.predict_proba(X(F))[:,1];C[m]=price(md.predict_proba(X(B))[:,1],OB[m])(P[m])

YB=dict(Y(B));YB.update(YBB);LF=[];LB=[]
for q in S:
    m=K[q['marche']];pb=base().fit(X(F),YF[m]).predict_proba(X(B))[:,1]
    for D,PP,CC,YY,L in((F,P[m],C[m],YF[m],LF),(B,pb,OB[m],YB[m],LB)):
        w=np.isfinite(CC)&(CC>=q['cote_de'])&(CC<q['cote_a']);nc=sum(((D[v].values<=x) if o=='<=' else (D[v].values>x)).astype(int) for v,o,x in q['conditions'])
        i=np.where(w)[0];L.append(pd.DataFrame(dict(i=i,m=m,nc=nc[i],p=PP[i],c=CC[i],y=YY[i],s=(s[i] if D is F else 2026))))
LF=pd.concat(LF);LB=pd.concat(LB);print('matchs betpawa',len(B),B.d.nunique() if 'd' in B else '')
for nom,L in(('hist 2005-25',LF),('hist 2019+',LF[LF.s>=2019]),('betpawa',LB)):
    print('##',nom)
    for k in(3,2,1,0):
        z=L[L.nc==k];u=z.sort_values('p').drop_duplicates('i',keep='last');print('conditions',k,len(u),int(u.y.sum()),'%.3f attendu %.3f cote %.3f'%(u.y.mean(),u.p.mean(),u.c.mean()))
    for n,f in(('3 ou 2',lambda z:z.nc>=2),('note>=76 sans condition',lambda z:z.p>=.76),('3 ou (2 et note>=76)',lambda z:(z.nc==3)|((z.nc==2)&(z.p>=.76))),('2 et note>=76',lambda z:(z.nc==2)&(z.p>=.76)),('2 et note 74-76',lambda z:(z.nc==2)&(z.p>=.74)&(z.p<.76)),('2 et <74',lambda z:(z.nc==2)&(z.p<.74))):
        u=L[f(L)].sort_values('p').drop_duplicates('i',keep='last');print(n,len(u),int(u.y.sum()),'%.3f attendu %.3f cote %.3f'%(u.y.mean(),u.p.mean(),u.c.mean()))
    z=L[L.nc==2].groupby('m').agg(n=('y','size'),g=('y','sum'),y=('y','mean'),p=('p','mean'),c=('c','mean')).round(3);print(z.to_string())
