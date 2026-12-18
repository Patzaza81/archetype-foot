import pickle,collections
exec(open('/tmp/scen/noms.py').read())
D=pickle.load(open('/tmp/scen/D.pkl','rb'))
INV={v:k for k,v in NOMS.items()}
def cote(d,n):
    t=INV[n]; return d['of'].get(t)
def scen(d):
    s=set(d['sig']); f=d['feat']; out=[]
    plus=any(x.startswith('plus de') for x in s); res='fav ou nul' in s or 'fav gagne' in s
    if res and plus and (f['fav_GF'] or 0)>=2.0:
        out.append(('A',['favori plus de 1.5 buts','favori ou nul + plus de 1.5 buts','favori gagne']))
    if 'adv marque moins de 2.5' in s and f['attaque_adv_vs_def_fav']<=2.262:
        out.append(('B',['favori ou nul + moins de 4.5 buts']))
    if 'plus de 0.5 buts' in s and f['attaque_fav_vs_def_adv']>=3.01:
        out.append(('C',['favori plus de 1.5 buts']))
    return out
# contrôle sur les matchs joués
agg=collections.defaultdict(lambda:collections.defaultdict(lambda:[0,0]))
for d in D:
    if d['k'] is None: continue
    p='P1' if d['jour']<='2026-11-07' else 'P2' if d['jour']<='2026-11-28' else 'P3'
    for sc,ms in scen(d):
        for n in ms:
            c=cote(d,n)
            if c: a=agg[(sc,n)][p]; a[0]+=1; a[1]+=d['k'] in INV[n]
for k in sorted(agg): print(k,{p:f'{v[1]}/{v[0]}' for p,v in sorted(agg[k].items())})
print('---')
for d in sorted([d for d in D if d['k'] is None],key=lambda d:(d['jour'],d['heure'] or '')):
    sc=scen(d)
    if not sc: continue
    fav=d['dom'] if d['side']=='dom' else d['ext']
    opts=[]
    for s,ms in sc:
        for n in ms:
            c=cote(d,n)
            if c: opts.append((s,n,c[1]))
    if opts: print(d['jour'],d['heure'],d['dom'],'–',d['ext'],'| fav',fav,'|',opts,'|',[(e,p[0]) for e,p in d['picks']], round(d['feat']['fav_GF'],2))
