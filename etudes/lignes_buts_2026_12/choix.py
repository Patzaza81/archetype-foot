import pickle,numpy as np,math,collections,sys,os
sys.path.insert(0,'/home/claude/archetype-foot'); os.chdir('/home/claude/archetype-foot')
F=pickle.load(open('/tmp/b2/F.pkl','rb')); Mo=pickle.load(open('/tmp/b2/model.pkl','rb'))
lh,la=Mo['lh'],Mo['la']
fav={d['mid']:d['side'] for d in pickle.load(open('/tmp/scen/D.pkl','rb'))}
import verif_pronostic as V
etat={}
for r in V.lire_journal(V.JOURNAL_SELECTIONS):
    if r['selection']=='categories': etat[r['match_id']]=r
cat={}
for mid,r in etat.items():
    for p in r['paris']:
        if p['marche'] in('1N&total_plus_1.5','1N&total_moins_4.5','N2&total_plus_1.5','N2&total_moins_4.5','1N&total_moins_3.5','N2&total_moins_3.5'):
            cat[mid]='dom' if p['marche'].startswith('1N') else 'ext'
def pois(l,k): return math.exp(-l)*l**k/math.factorial(k)
LIG={'+1,5':('1.5','plus',lambda t:t>=2),'−3,5':('3.5','moins',lambda t:t<=3),'−4,5':('4.5','moins',lambda t:t<=4)}
def per(j): return 'P1' if j<='2026-11-07' else 'P2' if j<='2026-11-28' else 'P3'
rows=[]
for i,o in enumerate(F):
    if o['h'] is None: continue
    for src,side in (('moteur',fav.get(o['mid'])),('Catégories',cat.get(o['mid']))):
        if not side: continue
        dc='1N' if side=='dom' else 'N2'
        G=[(a,b,pois(lh[i],a)*pois(la[i],b)) for a in range(11) for b in range(11)]
        okdc=lambda a,b:(a>=b) if side=='dom' else (b>=a)
        opts={}
        for k,(L,s,f) in LIG.items():
            c=(o['cotes'].get(f'dc_total_{L}') or {}).get(f'{dc}|{s}')
            if c and c>=1.26:
                pm=sum(p for a,b,p in G if okdc(a,b) and f(a+b))
                opts[k]=(pm,c,okdc(o['h'],o['a']) and f(o['h']+o['a']))
        if opts: rows.append((src,per(o['jour']),opts,lh[i]+la[i]))
for src in ('moteur','Catégories'):
    print('==',src)
    for nom,ch in [('toujours +1,5',lambda d:d.get('+1,5')),('toujours −3,5',lambda d:d.get('−3,5')),('toujours −4,5',lambda d:d.get('−4,5')),
                   ('ligne la plus sûre selon les buts des équipes',lambda d:max(d.values()))]:
        a=collections.defaultdict(lambda:[0,0,0.0])
        for s,p,d,_ in rows:
            if s!=src or len(d)<3: continue          # mêmes matchs pour toutes les règles
            x=ch(d)
            if not x: continue
            for q in (p,'tout'): v=a[q]; v[0]+=1; v[1]+=x[2]; v[2]+=x[1]
        print(f'{nom:46}',' | '.join(f'{q} {v[1]}/{v[0]} {v[1]/v[0]:.0%} cote {v[2]/v[0]:.2f}' for q,v in sorted(a.items())))
    # quelle ligne a été choisie, et sa réussite
    c=collections.Counter(); w=collections.Counter()
    for s,p,d,_ in rows:
        if s!=src or len(d)<3: continue
        k=max(d,key=lambda k:d[k][0]); c[k]+=1; w[k]+=d[k][2]
    print('   choix :',{k:f'{w[k]}/{c[k]}' for k in c})
print('\n== réussite par buts attendus (modèle des équipes), favori des moteurs + Catégories')
B=[(0,2.2),(2.2,2.5),(2.5,2.8),(2.8,3.1),(3.1,9)]
for lo,hi in B:
    s=f'buts attendus {lo:.1f}-{hi:.1f} :'
    for k in LIG:
        a=collections.defaultdict(lambda:[0,0])
        for src,p,d,lam in rows:
            if lo<=lam<hi and k in d: v=a[p]; v[0]+=1; v[1]+=d[k][2]
        tot=[sum(a[p][0] for p in a),sum(a[p][1] for p in a)]
        s+=f"  {k} {tot[1]}/{tot[0]} {tot[1]/max(tot[0],1):.0%} ["+' '.join(f"{p} {a[p][1]/a[p][0]:.0%}" for p in ('P1','P2','P3') if a[p][0])+"]"
    print(s)
