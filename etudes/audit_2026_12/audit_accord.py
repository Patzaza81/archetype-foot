import os; ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.join(ICI, '..', '..'); DONNEES = os.environ.get('AUDIT_DONNEES', os.path.join(ICI, 'donnees'))
import pickle, numpy as np, pandas as pd, math
D=pd.read_pickle(os.path.join(DONNEES, 'accord.pkl')); D=D[D.cote>=1.26]
M=pickle.load(open(os.path.join(DONNEES, 'base.pkl'),'rb'))
# 1) doublons de matchs dans la base
B=pd.DataFrame([(m['jour'],m['competition'],m['domicile'],m['exterieur'],m['h'],m['a']) for m in M],columns=['jour','div','dom','ext','h','a'])
print('matchs base', len(B), '| doublons (jour, équipes)', B.duplicated(['jour','dom','ext']).sum(), '| (jour, équipe dom) répétée', B.duplicated(['jour','dom']).sum())
D['div']=B['div'].values[D.i.values]
# 2) candidats du Ticket Accord : paris d'Élites ou de Sigma ; Verdict TIENT sur la même signature = départage
src=D[D.moteur.isin(['Sigma','Élites'])]
V=set(map(tuple,D[D.moteur=='Verdict'][['i','s']].values))
g=src.groupby(['i','s']).agg(srcs=('moteur',lambda x:frozenset(x)),cote=('cote','min'),gagne=('gagne','first'),jour=('jour','first'),marche=('marche','first')).reset_index()
g['n']=g.srcs.map(len); g['el']=g.srcs.map(lambda s:'Élites' in s); g['v']=[(i,s) in V for i,s in zip(g.i,g.s)]
g=g.sort_values(['i','n','el','v','cote'],ascending=[True,False,False,False,True])
P=g.drop_duplicates('i').copy()                       # UN pari par match
print('paris candidats', len(g), '-> un par match', len(P), '| matchs uniques', P.i.nunique())
P['niv']=np.where((P.n==2)&P.v,'3 moteurs',np.where(P.n==2,'Sigma+Élites',np.where(P.v,'1 moteur + Verdict','1 moteur')))
# 3) ticket du jour : même ordre que la production, jusqu'à la cote 5 ; pas de ticket sous 5
P=P.sort_values(['jour','n','el','v','cote'],ascending=[True,False,False,False,True])
T=[]
for j,x in P.groupby('jour',sort=True):
    tot=1; legs=[]
    for r in x.itertuples():
        legs.append(r); tot*=r.cote
        if tot>=5: break
    if tot>=5: T.append((j,len(legs),tot,all(l.gagne for l in legs),[l.Index for l in legs]))
T=pd.DataFrame(T,columns=['jour','jambes','cote','gagne','idx'])
J=P.loc[[k for l in T.idx for k in l]]
def wil(k,n,z=1.96):
    p=k/n; return (p+z*z/(2*n)-z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)))/(1+z*z/n)
def boot(x,jours,B=2000,seed=0):   # intervalle 95 % en tirant des JOURS entiers (paris d'un même jour non indépendants)
    rng=np.random.default_rng(seed); u=pd.Series(x.values).groupby(jours.values).agg(['sum','size']); s,n=u['sum'].values,u['size'].values
    r=[s[k].sum()/n[k].sum() for k in (rng.integers(0,len(s),len(s)) for _ in range(B))]; return np.percentile(r,[2.5,97.5])
per=lambda j: np.where(j<'2016-07-01','A 2005-16 (propre)',np.where(j<'2021-07-01','B 2016-21 (propre)','C 2021-25 (Sigma/Élites réglés dessus)'))
J['per']=per(J.jour); T['per']=per(T.jour); P['per']=per(P.jour)
print('\n=== Jambes du Ticket Accord (1 pari par match, jours avec ticket ≥ 5) ===')
for p,x in J.groupby('per'):
    lo,hi=boot(x.gagne,x.jour); print(f'{p}: {x.gagne.mean()*100:.1f}% sur {len(x)} paris ({x.i.nunique()} matchs, {x.jour.nunique()} jours) | Wilson {wil(x.gagne.sum(),len(x))*100:.1f}% | IC95 par jours {lo*100:.1f}-{hi*100:.1f}% | cote moy {x.cote.mean():.2f}')
print('\npar niveau, période propre 2005-2021 :')
x=J[J.per<'C']
for nv,y in x.groupby('niv'): print(f'  {nv:20s} {y.gagne.mean()*100:.1f}% ({len(y)})  cote {y.cote.mean():.2f}')
print('\npar saison (jambes) :', ' '.join(f"{s}:{y.gagne.mean()*100:.0f}" for s,y in J.groupby(J.jour.str[:4])))
print('\n=== Tickets entiers (tous les paris gagnés) ===')
for p,x in T.groupby('per'): print(f'{p}: {x.gagne.mean()*100:.1f}% sur {len(x)} tickets | {x.jambes.mean():.1f} jambes, cote {x.cote.mean():.2f}')
pickle.dump((P,J,T),open(os.path.join(DONNEES, 'audit_accord.pkl'),'wb'))
