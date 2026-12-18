import pickle,collections
D=pickle.load(open('/tmp/buts/srch.pkl','rb')); res,conds=D['res'],D['conds']
def c(i):
    x=conds[i]; return '' if x[1] is None else f'{x[0]} {x[1]} {x[2]}'
NOM={'1.5_plus':'DC + plus de 1,5','2.5_plus':'DC + plus de 2,5','3.5_moins':'DC + moins de 3,5','4.5_moins':'DC + moins de 4,5'}
for sub in ('tous','moteur'):
  for k in NOM:
    R=[r for r in res if r[0]==sub and r[1]==k]
    for K in (10,30):
        T=R[:K]; n=sum(r[11] for r in T); g=sum(r[12] for r in T); G=sum(r[13] for r in T)
        print(sub,NOM[k],f'top{K} P3 {int(g)}/{int(n)} {g/max(n,1):.0%} rend {(G-n)/max(n,1):+.0%}')
    for r in R[:8]:
        n0,g0,_,n1,g1,_,n2,g2,G2=r[5:14]
        print('    ',' & '.join(x for x in (c(r[2]),c(r[3])) if x) or 'aucune',f'| P1 {int(g0)}/{int(n0)} P2 {int(g1)}/{int(n1)} | P3 {int(g2)}/{int(n2)} {g2/max(n2,1):.0%} rend {(G2-n2)/max(n2,1):+.0%}')
