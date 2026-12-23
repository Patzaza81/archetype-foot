import sys,numpy as np,collections,math
sys.path.insert(0,__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'..','..'))
from fit import M,fit
import verif_pronostic as V
TR=[m for m in M if m['s']<2005];TE=[m for m in M if m['s']>=2005 and m['g']]
F=math.exp(fit(TR)[0][2]);print('facteur appris avant 2005 : %.3f ; test'%F,len(TE))
def remet(v,f):
    """scores entiers : total ramene a somme*f, reparti par cumul sur les valeurs triees (l'ordre des matchs est garde)"""
    o=sorted(range(len(v)),key=lambda i:(v[i],i));out=[0]*len(v);c=0;d=0
    for i in o:
        c+=v[i]*f;q=math.floor(c+.5);out[i]=q-d;d=q
    return out
def corr(L,f): return list(zip(remet([x[0] for x in L],f),remet([x[1] for x in L],1/f)))
mk=['1','2','1N','N2','total_plus_1.5','total_plus_2.5','total_moins_2.5','total_moins_3.5','btts_oui','btts_non','dom_plus_0.5','ext_plus_0.5','dom_plus_1.5','ext_plus_1.5','1N&total_plus_1.5','N2&total_plus_1.5','1N&total_moins_4.5','N2&total_moins_4.5']
C=V.CATALOGUE
def fr(m,k,f):
    c=C[k];A=corr(m['H'],f) if f!=1 else m['H'];B=corr(m['A'],1/f) if f!=1 else m['A']
    return sum(c(a,b) for a,b in A)/len(A),sum(c(b,a) for a,b in B)/len(B)
print('%-22s | %-16s | %-16s | %-14s'%('marche (2 cotes>50%)','brut n  reussite','corrige n reussite','retires / ajoutes'))
tot=collections.Counter()
for k in mk:
    R=[];K=[];ret=[];aj=[];b0=b1=0
    for m in TE:
        ok=C[k](m['x'],m['y']);p=fr(m,k,1);q=fr(m,k,F**m['g'])
        u=min(p)>.5;w=min(q)>.5
        if u:R.append(ok)
        if w:K.append(ok)
        if u and not w:ret.append(ok)
        if w and not u:aj.append(ok)
        b0+=(sum(p)/2-ok)**2;b1+=(sum(q)/2-ok)**2
    pc=lambda L:'%4d %5.1f%%'%(len(L),100*np.mean(L)) if L else '0'
    print('%-22s | %s | %s | %s / %s | Brier %.4f -> %.4f'%(k,pc(R),pc(K),pc(ret),pc(aj),b0/len(TE),b1/len(TE)))
    for n,L in(('R',R),('K',K),('ret',ret),('aj',aj)): tot[n]+=len(L);tot[n+'ok']+=sum(L)
print({n:(tot[n],round(100*tot[n+'ok']/tot[n],1)) for n in('R','K','ret','aj')})
