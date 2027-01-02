import sys,pickle,json,glob,os,numpy as np
from math import exp,factorial
sys.path.insert(0,'/home/claude/patzaza81/archetype-foot'); os.chdir('/home/claude/patzaza81/archetype-foot')
from moteur_moteurs import marches as MK, regle as RM
from distributeur import regle as R
CFG=R.charger(); D='/home/claude/etude/'
NOM={"Catégories":"Analyse Verdict – onglet Catégories","Robustes":"Pat sélection – Robustes"}
B=pickle.load(open(D+'base.pkl','rb'))
# moyenne de buts du championnat : passe seulement
G=np.arange(0,9)
F=np.array([factorial(i) for i in G],float)
def proba(mk,ld,le):
    a=np.exp(-ld)*ld**G/F; b=np.exp(-le)*le**G/F; M=np.outer(a,b); M/=M.sum()
    return float(sum(M[h,x] for h in G for x in G if MK.gagne(mk,int(h),int(x))))
from collections import defaultdict
champ=defaultdict(lambda:[0,0,0]); hist=defaultdict(list)
for m in B: hist[m['competition']].append((m['jour'],m['h'],m['a']))
import bisect
CJ={k:([x[0] for x in v],np.cumsum([0]+[x[1] for x in v]),np.cumsum([0]+[x[2] for x in v])) for k,v in hist.items()}
def moy(c,j):
    J,H,A=CJ[c]; n=bisect.bisect_left(J,j); p=max(0,n-760)
    return ((H[n]-H[p])/(n-p),(A[n]-A[p])/(n-p)) if n-p>=50 else (1.45,1.15)
def force(L,dom,j):  # marques/encaisses moyens avec retrait vers la moyenne
    return [(x['buts_marques'],x['buts_encaisses'],x['domicile']) for x in L if x['date']<j]
def pts(l): return sum(3 if a>b else a==b for a,b,_ in l)
def ligne(src,mk,cote,DM,EM,comp,j,mh,ma):
    d=force(DM,1,j); e=force(EM,0,j); dl=[x for x in d if x[2]]; el=[x for x in e if not x[2]]
    if len(dl)<4 or len(el)<4: return None
    g=lambda mf,a,b: bool(MK.gagne(mk,a,b))
    pd_=sum(g(mk,a,b) for a,b,_ in dl); pe=sum(g(mk,b,a) for a,b,_ in el)
    # tous les matchs : score vu du bon cote
    ad=sum(g(mk,a,b) for a,b,_ in d); ae=sum(g(mk,b,a) for a,b,_ in e)
    K=6
    r=lambda s,n,mu:(s+K*mu)/(n+K)
    # au lieu
    att_d=r(sum(x[0] for x in dl),len(dl),mh)/mh; def_d=r(sum(x[1] for x in dl),len(dl),ma)/ma
    att_e=r(sum(x[0] for x in el),len(el),ma)/ma; def_e=r(sum(x[1] for x in el),len(el),mh)/mh
    p1=proba(mk,mh*att_d*def_e,ma*att_e*def_d)
    # toute la saison (buts ramenes au lieu)
    def rel(l,i): 
        s=sum(x[i] for x in l); ex=sum(((mh if x[2] else ma) if i==0 else (ma if x[2] else mh)) for x in l); mu=(mh+ma)/2
        return (s+10*mu)/(ex+10*mu)
    p2=proba(mk,mh*rel(d,0)*rel(e,1),ma*rel(e,0)*rel(d,1))
    return dict(s=src,m=mk,cote=cote,j=j,td=pd_/len(dl),te=pe/len(el),nd=len(dl),ne=len(el),wd=RM.wilson(pd_,len(dl)),we=RM.wilson(pe,len(el)),
      ad=ad/len(d),ae=ae/len(e),wt=RM.wilson(pd_+pe,len(dl)+len(el)),wa=RM.wilson(ad+ae,len(d)+len(e)),p1=p1,p2=p2,ec=pts(d)/len(d)-pts(e)/len(e))
if __name__=='__main__':
    O=[];vu=set()
    for f in [D+'p_es.pkl',*sorted(glob.glob(D+'p_cr*.pkl'))]:
        for s,i,mk,c,g in pickle.load(open(f,'rb')):
            m=MK.canon(mk)
            if not m or not c: continue
            r=R.specialiste({'source':NOM.get(s,s),'marche':m,'cote':c},CFG)
            if r is None or (i,m) in vu: continue
            x=B[i]; l=ligne(s,m,c,x['dom_matchs'],x['ext_matchs'],x['competition'],x['jour'],*moy(x['competition'],x['jour']))
            if l is None: continue
            vu.add((i,m)); l.update(i=i,sai=int(x['saison']),r=r,g=bool(g),comp=x['competition']); O.append(l)
    pickle.dump(O,open(D+'paris.pkl','wb')); print(len(O))
    from collections import Counter; print(Counter((o['s'],o['m']) for o in O))
