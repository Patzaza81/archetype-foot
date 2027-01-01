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
for nom,f in {'wmin':lambda x:-x['wmin'],'cat puis wmin':lambda x:(x['m']!='total_plus_1.5',-x['wmin'])}.items():
  for per in('2026-11-25','2026-12-16'):
    top=[];mil=[];pr=[];tc=[]
    for j,l in J.items():
        if j<per:continue
        b=sorted([x for x in l if x['min']>=.5],key=f);top+=b[:10];mil+=b[10:];pr+=[x for x in l if x['min']<.5]
        if len(b)>10:tc+=b[:10]
    print(nom,per,'etoile',T(top),'| sans',T(mil),'| prudence',T(pr),'| etoile jours >10',T(tc))
print(T([x for x in L if x['m']=='total_plus_1.5']))
