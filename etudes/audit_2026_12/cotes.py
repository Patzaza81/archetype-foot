import os; ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.join(ICI, '..', '..'); DONNEES = os.environ.get('AUDIT_DONNEES', os.path.join(ICI, 'donnees'))
"""Cotes de type BetPawa pour n'importe quel match : probabilité (1X2 et +2,5 sans marge ; autres marchés par Poisson calé sur ces cotes),
puis le « prix BetPawa » appris sur l'archive : rapport médian (1/cote BetPawa) / probabilité, par marché, issue et tranche de probabilité."""
import sys, re, numpy as np, pickle
from scipy.stats import poisson
from scipy.spatial import cKDTree
sys.path.insert(0,RACINE)
from moteur_sigma.regle import predicat
K=np.arange(11); I,J=np.meshgrid(K,K,indexing='ij')
G=np.arange(0.15,4.01,0.025); L1,L2=np.meshgrid(G,G,indexing='ij'); L1,L2=L1.ravel(),L2.ravel()
_A=poisson.pmf(K[None,:],L1[:,None]); _B=poisson.pmf(K[None,:],L2[:,None]); _M=_A[:,:,None]*_B[:,None,:]
TREE=cKDTree(np.c_[(_M*(I>J)).sum((1,2)),(_M*(I==J)).sum((1,2)),(_M*(I+J>=3)).sum((1,2))])
def matrice(p1,pX,po25):
    _,i=TREE.query([p1,pX,po25]); return _M[i],L1[i],L2[i]
_PRED={}
def masque(mk,iss):
    k=(mk,iss)
    if k not in _PRED:
        try: f=predicat(mk,iss)
        except Exception: f=None
        _PRED[k]=None if f is None else np.vectorize(lambda h,a:bool(f(int(h),int(a))))(I,J)
    return _PRED[k]
def probas(p1,pX,p2,po25,cles):
    Mx,ld,le=matrice(p1,pX,po25); out={}
    for mk,iss in cles:
        if mk=='1x2': out[(mk,iss)]={'1':p1,'N':pX,'2':p2}[iss]; continue
        if mk=='over_under_2.5': out[(mk,iss)]=po25 if iss=='plus' else 1-po25; continue
        m=masque(mk,iss)
        if m is not None: out[(mk,iss)]=float((Mx*m).sum())
    return out,ld,le

_T=None
def _prix():
    global _T
    if _T is None:
        import json; _T={(a,b,c):v for a,b,c,v in json.load(open(os.path.join(ICI, 'prix_betpawa.json')))}   # prix BetPawa appris sur l'archive
        _T['_par_marche']={}
        import collections; acc=collections.defaultdict(list)
        for k,v in list(_T.items()):
            if isinstance(k,tuple): acc[(k[0],k[1])].append(v)
        _T['_par_marche']={k:float(np.median(v)) for k,v in acc.items()}
    return _T
CLES=None
def cles_utiles():
    T=_prix(); return sorted({(k[0],k[1]) for k in T if isinstance(k,tuple)})
def cotes_betpawa(p1,pX,p2,po25,cles=None):
    """Dictionnaire au format de l'archive : {marché: {issue: cote}}, cotes ≤ 1,01 retirées, comme BetPawa."""
    T=_prix(); cles=cles or cles_utiles()
    pr,ld,le=probas(p1,pX,p2,po25,cles); out={}
    for (mk,iss),p in pr.items():
        if p<=0.01: continue
        b=min(int(p*20),19); r=T.get((mk,iss,b))
        if r is None:
            for db in (1,-1,2,-2):
                r=T.get((mk,iss,b+db))
                if r is not None: break
        if r is None: r=T['_par_marche'].get((mk,iss))
        if r is None: continue
        c=round(1/(p*r),2)
        if c>1.01: out.setdefault(mk,{})[iss]=c
    return out,ld,le
