import numpy as np
def one(H,d,home):
    # H: liste (jour_ordinal, dom?, gf, ga) avant le match, saison en cours
    V=[x for x in H if x[1]==home]
    if len(V)<4 or len(H)<6: return None
    v=np.array(V,float);a=np.array(H,float);g,c=v[:,2],v[:,3];T=g+c;G,C=a[:,2],a[:,3];l=a[-5:]
    pt=lambda g,c:np.where(g>c,3,np.where(g==c,1,0)).mean()
    def st(b):
        n=0
        for x in b[::-1]:
            if not x:break
            n+=1
        return n
    return [g.mean(),c.mean(),pt(g,c),(T>1).mean(),(T>2).mean(),(T>3).mean(),(g>0).mean(),(c>0).mean(),(g>=c).mean(),(g<=c).mean(),T.std(),(g>1).mean(),
      G.mean(),C.mean(),pt(G,C),((G+C)>2).mean(),l[:,2].mean(),l[:,3].mean(),pt(l[:,2],l[:,3]),((l[:,2]+l[:,3])>2).mean(),
      st(G>=C),st(G<=C),st((G+C)>2),st((G+C)<3),st(G>0),min(d-a[-1,0],30),(a[:,0]>=d-15).sum(),G[-1]-C[-1],len(H)]
N='vM vC vP v15 v25 v35 vmk vcc vnl vnw vsd vg2 M C P f25 M5 C5 P5 f5 sInv sSsV sOv sUn sMk rest cong last n'.split()
def combo(r,l):
    h=dict(zip(N,r[0]));a=dict(zip(N,r[1]));o={}
    for k in N:o['h_'+k]=h[k];o['a_'+k]=a[k]
    o.update(SM=h['vM']+a['vM'],SC=h['vC']+a['vC'],EH=(h['vM']+a['vC'])/2,EA=(a['vM']+h['vC'])/2,ST=(h['vM']+h['vC']+a['vM']+a['vC'])/2,dP=h['P']-a['P'],dVP=h['vP']-a['vP'],dP5=h['P5']-a['P5'],F15=(h['v15']+a['v15'])/2,F25=(h['v25']+a['v25'])/2,F35=(h['v35']+a['v35'])/2,FX1=(h['vnl']+a['vnw'])/2,FX2=(h['vnw']+a['vnl'])/2,FH=(h['vmk']+a['vcc'])/2,FA=(a['vmk']+h['vcc'])/2,dR=h['rest']-a['rest'],sumM=h['M']+a['M'],sumC=h['C']+a['C'],pire=min(h['P'],a['P']),mieux=max(h['P'],a['P']))
    o['dGD']=(h['M']-h['C'])-(a['M']-a['C']);o.update(l);return o
