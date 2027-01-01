import sys,json,copy;sys.path[:0]=[__import__('os').getcwd(),__import__('os').path.dirname(__file__)]
from distributeur import regle as R, suivi as S
from moteur_moteurs import marches as MK, regle as RM, sources as SRC
from pat_selection.suivi import charger_archive
P0=R.charger(R.RACINE/'tests'/'fixtures'/'distributeur_2026_12_30.json');A={str(x.get('match_id')):x for x in charger_archive().values()};sc=RM.scores();tous=SRC.tous()
CAT,ROB='Analyse Verdict – onglet Catégories','Pat sélection – Robustes'
N=[(CAT,'total_plus_1.5'),(ROB,'total_moins_3.5'),(ROB,'1N&total_moins_4.5'),('Sigma','N2&total_moins_4.5'),('Élites','1b'),('Élites','1'),('Sigma','N2'),('Selector','ext_plus_0.5'),('Sigma','dom_moins_2.5'),('Selector','total_moins_4.5'),('Sigma','dom_plus_0.5')]
def conf(L):
    P=copy.deepcopy(P0);P['specialistes']=[dict(source=s,marche='1',cote_min=1,cote_max_exclue=1.26) if m=='1b' else dict(source=s,marche=m) for s,m in L];return P
par={}
for p in tous:par.setdefault(str(p['match_id']),[]).append(p)
def joue(P,a,b,maj=True,tq=()):
    C=R.candidats(tous,P);out={}
    for k,L in C.items():
        x=A.get(k)
        if not x or k not in sc or not a<=x['date']<=b:continue
        c=None
        for z in L:
            v=R.au_lieu(x,z['marche'])
            ok=R.soutenu(v,P) if maj and (z['source'],z['marche']) not in tq else all(v[q]['joues']>=4 for q in('dom','ext'))
            if ok:c=z;break
        if c:out[k]=(bool(MK.gagne(c['marche'],*sc[k])),c['cote'],c['source'],c['marche'],x['date'])
    return out
def T(D):
    L=list(D.values() if isinstance(D,dict) else D);n=len(L);g=sum(x[0] for x in L);return '%d/%d %.1f%% cote %.2f seuil %.1f rend %+.1f  %.1f/j'%(g,n,100*g/n,sum(x[1] for x in L)/n,100*sum(1/x[1] for x in L)/n,100*(sum(x[1] for x in L if x[0])/n-1),n/len({x[4] for x in L})) if n else '-'
if __name__=='__main__':
    for a,b in(('2026-11-25','2026-12-11'),('2026-12-12','2026-12-31'),('2026-12-12','2026-12-21'),('2026-12-22','2026-12-31'),('2026-11-25','2026-12-31')):
        print('##',a,b);print(' actuelle      ',T(joue(P0,a,b)))
        print(' nouvelle      ',T(joue(conf(N),a,b)));print(' nouv sans maj ',T(joue(conf(N),a,b,False)));print(' nouv CAT+ROB tel quel',T(joue(conf(N),a,b,True,set(N[:3]))))
        D=joue(conf(N),a,b,True,set(N[:3]));O=joue(P0,a,b);print(' actuelle hors nouvelle',T([v for k,v in O.items() if k not in D]))
    D=joue(conf(N),'2026-12-12','2026-12-31',True,set(N[:3]))
    for s,m in dict.fromkeys((v[2],v[3]) for v in D.values()):print('   ',s,m,T([v for v in D.values() if (v[2],v[3])==(s,m)]))
