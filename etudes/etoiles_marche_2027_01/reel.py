import io,contextlib,sys,os
sys.path.insert(0,'/home/claude/etude');os.chdir('/home/claude/patzaza81/archetype-foot')
src=open('/tmp/t.py').read().split("import random")[0]
exec(src)
from moteur_opportunites import regle as OR
Z=OR.charger();CHM=OR.championnats(A)
def W(k,n): return f"{k}/{n} {100*k/max(1,n):.1f}%"
for x in L:
    a=A[x['mid']];f,_=OR.mesures(a,CHM,Z);x['f']=f
    if f is None: x['ev']=None;continue
    x['nb']={s['marche']:sum(OR.rempli({'conditions':[k]},f) for k in s['conditions']) for s in Z['scenarios']}
    x['notes']={k:OR.chance(Z,k,f) for k in Z['chances']['marches']};x['ev']=OR.evaluer(a,CHM,Z)
import pickle;pickle.dump([{k:v for k,v in x.items() if k!='c'} for x in L],open('/home/claude/etude/reel.pkl','wb'))
if __name__=='__main__':
    E=[x for x in L if x['cote']>=1.255]
    print('vrais paris',T(L),'| cote>=1.26',T(E),'| mesurables',T([x for x in E if x['f']]))
    c=[x for x in E if x['f'] and x['m'] in x['nb'] and 1.255<=x['cote']<1.355]
    for n in(3,2,1,0): print('meme marche, conditions',n,T([x for x in c if x['nb'][x['m']]==n]))
    print('meme marche 2+ et note>=72',T([x for x in c if x['nb'][x['m']]>=2 and OR.note(x['notes'][x['m']])>=72]),'| autres meme marche',T([x for x in c if not(x['nb'][x['m']]>=2 and OR.note(x['notes'][x['m']])>=72)]))
    print('match retenu resserre',T([x for x in E if x['ev'] and x['ev']['pari']]),'| leger',T([x for x in E if x['ev'] and x['ev']['leger']]),'| aucun',T([x for x in E if x['ev'] and not x['ev']['pari'] and not x['ev']['leger']]))
    from collections import Counter;print(Counter(x['m'] for x in E))
