import sys;sys.path[:0]=[__import__('os').getcwd(),__import__('os').path.dirname(__file__)];from configuration_2027_01_01 import *
def suite(P,excl,tq=()):
    un,deux={}, {}
    C=R.candidats(tous,P)
    jours=sorted({A[k]['date'] for k in set(par) if k in A and k in sc})
    for j in jours:
        if not '2026-11-25'<=j<='2026-12-31':continue
        B=R.bilans(tous,sc,j+'T00:00:00Z')
        for k in par:
            x=A.get(k)
            if not x or k not in sc or x['date']!=j:continue
            c=None
            for z in C.get(k) or []:
                v=R.au_lieu(x,z['marche'])
                if (R.soutenu(v,P) or ((z['source'],z['marche']) in tq and all(v[q]['joues']>=4 for q in('dom','ext')))):c=z;break
            d=None if c else R.second_choix(x,C.get(k) or [],[p for p in par[k] if p['source'] not in excl],B,P)
            if c:un[k]=(bool(MK.gagne(c['marche'],*sc[k])),c['cote'],c['source'],c['marche'],j)
            elif d:deux[k]=(bool(MK.gagne(d['marche'],*sc[k])),d['cote'],d['source'],d['marche'],j)
    return un,deux
V={s for s in {p['source'] for p in tous} if s.startswith('Analyse Verdict') and s!=CAT}
for nom,P,ex,tq in(('actuelle',P0,(),()),('nouvelle',conf(N),(),{N[0]}),('nouvelle sans Verdict',conf(N),V,{N[0]})):
    u,d=suite(P,ex,tq);print(nom);print('  liste 1',T(u));print('  liste 2',T(d));print('  total  ',T({**u,**d}))
    for a,b in(('2026-11-25','2026-12-15'),('2026-12-16','2026-12-31')):print('   ',a,'L1',T([v for v in u.values() if a<=v[4]<=b]),'| L2',T([v for v in d.values() if a<=v[4]<=b]))
print(V)
