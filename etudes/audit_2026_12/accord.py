import os; ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.join(ICI, '..', '..'); DONNEES = os.environ.get('AUDIT_DONNEES', os.path.join(ICI, 'donnees'))
import sys,pickle,numpy as np,pandas as pd
sys.path.insert(0,RACINE)
import moteur_sigma.regle as SR, moteur_elites.suivi as ES, verif_pronostic as V
G=[(h,a) for h in range(6) for a in range(6)]
def sig(f): return sum(1<<k for k,(h,a) in enumerate(G) if f(h,a))
cache={}
def s_sigma(mk):
    if mk not in cache: k,s=mk.split('|',1); cache[mk]=sig(SR.predicat(k,s))
    return cache[mk]
def s_el(mk):
    if ('E',mk) not in cache: cache[('E',mk)]=sig(ES.MARCHES[mk]['gagne'])
    return cache[('E',mk)]
def s_vd(mk):
    if ('V',mk) not in cache: cache[('V',mk)]=sig(lambda h,a:bool(V.TABLE[min(h,V.CAP),min(a,V.CAP),V.IDX[mk]]))
    return cache[('V',mk)]
M=pickle.load(open(os.path.join(DONNEES, 'base.pkl'),'rb')); J=np.array([m['jour'] for m in M])
ES_=pickle.load(open(os.path.join(DONNEES, 'p_es.pkl'),'rb'))
rows=[(m,i,mk,c,g,s_sigma(mk) if m=='Sigma' else s_el(mk)) for m,i,mk,c,g in ES_ if c and c>=1.26]
vd=pd.DataFrame(pickle.load(open(os.path.join(DONNEES, 'p_verdict.pkl'),'rb')),columns=['i','marche','cote','verdict','force','gagne'])
vd=vd[vd.verdict=='TIENT']
vd['s']=vd.marche.map(s_vd)
D=pd.DataFrame(rows,columns=['moteur','i','marche','cote','gagne','s'])
D=pd.concat([D,pd.DataFrame({'moteur':'Verdict','i':vd.i,'marche':vd.marche,'cote':vd.cote,'gagne':vd.gagne,'s':vd.s})],ignore_index=True)
D['jour']=J[D.i.values]
# moteurs d'accord sur le MÊME pari (même match, mêmes scores gagnants)
k=D.groupby(['i','s']).moteur.agg(lambda x:'+'.join(sorted(set(x)))); D['accord']=D.set_index(['i','s']).index.map(k)
# implication : un autre moteur a un pari PLUS strict (inclus) sur le même match -> notre pari couvre le sien
D['per']=np.where(D.jour<'2020-07-01','2005-20','2020-25')
pickle.dump(D,open(os.path.join(DONNEES, 'accord.pkl'),'wb'))
u=D.drop_duplicates(['i','s'])
print(u.groupby(['accord','per']).agg(n=('gagne','size'),r=('gagne','mean'),cote=('cote','mean')).round(3).unstack('per').to_string())
