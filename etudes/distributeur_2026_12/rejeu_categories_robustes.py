"""Rejeu chronologique : Catégories (3 marchés) et Robustes, avec le code de production, matchs passés seulement."""
import sys,pickle,time,os,json
RACINE=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..')); sys.path.insert(0,RACINE); os.chdir(RACINE); DONNEES=os.environ['AUDIT_DONNEES']
import numpy as np, verif_categories as VC
from collections import defaultdict
from pat_selection import matrice as M, robuste as R, classement as CL
part,nb=int(sys.argv[1]),int(sys.argv[2])
B=pickle.load(open(os.path.join(DONNEES,'base.pkl'),'rb'))
Z=VC.charger(); P=M.charger(variante='robustes'); Pb,Pp=R.cas(P,'buts'),R.cas(P,'points'); Pc=R.cas(P,P['avance_classement'])
H=M.Historique(M.lire_base(),P['n_min'])
CATS={'total_moins_3.5':('over_under_3.5','moins'),'total_plus_1.5':('over_under_1.5','plus'),'1N&total_moins_4.5':('dc_total_4.5','1N|moins')}
G={'total_moins_3.5':lambda h,a:h+a<=3,'total_plus_1.5':lambda h,a:h+a>=2,'1N&total_moins_4.5':lambda h,a:h>=a and h+a<=4}
# buts du championnat avant chaque jour
tot=defaultdict(list)
for m in B: tot[(m['competition'],m['saison'])].append((m['jour'],m['h']+m['a']))
import bisect
idxc={k:([x[0] for x in v],np.concatenate(([0],np.cumsum([x[1] for x in v])))) for k,v in tot.items()}
out=[];t=time.time();_c={}
sel0=R.selection
def sel(hist,p,Pv,avant,dec=None):
    k=(Pv['variante'],dec)
    if k not in _c:_c[k]=sel0(hist,p,Pv,avant,dec)
    return _c[k]
R.selection=sel
for i,m in enumerate(B):
    if int(m['saison'])<2012 or i%nb!=part: continue
    j=m['jour']; D=[x for x in m['dom_matchs'] if x['date']<j]; E=[x for x in m['ext_matchs'] if x['date']<j]
    ld=[(x['buts_marques'],x['buts_encaisses']) for x in D if x['domicile']]; le=[(x['buts_marques'],x['buts_encaisses']) for x in E if not x['domicile']]
    if len(ld)<4 or len(le)<4: continue
    js,cs=idxc[(m['competition'],m['saison'])]; n=bisect.bisect_left(js,j); champ=(float(cs[n]),n)
    moy=lambda L:{'buts_marques':sum(x['buts_marques'] for x in L)/len(L),'buts_encaisses':sum(x['buts_encaisses'] for x in L)/len(L)}
    c=VC.mesures(ld,le,moy(D),moy(E),champ,Z); cotes=m['cotes']; h,a=m['h'],m['a']; prises={}
    for e in VC.evaluer(c,Z):
        mk=e['marche']
        if mk not in CATS: continue
        k,s=CATS[mk]; co=(cotes.get(k) or {}).get(s)
        if co is None or co<VC.cote_min(mk,1.26)-1e-9: continue
        if mk=='total_moins_3.5':
            if c['hM']+c['aM']>3.1: continue
            if n>=30 and champ[0]/n>=3.0: continue                     # filtre du championnat (non évaluable : gardé)
        prises[mk]=co; out.append(('Catégories',i,mk,co,bool(G[mk](h,a))))
    LH,LA=ld[::-1][:10],le[::-1][:10]
    if len(LH)<P['n_min'] or len(LA)<P['n_min']:
        if 'total_plus_1.5' in prises: out.append(('Robustes',i,'total_plus_1.5',prises['total_plus_1.5'],bool(h+a>=2)))
        continue
    p=M.profil(*M.sommes(LH),*M.sommes(LA),M.points(LH),M.points(LA)); _c.clear()
    ib,ip=sel(H,p,Pb,j),sel(H,p,Pp,j)
    rob={}
    for cle,lib,f,(k,s) in M.MARCHES:
        co=(cotes.get(k) or {}).get(s) or ((cotes.get(k) or {}).get(s.lower()))
        if co is None or co<P['cote_min']: continue
        tb,tp=R._taux(H,ib,cle)[0],R._taux(H,ip,cle)[0]
        if not((tb or 0)>P['seuil'] or (tp or 0)>P['seuil']): continue
        if cle=='plus15':
            F=P['plus15_filtre'];T=round(p['dom_marque']+p['dom_encaisse']+p['ext_marque']+p['ext_encaisse'],1)
            if T<F['total_min']-1e-9: continue
            tx,nn=H.plus15_championnat(m['competition'],j,F['jours'])
            if tx is not None and nn>=F['matchs_min'] and tx<F['championnat_min']-1e-9: continue
        if cle in P['marches_x1'] and p['ext_points']>P['x1_points_ext_max']+1e-9: continue
        if cle in P['avance_classement_marches']:
            pd_,pe_=sum(CL._points(x) for x in D),sum(CL._points(x) for x in E);jd,je=len(D),len(E)
            num,den=pd_*je-pe_*jd,jd*je;C={'dom':{'points':pd_,'joues':jd},'ext':{'points':pe_,'joues':je},'avance':((20*num+den)//(2*den))/10}
            if not CL.decision(cle,C,Pc)['passe']: continue
        ep=R.epreuves(H,p,j,cle,LH,LA,P,('d','e'))
        if any(x['taux'] is not None and x['taux']<=P['seuil'] for x in ep): continue
        rob[cle]=co
    F=P['moins35_filtre']
    if 'total_moins_3.5' in prises and c['hM']<=F['dom_marque_max']+1e-9:
        v=[round(float(H.a[x].mean()),2) for x in (ib,ip) if len(x)]+[round((p['ext_marque']+p['dom_encaisse'])/2,2)]
        if max(v)<=F['ext_attendus_max']+1e-9: rob['total_moins_3.5']=prises['total_moins_3.5']
    if 'total_plus_1.5' in prises: rob['total_plus_1.5']=prises['total_plus_1.5']; rob.pop('plus15',None)
    for k,co in rob.items(): out.append(('Robustes',i,k,co,bool(G[k](h,a) if k in G else M.gagne(k,h,a))))
    if i%9000<nb: print(i,m['jour'],len(out),round(time.time()-t),flush=True)
pickle.dump(out,open(os.path.join(DONNEES,f'p_cr{part}.pkl'),'wb')); print('fini',len(out),round(time.time()-t))
