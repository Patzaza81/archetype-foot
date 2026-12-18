import sys,os,pickle,collections,bisect,numpy as np
sys.path.insert(0,'/home/claude/archetype-foot'); os.chdir('/home/claude/archetype-foot')
import archive_donnees_test as ADT
arch=ADT.lire_archive(ADT.DOSSIER,None,None)
H=pickle.load(open('/tmp/b2/H.pkl','rb'))
S={k:sorted(v.items()) for k,v in H.items()}
D={k:[d for d,_ in v] for k,v in S.items()}
def avant(comp,eq,date):
    k=(comp,eq)
    if k not in S: return []
    i=bisect.bisect_left(D[k],date); return S[k][:i]
def moy(L,j): return float(np.mean([e[1][j] for e in L])) if L else None
# moyenne du championnat avant la date
CH=collections.defaultdict(list)
for (comp,eq),v in S.items():
    for d,e in v: CH[comp].append((d,e[1]+e[2]))
CHs={c:(sorted(v),) for c,v in CH.items()}
CHd={c:[d for d,_ in sorted(v)] for c,v in CH.items()}; CHc={c:np.cumsum([t for _,t in sorted(v)]) for c,v in CH.items()}
def ch_moy(comp,date):
    i=bisect.bisect_left(CHd.get(comp,[]),date)
    return (CHc[comp][i-1]/i/1.0) if i>=20 else None   # buts par match (chaque match vu deux fois, moyenne inchangée)
seen=collections.Counter()
def profil(comp,eq,date,dom,n=10):
    L=avant(comp,eq,date); Lv=[e for e in L if e[1][3]==dom][-n:]
    if len(Lv)<4: return None
    gf=[];ga=[];ag=[];ad=[]
    for d,(adv,f,a,_,xg,xga) in Lv:
        La=avant(comp,adv,d)
        seen['adv']+=1
        if len(La)>=3:
            seen['adv_ok']+=1
            oga=np.mean([e[1][2] for e in La]); ogf=np.mean([e[1][1] for e in La])
            ag.append(f-oga); ad.append(a-ogf)
        gf.append(f); ga.append(a)
    xs=[e[1][4] for e in Lv if e[1][4] is not None]; xa=[e[1][5] for e in Lv if e[1][5] is not None]
    return dict(n=len(Lv),GF=np.mean(gf),GA=np.mean(ga),atk=np.mean(ag) if len(ag)>=3 else np.nan,dfn=np.mean(ad) if len(ad)>=3 else np.nan,
                xg=np.mean(xs) if len(xs)>=3 else np.nan,xga=np.mean(xa) if len(xa)>=3 else np.nan,
                o15=np.mean([f+a>=2 for f,a in zip(gf,ga)]),u35=np.mean([f+a<=3 for f,a in zip(gf,ga)]),u45=np.mean([f+a<=4 for f,a in zip(gf,ga)]),
                zero=np.mean([f==0 for f in gf]),deux=np.mean([f>=2 for f in gf]))
def fair(g):
    if not g: return None
    v={k:1/float(c) for k,c in g.items() if c}; s=sum(v.values()); return {k:x/s for k,x in v.items()}
out=[]
for x in arch.values():
    comp=x.get('competition'); date=str(x.get('date'))
    hp=profil(comp,x['domicile'],date,True); ap=profil(comp,x['exterieur'],date,False)
    if not hp or not ap: continue
    cb=x.get('cotes_betpawa') or {}
    bp={}
    for L in ('1.5','2.5','3.5','4.5'):
        p=fair(cb.get(f'over_under_{L}')); bp[L]=p.get('plus') if p else np.nan
    p=fair(cb.get('1x2')); bp['1']=p.get('1') if p else np.nan; bp['N']=p.get('N') if p else np.nan; bp['2']=p.get('2') if p else np.nan
    s=x.get('score') or {}
    out.append(dict(mid=str(x['match_id']),jour=date,comp=comp,dom=x['domicile'],ext=x['exterieur'],heure=x.get('heure_cameroun'),
        h=int(s['buts_dom']) if s.get('buts_dom') is not None else None,a=int(s['buts_ext']) if s.get('buts_ext') is not None else None,
        hp=hp,ap=ap,ch=ch_moy(comp,date),bp=bp,cotes=cb))
pickle.dump(out,open('/tmp/b2/F.pkl','wb')); print(len(out),sum(o['h'] is not None for o in out),seen)
