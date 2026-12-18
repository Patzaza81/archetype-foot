import pickle,numpy as np
exec(open('/tmp/scen/noms.py').read())
R2=pickle.load(open('/tmp/scen/res2.pkl','rb')); res,conds,TG=R2['res'],R2['conds'],R2['TG']
# col: b,k,t,lb, n0,g0,G0,k0, n1,g1,G1,k1, n2,g2,G2,k2
def L(r):
    c=conds[r[1]]; return ' + '.join(r[0])+('' if c[1] is None else f' & {c[0]} {c[1]} {c[2]}')
best={}
for r in sorted(res,key=lambda r:-r[3]):
    key=(r[0],r[2])
    if key not in best: best[key]=r
T=sorted(best.values(),key=lambda r:-r[3])
for K in (20,50,100):
    t=T[:K]; n=sum(r[12] for r in t); g=sum(r[13] for r in t); G_=sum(r[14] for r in t)
    print(f'top {K}: P3 {int(g)}/{int(n)} {g/n:.1%} rend {(G_-n)/n:+.1%}')
print()
for r in T[:60]:
    cm=(r[7]+r[11])/max(r[4]+r[8],1)
    print(f"{L(r)} → {nom(TG[r[2]])} | P1 {int(r[5])}/{int(r[4])} P2 {int(r[9])}/{int(r[8])} cote {cm:.2f} | P3 {int(r[13])}/{int(r[12])} {r[13]/r[12] if r[12] else 0:.0%} rend {(r[14]-r[12])/r[12] if r[12] else 0:+.0%}")
