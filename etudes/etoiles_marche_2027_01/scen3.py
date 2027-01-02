import pickle,numpy as np,math
from scen2 import *
R={}
for k in '01':
    try:R.update(pickle.load(open(f'scen_{k}.pkl','rb')))
    except Exception as e:print(e)
t=lambda i,m:f"{int(Y[m][i].sum())}/{len(i)} {100*Y[m][i].mean():.1f}%" if len(i) else '-'
def z(a,n,b,k):
    p=(a+b)/(n+k);return (a/n-b/k)/math.sqrt(p*(1-p)*(1/n+1/k)) if n and k else 0
for m in MS:
    P=page[m] if m not in SEL else (C[m]>=1.255)&(C[m]<1.355)
    al=np.where(P&(s>=2014))[0]
    print(f'\n## {m} : base {t(np.where(P&(s>=2014)&(s<2020))[0],m)} | {t(np.where(P&(s>=2020))[0],m)}')
    for (k,l) in R.items():
        if k[0]!=m: continue
        i=np.concatenate([x[2] for x in l]);r=np.setdiff1d(al,i);a,b=i[s[i]<2020],i[s[i]>=2020]
        if len(i): print(f'  {k[1][11:28]:18}{k[2]:13} {t(a,m):20}| {t(b,m):20}| tout {t(i,m):20} reste {t(r,m):20} z {z(Y[m][i].sum(),len(i),Y[m][r].sum(),len(r)):.1f} part {100*len(i)/len(al):.0f}%')
