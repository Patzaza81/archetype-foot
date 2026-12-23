import pickle,numpy as np,collections
from scipy.optimize import minimize
M=pickle.load(open('m.pkl','rb'))
mo=lambda L,i:sum(x[i] for x in L)/len(L)
for m in M:
    m['g']=m['ta']-m['th'];m['lh']=max(.05,(mo(m['H'],0)+mo(m['A'],1))/2);m['la']=max(.05,(mo(m['A'],0)+mo(m['H'],1))/2)
def fit(S):
    g=np.array([m['g'] for m in S]);lh=np.array([m['lh'] for m in S]);la=np.array([m['la'] for m in S]);x=np.array([m['x'] for m in S]);y=np.array([m['y'] for m in S])
    def f(p):
        a=lh*np.exp(p[0]+p[2]*g);b=la*np.exp(p[1]-p[2]*g);return (a-x*np.log(a)+b-y*np.log(b)).sum()
    r=minimize(f,[0,0,.1]);se=np.sqrt(r.hess_inv[2,2]);return r.x,se
if __name__=='__main__':
    print('observe / attendu brut, par ecart (equipe superieure, inferieure)')
    for e in range(0,5):
        S=[m for m in M if abs(m['g'])==e]
        if e: 
            s=sum(m['x'] if m['g']>0 else m['y'] for m in S);sa=sum(m['lh'] if m['g']>0 else m['la'] for m in S);i=sum(m['y'] if m['g']>0 else m['x'] for m in S);ia=sum(m['la'] if m['g']>0 else m['lh'] for m in S)
            w=sum((m['x']-m['y'])*m['g']>0 for m in S);n=sum(m['x']==m['y'] for m in S)
            print(e,len(S),'sup %.3f'%(s/sa),'inf %.3f'%(i/ia),'sup gagne %.0f%% nul %.0f%% perd %.0f%%'%(100*w/len(S),100*n/len(S),100-100*(w+n)/len(S)),'inf marque %.0f%%'%(100*sum((m['y'] if m['g']>0 else m['x'])>0 for m in S)/len(S)))
        else: print(0,len(S),'dom %.3f ext %.3f'%(sum(m['x'] for m in S)/sum(m['lh'] for m in S),sum(m['y'] for m in S)/sum(m['la'] for m in S)))
    for n,f in {'tout':lambda m:1,'EN<2005':lambda m:m['s']<2005,'EN 2005-18':lambda m:m['src']=='EN' and m['s']>=2005,'EN 2019+':lambda m:m['src']=='EN2','DE':lambda m:m['p']=='DE','FA':lambda m:'fa' in m['cup'],'Ligue':lambda m:m['cup'] in('leaguecup','eflcup'),
       'niveau1':lambda m:min(m['th'],m['ta'])==1,'sans niveau1':lambda m:min(m['th'],m['ta'])>1,'ecart1':lambda m:abs(m['g'])<=1,'ecart2+':lambda m:abs(m['g'])>1,'dom sup':lambda m:m['g']>0,'ext sup':lambda m:m['g']<0}.items():
        S=[m for m in M if f(m)];p,se=fit(S);print(n,len(S),'facteur/division %.3f [%.3f-%.3f]'%(np.exp(p[2]),np.exp(p[2]-1.96*se),np.exp(p[2]+1.96*se)),'dom %.2f ext %.2f'%tuple(np.exp(p[:2])))
