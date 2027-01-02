import sys,pickle,os,json,math,numpy as np
sys.path[:0]=['/home/claude/patzaza81/archetype-foot','/home/claude/etude']; os.chdir('/home/claude/patzaza81/archetype-foot')
from moteur_opportunites import regle as OR
from collections import defaultdict
from bisect import bisect_left
S=OR.charger(); D='/home/claude/etude/'
print('marches notes',list(S['chances']['marches']))
SC=defaultdict(list)
for s in S['scenarios']: SC[s['marche']].append(s)
def feats(p,dm,em,jour,L):
    h=OR.equipe(dm,jour,True,S);a=OR.equipe(em,jour,False,S);n=bisect_left(L['dates'],jour) if L else 0
    if h is None or a is None or n<S['n_min_championnat']: return None
    f={**p,'lT':L['buts'][n]/n,'lX':L['nuls'][n]/n,**{f'h_{k}':v for k,v in h.items()},**{f'a_{k}':v for k,v in a.items()}}
    f.update(SM=h['vM']+a['vM'],SC=h['vC']+a['vC'],dP=h['P']-a['P'],dVP=h['vP']-a['vP'],F15=(h['v15']+a['v15'])/2,F25=(h['v25']+a['v25'])/2,F35=(h['v35']+a['v35'])/2,FX1=(h['vnl']+a['vnw'])/2,FX2=(h['vnw']+a['vnl'])/2,FH=(h['vmk']+a['vcc'])/2,FA=(a['vmk']+h['vcc'])/2)
    return f
def nb(f): return {s['marche']:sum(OR.rempli({'conditions':[k]},f) for k in s['conditions']) for s in S['scenarios']}
if __name__=='__main__':
    O=pickle.load(open(D+'paris.pkl','rb'));B=pickle.load(open(D+'base.pkl','rb'))
    CH={}
    for m in B: CH.setdefault((m['competition'],m['saison']),[]).append((m['jour'],m['h'],m['a']))
    for k,q in CH.items():
        q.sort();b,nu=[0],[0]
        for _,h,a in q: b.append(b[-1]+h+a);nu.append(nu[-1]+(h==a))
        CH[k]={'dates':[v[0] for v in q],'buts':b,'nuls':nu}
    F={}
    for o in O:
        i=o['i']
        if i in F: continue
        m=B[i]; F[i]=feats({'p1':m['p1'],'pN':m['pX'],'p2':m['p2'],'po':m['po25']},m['dom_matchs'],m['ext_matchs'],m['jour'],CH[(m['competition'],m['saison'])])
    for o in O:
        f=F[o['i']]; o['f']=f
        if f is None: continue
        o['nb']=nb(f); o['notes']={k:OR.chance(S,k,f) for k in S['chances']['marches']}
    pickle.dump(O,open(D+'paris_opp.pkl','wb')); print(len(O),sum(o['f'] is not None for o in O))
