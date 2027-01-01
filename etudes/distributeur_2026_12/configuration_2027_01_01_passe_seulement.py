import sys;sys.path[:0]=[__import__('os').getcwd(),__import__('os').path.dirname(__file__)];from configuration_2027_01_01 import *
# honnete : chaque jour, l'ordre des specialistes vient des seuls paris termines avant ce jour
MOT={'Sigma','Selector','Élites',ROB};BON=lambda s,m:s in MOT or (s,m)==(CAT,'total_plus_1.5')
jours=sorted({A[k]['date'] for k in par if k in A and k in sc})
for seuil,nm in((.75,1),(.77,1),(.77,10),(.80,1)):
    out={}
    for j in jours:
        if not '2026-12-16'<=j<='2026-12-31':continue
        B=R.bilans(tous,sc,j+'T00:00:00Z')
        L=sorted([(b[0]/b[1],b[1],k) for k,b in B.items() if BON(*k) and b[1]>=nm and b[0]/b[1]>=seuil and not R.exclu(k[1],P0)],reverse=True)
        out.update(joue(conf([x[2] for x in L]),j,j))
    print('choix avec le passe seulement',seuil,nm,T(out))
print('actuelle meme periode',T(joue(P0,'2026-12-16','2026-12-31')));print('nouvelle meme periode',T(joue(conf(N),'2026-12-16','2026-12-31')))
# ce week-end
from datetime import datetime,timezone
now=datetime.now(timezone.utc)
for nom,P in(('actuelle',P0),('nouvelle',conf(N))):
    C=R.candidats(tous,P);n={}
    for k,L in C.items():
        x=A.get(k)
        if x and SRC._t(x.get('coup_d_envoi_utc')) and SRC._t(x['coup_d_envoi_utc'])>now and not x.get('absent_de_la_collecte') and (c:=R.choisir(x,L,P)):n.setdefault(x['date'],[]).append((c['source'][:12],c['marche']))
    print(nom,{j:len(v) for j,v in n.items()})
    if nom=='nouvelle':
        from collections import Counter;print(Counter(z for v in n.values() for z in v))
