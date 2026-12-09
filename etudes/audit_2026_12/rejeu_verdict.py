import os; ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.join(ICI, '..', '..'); DONNEES = os.environ.get('AUDIT_DONNEES', os.path.join(ICI, 'donnees'))
"""Analyse Verdict rejouée avec SA PROPRE fonction de jugement (verif_pronostic.constat, règles par marché comprises) sur les 20 saisons.
Seules adaptations : la moyenne du championnat est calculée sur les matchs déjà joués de la saison (le flux en direct ne contient que le passé),
le modèle xG estimé est celui d'ARCHETYPE (appris sur son flux). Tous les marchés à cote 1,26-1,60 sont jugés ; on garde verdict et force."""
import sys, pickle, bisect, time, json, numpy as np
from multiprocessing import Pool
sys.path.insert(0,RACINE)
import verif_pronostic as V, verif_regles as VR
MO=V.modele_xg(); V.modele_xg=lambda:MO
_R=VR.charger(); VR.charger=lambda chemin=None:_R
M=None; CH=None
def init():
    global M,CH
    M=pickle.load(open(os.path.join(DONNEES, 'base.pkl'),'rb'))
    CH={}
    for m in M: CH.setdefault((m['competition'],m['saison']),[]).append((m['jour'],m['h'],m['a']))
    for k in CH: CH[k].sort()
def moyenne(comp,saison):
    div,jour=comp.split('#'); L=CH.get((div,saison),[]); i=bisect.bisect_left(L,(jour,))
    P=L[:i]
    if not P: return {"buts":None,"buts_dom":None,"buts_ext":None,"avantage_dom":0.0,"n":0,"xg":None,"n_xg":0,"xg_est":False}
    bd=np.mean([p[1] for p in P]); be=np.mean([p[2] for p in P]); b=(bd+be)/2
    xg=V.xg_estime(b,"cree")
    return {"buts":b,"buts_dom":bd,"buts_ext":be,"avantage_dom":bd-be,"n":2*len(P),"xg":xg,"n_xg":0,"xg_est":xg is not None}
V.moyenne_championnat=moyenne
CFG=V.config()
def tache(rng):
    out=[]
    for i in range(*rng):
        m=M[i]
        x={'date':m['jour'],'domicile':m['domicile'],'exterieur':m['exterieur'],'competition':f"{m['competition']}#{m['jour']}",
           'assemblage':{'equipe_dom':{'matchs':m['dom_matchs']},'equipe_ext':{'matchs':m['ext_matchs']},'saison_football_data':m['saison']}}
        for mk,c in V.cotes_betpawa(m['cotes']).items():
            if not (1.26<=c<=1.60): continue
            r=V.constat(x,mk,c,CFG)
            if r['verdict'] in ('TIENT','TIENT AVEC RÉSERVE','NE TIENT PAS'):
                out.append((i,mk,c,r['verdict'],round(r['force'],4),bool(V.TABLE[min(m['h'],V.CAP),min(m['a'],V.CAP),V.IDX[mk]])))
    return out
if __name__=='__main__':
    init(); n=len(M); pas=2000
    t=time.time()
    with Pool(4,initializer=init) as p:
        R=[]
        for k,r in enumerate(p.imap_unordered(tache,[(s,min(s+pas,n)) for s in range(0,n,pas)])):
            R+=r
            if k%10==0: print(k*pas,len(R),round(time.time()-t),flush=True)
    pickle.dump(R,open(os.path.join(DONNEES, 'p_verdict.pkl'),'wb')); print(len(R))
