import sys,pickle,time,warnings,numpy as np
warnings.filterwarnings('ignore')
src=open('hon.py').read().split("def wil(")[0];exec(src)
def wil(k,n,z=1.64):
    n=np.maximum(n,1);q=k/n;return (q+z*z/2/n-z*np.sqrt(np.maximum(q*(1-q),0)/n+z*z/4/n/n))/(1+z*z/n)
MS=['total_moins_3.5','1N&total_moins_4.5','N2&total_moins_4.5','1','N2','ext_plus_0.5','dom_moins_2.5','total_moins_4.5','dom_plus_0.5']
page={m:np.zeros(len(idx),bool) for m in MS}
for o in O:
    n=pos.get(o['i'])
    if n is not None and o['m'] in page and o['cote']>=1.255: page[o['m']][n]=True
NT={m:np.full(len(idx),np.nan) for m in MS}
def mod(av,m): return make_pipeline(StandardScaler(),PolynomialFeatures(3),StandardScaler(),LogisticRegression(C=.05,max_iter=500)).fit(Q[av],Y[m][av])
for m in MS:
    z=s<=2011;NT[m][z]=mod(z,m).predict_proba(Q[z])[:,1]
    for a_,b_ in((2012,2014),(2015,2017),(2018,2020),(2021,2026)):
        z=(s>=a_)&(s<=b_);NT[m][z]=mod(s<a_,m).predict_proba(Q[z])[:,1]
print('notes',int(time.time()-t0),flush=True)
pickle.dump(dict(idx=idx,X=X,s=s,V=V,Y=Y,C=C,NT=NT,page=page,jour=np.array([B[i]['jour'] for i in idx])),open('/home/claude/etude/scen_data.pkl','wb'),protocol=4)
