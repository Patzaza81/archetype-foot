import pickle,numpy as np,collections
O=pickle.load(open('/tmp/buts/ds.pkl','rb'))
L=['1.5_plus','3.5_moins','4.5_moins']
def win(o,k):
    f,a=o['hf'],o['ha']; t=f+a
    return f>=a and {'1.5_plus':t>=2,'2.5_plus':t>=3,'2.5_moins':t<=2,'3.5_moins':t<=3,'4.5_moins':t<=4}[k]
def per(o): return 'P1' if o['jour']<='2026-11-07' else 'P2' if o['jour']<='2026-11-28' else 'P3'
def dispo(o): return [k for k in L if o['cotes'].get(k) and o['cotes'][k]>=1.26 and o['f'].get('p_dc_'+k)==o['f'].get('p_dc_'+k) and o['f'].get('p_dc_'+k) is not None]
regles={
 'toujours +1,5':lambda o,d:'1.5_plus' if '1.5_plus' in d else None,
 'toujours −3,5':lambda o,d:'3.5_moins' if '3.5_moins' in d else None,
 'toujours −4,5':lambda o,d:'4.5_moins' if '4.5_moins' in d else None,
 'ligne la plus probable (BetPawa)':lambda o,d:max(d,key=lambda k:o['f']['p_dc_'+k]) if d else None,
}
for sub,f in [('tous les matchs',lambda o:True),('favori désigné par un moteur',lambda o:o['src']=='moteur')]:
    print('==',sub)
    for n,R in regles.items():
        a=collections.defaultdict(lambda:[0,0,0.0,0.0])
        for o in O:
            if not f(o): continue
            d=[k for k in dispo(o)]
            if len(d)<3: continue      # mêmes matchs pour toutes les règles : les trois lignes cotées 1,26 ou plus
            k=R(o,d)
            if not k: continue
            w=win(o,k); c=o['cotes'][k]; x=a[per(o)]; x[0]+=1;x[1]+=w;x[2]+=c;x[3]+=(c-1) if w else -1
        print(f'{n:35}',' | '.join(f'{p} {v[1]}/{v[0]} {v[1]/v[0]:.0%} cote {v[2]/v[0]:.2f} rend {v[3]/v[0]:+.0%}' for p,v in sorted(a.items())))
