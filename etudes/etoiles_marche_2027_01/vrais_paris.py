"""Étoiles et prudence (01/01/2027) : vrais paris gelés, 25/11 au 31/12/2026. Usage, à la racine : PYTHONPATH=. python etudes/distributeur_2026_12/etoiles_prudence.py"""
from collections import defaultdict
from datetime import datetime,timezone
from distributeur import regle as R, suivi as S
from moteur_moteurs import regle as RM, marches as MK
from pat_selection.suivi import charger_archive
P=R.charger();A={str(x.get('match_id')):x for x in charger_archive().values()};sc=RM.scores()
now=datetime.now(timezone.utc);C=R.candidats(S.lire_sources(P),P)
tous=S.reels(S.SRC.tous(),sc,now)
L=[]
for mid,cs in C.items():
    x=A.get(mid)
    if not x or mid not in sc: continue
    for c in cs:
        j=str(c['coup_d_envoi_utc'])[:10]
        if not '2026-11-25'<=j<='2026-12-31':continue
        v=R.au_lieu(x,c['marche']);ok=R.soutenu(v,P)
        t=[v[k]['passe']/v[k]['joues'] if v[k]['joues'] else 0 for k in('dom','ext')]
        w=[RM.wilson(v[k]['passe'],v[k]['joues']) if v[k]['joues'] else 0 for k in('dom','ext')]
        n=sum(v[k]['joues'] for k in('dom','ext'));g=sum(v[k]['passe'] for k in('dom','ext'))
        L.append(dict(j=j,mid=mid,m=c['marche'],s=c['source'],cote=c['cote'],ok=ok,min=min(t),wmin=min(w),tot=g/n if n else 0,wtot=RM.wilson(g,n) if n else 0,r=c['rang'],g=bool(MK.gagne(c['marche'],*sc[mid])),c=c))
def T(l): return f"{sum(x['g'] for x in l)}/{len(l)} {100*sum(x['g'] for x in l)/max(1,len(l)):.1f}% cote {sum(x['cote'] for x in l)/max(1,len(l)):.2f}"
J=defaultdict(list)
for x in L:J[x['j']].append(x)
import random
H={ (s['source'],s['marche'],s.get('cote_max_exclue')):s['histoire'][0]/s['histoire'][1] for s in P['specialistes']}
def hist(x):
    s=P['specialistes'][x['r']]; return s['histoire'][0]/s['histoire'][1]
def passe(x):
    q=[y['g'] for y in L if y['j']<x['j'] and (y['s'],y['m'])==(x['s'],x['m'])]
    return RM.wilson(sum(q),len(q)) if q else 0
for x in L: x['pw']=passe(x); x['h']=hist(x)
jours=[j for j,l in J.items() if len([x for x in l if x['min']>=.5])>10]
print('jours avec plus de 10 paris non orange',len(jours),min(jours),max(jours))
for nom,f in {'ETOILE ACTUELLE':lambda x:(x['m']!='total_plus_1.5',-x['wmin']),'tableau (passe seulement)':lambda x:(-x['pw'],-x['wmin']),'anciennes saisons du marche':lambda x:(-x['h'],-x['wmin']),'les deux equipes ensemble':lambda x:-x['wtot']}.items():
    top=[];r=[]
    for j in jours:
        b=sorted([x for x in J[j] if x['min']>=.5],key=f);top+=b[:10];r+=b[10:]
    print(nom,'| top10',T(top),'| reste',T(r))
b=[x for j in jours for x in J[j] if x['min']>=.5];print('tous',T(b))
for lo,hi in((.5,.6),(.6,.7),(.7,.8),(.8,.9),(.9,1.01)): print('equipe la moins favorable',lo,T([x for x in L if lo<=x['min']<hi]))
print('=== REEL')
a=[x for x in L if x['s']=='Élites' and x['cote']<1.195]; b=[x for x in L if x['s']=='Élites' and 1.195<=x['cote']<1.255]; c=[x for x in L if not(x['s']=='Élites' and x['cote']<1.255)]
print('Elites <1.20',T(a),'| 1.20-1.25',T(b),'| autres',T(c)); print(sorted((x['j'],x['cote'],x['g'],x['c'].get('match_id')) for x in a))
print('jours',len(J),'avec A',len({x['j'] for x in a}))
print('=== REEL2')
for nom,f in {'etoile':lambda x:(x['m']!='total_plus_1.5',-x['wmin']),'cote':lambda x:x['cote']}.items():
    top=[];r=[]
    for j in jours:
        b=sorted([x for x in J[j]],key=f) if nom=='cote' else sorted([x for x in J[j] if x['min']>=.5],key=f)
        top+=b[:10];r+=b[10:]
    print(nom,T(top),'reste',T(r))
N_=[x for x in L if x['cote']>=1.255]
for lo,hi in((1,1.2),(1.2,1.255),(1.255,1.265),(1.265,1.275),(1.275,1.285),(1.285,1.305),(1.305,1.355),(1.355,9)): print(lo,hi,T([x for x in L if lo<=x['cote']<hi]))
