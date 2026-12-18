import sys,os,json,collections
sys.path.insert(0,'/home/claude/archetype-foot'); os.chdir('/home/claude/archetype-foot')
from pathlib import Path
import archive_donnees_test as ADT, p1_page_donnees as P
from moteur_sigma import regle as SR, suivi as SS
from moteur_trident import regle as TR
from pat_selection import suivi as PS
G=[(h,a) for h in range(8) for a in range(8)]
def base(g,i):
    if g=='btts': return (lambda h,a:h>0 and a>0) if i=='Oui' else (lambda h,a:not(h>0 and a>0))
    if g in('1x2_btts','dc_btts'):
        r,b=i.split('|'); f=SR.predicat('1x2' if g=='1x2_btts' else 'double_chance',r); q=base('btts',b); return lambda h,a:f(h,a) and q(h,a)
    if g.startswith('1x2_total_'):
        r,o=i.split('|'); f=SR.predicat('1x2',r); q=SR.predicat('over_under_'+g[10:],o); return lambda h,a:f(h,a) and q(h,a)
    return SR.predicat(g,i)
def pred(g,i):
    try: return base(g,i)
    except Exception: return None
SKIP={'score_exact','nombre_exact_buts','pair_impair'}
def offres(x):
    out=[]
    for g,d in (x.get('cotes_betpawa') or {}).items():
        if g in SKIP or not isinstance(d,dict): continue
        for i,c in d.items():
            f=pred(g,i)
            if f and c: out.append((g,i,float(c),frozenset(k for k,(h,a) in enumerate(G) if f(h,a))))
    return out
def ens(f): return frozenset(k for k,(h,a) in enumerate(G) if f(h,a))
LIB={}
def lib(g,i):
    return f'{g}|{i}'
def charge():
    arch=ADT.lire_archive(ADT.DOSSIER,None,None)
    Pm=TR.charger(); champ,passe=TR.Championnats(arch,Pm['championnat_min_matchs']),TR.signaux_passes(arch,Pm)
    return arch,Pm,champ,passe
def options(x,A,B,ca,cb):
    """A,B : ensembles de scores gagnants Sigma / Trident."""
    I,U=A&B,A|B
    of=[o for o in offres(x) if o[2]>=1.26]
    r={}
    c=[o for o in of if I<=o[3]];  r['les deux justes']=max(c,key=lambda o:o[2]) if c and I else None
    c=[o for o in of if U<=o[3]];  r['un des deux juste']=max(c,key=lambda o:o[2]) if c else None
    return r
import verif_pronostic as V
def paires():
    arch,Pm,champ,passe=charge(); SC=P.scores('data/archive_test')
    sig={mid:l['fiche'] for mid,l in SS.derniers_pronostics(SS._lire(Path('data/sigma/journal.jsonl'))).items() if l['fiche'].get('statut')=='retenu'}
    etat={}
    for r in V.lire_journal(V.JOURNAL_SELECTIONS):
        if r['selection']=='categories': etat[r['match_id']]=r
    E={}
    for mid,x in arch.items():
        d={}
        if mid in sig: g,i=sig[mid]['marche'].split('|',1); d['Sigma']=[(sig[mid]['marche'],ens(pred(g,i)),sig[mid]['cote'],sig[mid]['jour'])]
        if mid in etat and etat[mid]['paris']: d['Catégories']=[(p['marche'],ens(lambda h,a,n=p['marche']:V.CATALOGUE[n](h,a)),p['cote'],etat[mid]['date']) for p in etat[mid]['paris']]
        if len(d)>=1 and str(x.get('date'))>='2026-11-29':
            e=TR.evaluer(x,champ,passe,Pm)
            if e and e['pari']: t=e['pari']; d['Trident']=[(t['marche'],ens(lambda h,a,m=t['marche']:TR.gagne(m,h,a)),t['cote'],x['date'],t['palier'])]
        if len(d)>=2: E[mid]=(x,d)
    return E,SC
def elargi(x,A,B,ca,cb):
    I=A&B
    if not I: return None
    c=[o for o in offres(x) if I<=o[3] and o[2]>max(ca,cb)]
    return min(c,key=lambda o:o[2]) if c else None
import math, numpy as np
GH=np.array([h for h,a in G]); GA=np.array([a for h,a in G])
def _pois(l,k): return np.exp(-l)*l**k/np.array([math.factorial(int(i)) for i in k])
LAM=np.arange(0.15,3.6,0.05)
def grille(x):
    cb=x.get('cotes_betpawa') or {}
    o=cb.get('1x2') or {}; u=cb.get('over_under_2.5') or {}
    if not all(k in o for k in '1N2') or not all(k in u for k in ('plus','moins')): return None
    s=1/o['1']+1/o['N']+1/o['2']; p1,p2=1/o['1']/s,1/o['2']/s
    t=1/u['plus']+1/u['moins']; po=1/u['plus']/t
    best=None
    for lh in LAM:
        for la in LAM:
            q=_pois(lh,GH)*_pois(la,GA); q=q/q.sum()
            e=(q[GH>GA].sum()-p1)**2+(q[GH<GA].sum()-p2)**2+(q[GH+GA>2].sum()-po)**2
            if best is None or e<best[0]: best=(e,q)
    return best[1]
def ajuste(q,A,B,pA,pB):
    a=np.array([k in A for k in range(len(G))]); b=np.array([k in B for k in range(len(G))])
    q=q.copy()
    for _ in range(50):
        for m,p in ((a,pA),(b,pB)):
            s=q[m].sum()
            if 0<s<1: q[m]*=p/s; q[~m]*=(1-p)/(1-s)
    return q
def prob(q,S): return float(sum(q[k] for k in S))
