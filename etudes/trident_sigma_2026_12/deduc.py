import pickle,numpy as np,collections,math
exec(open('/tmp/comp/conv.py').read())
rows=[r for r in pickle.load(open('/tmp/scen/rows2.pkl','rb')) if r['h'] is not None]
def per(j): return 'P1' if j<='2026-11-07' else 'P2' if j<='2026-11-28' else 'P3'
agg=collections.defaultdict(lambda:collections.defaultdict(lambda:[0,0,0.0]))
for r in rows:
    s=r['signaux']; res=[x.split()[-1] for x in s if 'résultat' in x]; plus=[float(x.split()[-1]) for x in s if x.split(':')[1].startswith('plus de')]
    side=[ 'dom' if x in('1N','1') else 'ext' for x in res if x in('1N','N2','1','2')]
    if not side or not plus: continue
    sd=side[0]; m=r['mes']; fgf=m['h_GF'] if sd=='dom' else m['a_GF']; aga=m['a_GA'] if sd=='dom' else m['h_GA']
    of=dict(r['of'])
    w='1' if sd=='dom' else '2'; dc='1N' if sd=='dom' else 'N2'
    cibles={'victoire du favori':f'1x2|{w}','favori + plus de 1,5':f'1x2_total_1.5|{w}|plus' if False else None,
            'favori gagne + plus de 2,5':f'1x2_total_2.5|{w}|plus','DC favori + plus de 1,5':f'dc_total_1.5|{dc}|plus','DC favori + plus de 2,5':f'dc_total_2.5|{dc}|plus',
            'favori marque 2+':f"over_under_{'domicile' if sd=='dom' else 'exterieur'}_1.5|plus",'favori handicap -0,5':f"handicap_-0.5|{'domicile' if sd=='dom' else 'exterieur'}"}
    for crit,ok in [('tous',True),('favori marque ≥ 2 en moyenne',fgf>=2.0),('favori marque ≥ 1,8',fgf>=1.8),('favori marque ≥ 1,5',fgf>=1.5),('attaque favori + défense adverse ≥ 3,5',fgf+aga>=3.5)]:
        if not ok: continue
        for nom,l in cibles.items():
            if not l or l not in of or of[l]<1.26: continue
            g,i=l.split('|',1); win=pred(g,i)(r['h'],r['a'])
            a=agg[(crit,nom)][per(r['jour'])]; a[0]+=1; a[1]+=win; a[2]+=(of[l]-1) if win else -1
for k in sorted(agg):
    print(k,' | '.join(f"{p} {v[1]}/{v[0]} {v[1]/v[0]:.0%} rend {v[2]/v[0]:+.0%}" for p,v in sorted(agg[k].items())))
