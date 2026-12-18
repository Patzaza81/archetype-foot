import sys,os,pickle,collections,math
import numpy as np
sys.path.insert(0,'/home/claude/archetype-foot'); os.chdir('/home/claude/archetype-foot')
exec(open('/tmp/comp/conv.py').read())
rows=pickle.load(open('/tmp/scen/rows.pkl','rb'))
RES={'1':ens(lambda h,a:h>a),'2':ens(lambda h,a:a>h),'1N':ens(lambda h,a:h>=a),'N2':ens(lambda h,a:a>=h),'12':ens(lambda h,a:h!=a)}
U={l:ens(lambda h,a,l=l:h+a<l) for l in (1.5,2.5,3.5,4.5,5.5)}
O={l:ens(lambda h,a,l=l:h+a>l) for l in (0.5,1.5,2.5,3.5)}
HD={('dom','+',l):ens(lambda h,a,l=l:h>l) for l in (0.5,1.5)}|{('dom','-',l):ens(lambda h,a,l=l:h<l) for l in (1.5,2.5)}|{('ext','+',l):ens(lambda h,a,l=l:a>l) for l in (0.5,1.5)}|{('ext','-',l):ens(lambda h,a,l=l:a<l) for l in (1.5,2.5)}
def signaux(S,pref):
    out=[]
    c=[k for k,v in RES.items() if S<=v]
    if c: out.append(f'{pref}:résultat {min(c,key=lambda k:len(RES[k]))}')
    u=[l for l,v in U.items() if S<=v]; o=[l for l,v in O.items() if S<=v]
    if u: out.append(f'{pref}:moins de {min(u)}')
    if o: out.append(f'{pref}:plus de {max(o)}')
    for k,v in HD.items():
        if S<=v: out.append(f"{pref}:{k[0]} {'plus' if k[1]=='+' else 'moins'} de {k[2]}")
    return out
def set_sig(m):
    g,i=m.split('|',1); return ens(pred(g,i))
def set_tri(m): return ens(lambda h,a:TR.gagne(m,h,a))
for r in rows:
    s=[]
    if r.get('sig'): s+=signaux(set_sig(r['sig'][0]),'Sigma')
    if r['tri']: s+=signaux(set_tri(r['tri'][0]),'Trident')
    r['signaux']=s
    m=r['mes']; res=[x for x in s if 'résultat' in x]
    side=None
    for x in res:
        if x.endswith('1N') or x.endswith(' 1'): side='dom'
        if x.endswith('N2') or x.endswith(' 2'): side='ext'
    if side=='dom': m.update(fav_GF=m['h_GF'],fav_GA=m['h_GA'],adv_GF=m['a_GF'],adv_GA=m['a_GA'],fav_PPG=m['h_PPG'],adv_PPG=m['a_PPG'])
    elif side=='ext': m.update(fav_GF=m['a_GF'],fav_GA=m['a_GA'],adv_GF=m['h_GF'],adv_GA=m['h_GA'],fav_PPG=m['a_PPG'],adv_PPG=m['h_PPG'])
pickle.dump(rows,open('/tmp/scen/rows2.pkl','wb'))
c=collections.Counter(x for r in rows if r['h'] is not None for x in r['signaux']); print(c.most_common(40))
print(sorted(rows[0]['mes']))
