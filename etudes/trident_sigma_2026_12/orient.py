import pickle,numpy as np,collections,math,itertools
exec(open('/tmp/comp/conv.py').read())
rows=[r for r in pickle.load(open('/tmp/scen/rows2.pkl','rb'))]
RESF={'fav gagne':ens(lambda h,a:h>a),'fav ou nul':ens(lambda h,a:h>=a),'pas de nul':ens(lambda h,a:h!=a)}
def mir(S): return frozenset(G.index((a,h)) for k in S for (h,a) in [G[k]])
def sigs(S):
    out=[]
    c=[k for k,v in RESF.items() if S<=v]
    if c: out.append(min(c,key=lambda k:len(RESF[k])))
    for l in (1.5,2.5,3.5,4.5):
        if S<=ens(lambda h,a,l=l:h+a<l): out.append(f'moins de {l} buts'); break
    for l in (2.5,1.5,0.5):
        if S<=ens(lambda h,a,l=l:h+a>l): out.append(f'plus de {l} buts'); break
    for l in (1.5,0.5):
        if S<=ens(lambda h,a,l=l:h>l): out.append(f'fav marque plus de {l}'); break
    for l in (0.5,1.5,2.5):
        if S<=ens(lambda h,a,l=l:a<l): out.append(f'adv marque moins de {l}'); break
    for l in (1.5,0.5):
        if S<=ens(lambda h,a,l=l:a>l): out.append(f'adv marque plus de {l}'); break
    for l in (0.5,1.5,2.5):
        if S<=ens(lambda h,a,l=l:h<l): out.append(f'fav marque moins de {l}'); break
    return out
D=[]
for r in rows:
    picks=[]
    if r.get('sig'): g,i=r['sig'][0].split('|',1); picks.append(('Sigma',ens(pred(g,i))))
    if r['tri']: picks.append(('Trident',ens(lambda h,a,m=r['tri'][0]:TR.gagne(m,h,a))))
    side=None
    for _,S in picks:
        if S<=RESF['fav ou nul']: side='dom'
        elif S<=mir(RESF['fav ou nul']): side='ext'
    if not side: continue
    O=(lambda S:S) if side=='dom' else mir
    s=set()
    for e,S in picks:
        for x in sigs(O(S)): s.add(x)
    s.add('deux moteurs' if len(picks)==2 else 'un moteur')
    m=r['mes']; f,a_=('h','a') if side=='dom' else ('a','h')
    feat={}
    for k in ('GF','GA','V','N','D','CS','O25','PPG','DIFF','n'):
        feat['fav_'+k]=m.get(f'{f}_{k}'); feat['adv_'+k]=m.get(f'{a_}_{k}')
    feat['fav_saison_DIFF']=m['td_DIFF'] if side=='dom' else m['te_DIFF']; feat['adv_saison_DIFF']=m['te_DIFF'] if side=='dom' else m['td_DIFF']
    feat['attaque_fav_vs_def_adv']=(feat['fav_GF'] or 0)+(feat['adv_GA'] or 0); feat['attaque_adv_vs_def_fav']=(feat['adv_GF'] or 0)+(feat['fav_GA'] or 0)
    feat['ecart_pts_fav']=m['ecart_pts'] if side=='dom' else -m['ecart_pts']
    for k in ('total_croise','ch_buts','ch_vdom','somme_encaisses','f5d_PPG'): feat[k]=m.get(k)
    of={}
    for l,c in r['of']:
        if c<1.26: continue
        g,i=l.split('|',1); S=O(ens(pred(g,i)))
        if S not in of or c>of[S][1]: of[S]=(l,c)
    sc=None if r['h'] is None else (G.index((min(r['h'],7),min(r['a'],7))) if side=='dom' else G.index((min(r['a'],7),min(r['h'],7))))
    D.append(dict(mid=r['mid'],jour=r['jour'],dom=r['dom'],ext=r['ext'],heure=r['heure'],comp=r['comp'],side=side,sig=sorted(s),feat=feat,of=of,k=sc,
                  picks=[(e,(r['sig'] if e=='Sigma' else r['tri'])) for e,_ in picks]))
pickle.dump(D,open('/tmp/scen/D.pkl','wb'))
print(len(D),sum(d['k'] is not None for d in D)); print(collections.Counter(x for d in D for x in d['sig']).most_common())
