import sys,pickle,json,numpy as np
sys.path.insert(0,'/home/claude/etude')
from opp import *
CH,FN=pickle.load(open(D+'choix.pkl','rb'));MD=pickle.load(open(D+'md.pkl','rb'));L=pickle.load(open(D+'reel.pkl','rb'))
from pat_selection.suivi import charger_archive
from distributeur import suivi as SU, regle as RG
A={str(x.get('match_id')):x for x in charger_archive().values()};CHM=OR.championnats(A)
lg=lambda p:math.log(p/(1-p))
def note(m,f): return float(MD[m].predict_proba([[lg(f['p1']),lg(f['p2']),lg(min(max(f['pN'],.02),.6)),lg(f['po'])]])[0,1])
def passe(m,f):
    if m=='total_plus_1.5': return True
    g={**f,'note':note(m,f)};return all(g[v]<=k if o=='<=' else g[v]>k for v,o,k in FN[m])
t=lambda l:f"{sum(x['g'] for x in l)}/{len(l)} {100*sum(x['g'] for x in l)/max(1,len(l)):.1f}%"
E=[x for x in L if x['cote']>=1.255 and (x['f'] or x['m']=='total_plus_1.5')]
for x in E:x['et']=passe(x['m'],x['f'])
print('REEL',t(E),'etoile',t([x for x in E if x['et']]),'reste',t([x for x in E if not x['et']]),min(x['j'] for x in E),max(x['j'] for x in E))
for m in [*FN,'total_plus_1.5']: print(' ',m,'etoile',t([x for x in E if x['m']==m and x['et']]),'reste',t([x for x in E if x['m']==m and not x['et']]))
print('AUJOURD HUI')
for (mid,k),l in SU.paris_en_vigueur(SU.lire()).items():
    if l['jour']=='2027-01-02' and mid in A and l['cote']>=1.255:
        f,_r=OR.mesures(A[mid],CHM,S)
        if k=='total_plus_1.5' or (f and passe(k,f)): print(l['heure'],l['domicile'],'-',l['exterieur'],k,l['cote'],l['lieu'])
from collections import Counter
c=Counter(x['j'] for x in E if x['et']);n=Counter(x['j'] for x in E);print('etoiles par jour moyenne',round(sum(c.values())/len(n),1),'max',max(c.values()),'jours',len(n),'jours sans',sum(1 for j in n if not c[j]))
