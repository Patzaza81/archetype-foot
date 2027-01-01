import sys;sys.path.insert(0,'/tmp/w')
import pandas as pd,numpy as np,pickle
from datetime import date
from ft import one,combo
A=pickle.load(open('/tmp/w/arch.pkl','rb'));D=pd.read_pickle('/tmp/w/D.pkl').set_index('id');R=[]
O=lambda s:date.fromisoformat(s).toordinal()
LG={}
for i,x in D.sort_values('d').iterrows(): LG.setdefault(x.comp,[]).append((x.d,x.h+x.a,x.h==x.a,x.h>x.a))
ids=set(D.index)
# moyenne du championnat : depuis les matchs des equipes de l archive
LM={}
for x in A:
    for e in('equipe_dom','equipe_ext'):
        for z in ((x.get('assemblage') or {}).get(e) or {}).get('matchs',[]):
            if z.get('domicile') and z.get('buts_marques') is not None: LM.setdefault(x['competition'],{})[(z['url_match'] if z.get('url_match') else z['date']+str(z.get('adversaire')))]=(z['date'],z['buts_marques'],z['buts_encaisses'])
LM={k:sorted(v.values()) for k,v in LM.items()}
for x in A:
    i=x['match_id']
    if i not in ids: continue
    w=D.loc[i];d=O(x['date']);r=[]
    for e,f in(('equipe_dom',1),('equipe_ext',0)):
        H=sorted((O(z['date']),int(z['domicile']),z['buts_marques'],z['buts_encaisses']) for z in ((x.get('assemblage') or {}).get(e) or {}).get('matchs',[]) if z.get('buts_marques') is not None and z['date']<x['date'] and z['date']>='2026-01-01');r.append(one(H,d,f))
    if None in r: continue
    l=np.array([(a+b,a==b,a>b) for q,a,b in LM.get(x['competition'],[]) if q<x['date']],float)
    if len(l)<30: continue
    try:
        k=1/w['1x2|1']+1/w['1x2|N']+1/w['1x2|2'];po=(1/w['over_under_2.5|plus'])/(1/w['over_under_2.5|plus']+1/w['over_under_2.5|moins'])
    except Exception: continue
    if not (k>1 and po>0): continue
    dt=date.fromisoformat(x['date']);o=combo(r,dict(lT=l[:,0].mean(),lX=l[:,1].mean(),lH=l[:,2].mean(),mois=(dt.month+5)%12,jour=dt.weekday()))
    o.update(id=i,d=x['date'],h=w.h,a=w.a,p1=1/w['1x2|1']/k,pX=1/w['1x2|N']/k,p2=1/w['1x2|2']/k,po=po,comp=x['competition']);R.append(o)
F=pd.DataFrame(R);F.to_pickle('/tmp/w/FB.pkl');print(F.shape)
