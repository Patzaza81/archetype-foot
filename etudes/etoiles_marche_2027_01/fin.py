import sys,pickle,numpy as np
sys.path.insert(0,'/home/claude/etude')
from opp import *
from moteur_moteurs import marches as MK
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler,PolynomialFeatures
from sklearn.pipeline import make_pipeline
B=pickle.load(open(D+'base.pkl','rb'));B=[m for m in B if 0<m['p1']<1]
lg=lambda p:np.log(p/(1-p))
def q(p1,p2,pn,po): return [lg(p1),lg(p2),lg(min(max(pn,.02),.6)),lg(po)]
Q=np.array([q(m['p1'],m['p2'],m['pX'],m['po25']) for m in B])
L=pickle.load(open(D+'reel.pkl','rb'));R=[x for x in L if x['cote']>=1.255]
MD={}
for m in sorted({x['m'] for x in R}|{'1N&total_moins_4.5'}):
    y=np.array([MK.gagne(m,b['h'],b['a']) for b in B],int);MD[m]=make_pipeline(StandardScaler(),PolynomialFeatures(3),StandardScaler(),LogisticRegression(C=.05,max_iter=600)).fit(Q,y)
pickle.dump(MD,open(D+'md.pkl','wb'))
from pat_selection.suivi import charger_archive
A={str(x.get('match_id')):x for x in charger_archive().values()}
for x in R:
    c=OR.chances_cotes(A[x['mid']]);x['note']=float(MD[x['m']].predict_proba([q(c['p1'],c['p2'],c['pN'],c['po'])])[0,1]) if c else None
t=lambda l:f"{sum(o['g'] for o in l)}/{len(l)} {100*sum(o['g'] for o in l)/max(1,len(l)):.1f}%"
ok=[x for x in R if x['note'] is not None];print('reels >=1.26',t(R),'notes',t(ok))
for a,b in((0,.70),(.70,.72),(.72,.74),(.74,.76),(.76,.78),(.78,1)): print('note',a,b,t([x for x in ok if a<=x['note']<b]))
from collections import defaultdict
J=defaultdict(list)
for x in ok:J[x['j']].append(x)
for nom,f in {'note':lambda x:-x['note'],'etoile':lambda x:(x['min']<.5,x['m']!='total_plus_1.5',-x['wmin'])}.items():
    for k in(3,5,10):
        top=[];r=[]
        for l in J.values():
            if len(l)<=10: continue
            l=sorted(l,key=f);top+=l[:k];r+=l[k:]
        print(nom,'top',k,t(top),'reste',t(r),'jours',sum(len(l)>10 for l in J.values()))
import collections;
for m in MD: print(m,t([x for x in ok if x['m']==m]),'note moy',round(float(np.mean([x['note'] for x in ok if x['m']==m] or [0])),3))
# demain
P=json.load(open('site/donnees/pronostics.json'))['paris'];from distributeur import suivi as SU
E=SU.paris_en_vigueur(SU.lire());out=[]
for (mid,k),l in E.items():
    if l['jour']!='2027-01-02' or mid not in A: continue
    c=OR.chances_cotes(A[mid]);
    if not c: out.append((None,l));continue
    out.append((float(MD[k].predict_proba([q(c['p1'],c['p2'],c['pN'],c['po'])])[0,1]) if k in MD else None,l))
print('DEMAIN')
for n,l in sorted(out,key=lambda z:-(z[0] or 0)): print(n and round(100*n,1),l['heure'],l['domicile'],'-',l['exterieur'],l['marche'],l['cote'],l['lieu']['dom']['passe'],l['lieu']['dom']['joues'],l['lieu']['ext']['passe'],l['lieu']['ext']['joues'])
print('=== REEL PAR MARCHE')
O_,_x=pickle.load(open(D+'hon.pkl','rb'));ref={}
for o in O_:
    if o['cote']>=1.255 and o.get('hn') is not None and np.isfinite(o['hn']): ref.setdefault(o['m'],[]).append(o['hn'])
print({m:len(v) for m,v in ref.items()})
for m in MD:
    l=[x for x in ok if x['m']==m];print(m,t(l),'note>=76:',t([x for x in l if x['note']>=.76]))
rl=[x for x in ok if x['m'] in ref]
for x in rl:x['rel']=float(np.mean(np.array(ref[x['m']])<x['note']))
for c in(.8,.9): print('rang>=',c,t([x for x in rl if x['rel']>=c]),'reste',t([x for x in rl if x['rel']<c]))
print('demain rang')
for n,l in out:
    if n and l['marche'] in ref and l['cote']>=1.255: print(round(float(np.mean(np.array(ref[l['marche']])<n)),2),round(100*n,1),l['domicile'],l['marche'],l['cote'])
