"""Choix des marchés du moteur Écart de force sur plusieurs saisons. Usage : python -m moteur_ecart.etude_saisons
Football-Data 2021-22 à 2024-25 (22 championnats, jamais vus par les courbes apprises sur 2025-26). Notes calculées avec les seuls matchs d'avant.
La cote BetPawa n'existe pas pour ces saisons : elle est ESTIMÉE depuis les cotes moyennes 1X2 et 2,5 buts (grille de Poisson, droite calée sur
l'archive ARCHETYPE, décision « 1,26 ou plus » identique dans 95 à 99 % des matchs). RECONSTITUTION, jamais comptée comme bilan réel."""
import csv
import glob
import os
import numpy as np
from collections import defaultdict
from datetime import datetime
from scipy.spatial import cKDTree
from scipy.stats import poisson
from moteur_ecart import regle as R, etude as T
from moteur_moteurs import marches as MK
P=R.charger()
# grille de forces -> probabilites
G=np.arange(13);H,A=np.meshgrid(G,G,indexing="ij")
v=np.round(np.arange(.15,4.6,.05),2); pm=np.array([poisson.pmf(G,l) for l in v])
W={m:np.array([[bool(MK.gagne(m,h,a)) for a in G] for h in G]) for m in T.MARCHES}
def prob(mask): return np.einsum('ih,ja,ha->ij',pm,pm,mask.astype(float))
pH,pA,pO=prob(H>A),prob(H<A),prob(H+A>=3); PM={m:prob(W[m]) for m in W}
tree=cKDTree(np.c_[pH.ravel(),pA.ravel(),pO.ravel()])
def fl(x):
    try:
        x=float(x);return x if x>1 else None
    except: return None
def cale(c1,cn,c2,o,u):
    if None in (c1,cn,c2,o,u): return None
    s=1/c1+1/cn+1/c2
    d,k=tree.query([1/c1/s,1/c2/s,(1/o)/(1/o+1/u)],k=6)
    w=1/(d+1e-4);w/=w.sum()
    return {m:float((PM[m].ravel()[k]*w).sum()) for m in PM}
# calage cote BetPawa = exp(a+b ln p) sur l'archive ARCHETYPE
from pat_selection.suivi import charger_archive
arch=charger_archive(); D=defaultdict(list)
for x in arch.values():
    b=x.get("cotes_betpawa") or {};u=b.get("1x2") or {};o=b.get("over_under_2.5") or {}
    q=cale(fl(u.get("1")),fl(u.get("N")),fl(u.get("2")),fl(o.get("plus")),fl(o.get("moins")))
    if not q: continue
    for m in PM:
        c=R.cote(x,m)
        if c and c>1.01: D[m].append((q[m],c))
CAL={}
for m,L in D.items():
    L=np.array(L); x,y=np.log(L[:,0]),np.log(L[:,1]); ok=np.ones(len(L),bool)
    for _ in range(3):
        b,a=np.polyfit(x[ok],y[ok],1); ok=np.abs(y-a-b*x)<.2
    CAL[m]=(a,b); e=np.exp(a+b*x); acc=np.mean((e>=1.26)==(L[:,1]>=1.26)); print("calage",m,len(L),"accord 1,26:",round(100*acc,1))
rows=[]; nb=defaultdict(int)
for s in ("2122","2223","2324","2425","2526"):
    for fn in sorted(glob.glob(f"data/football_data/snapshots/{s}/raw/*.csv")):
        ms=[]
        for m in csv.DictReader(open(fn,encoding="utf-8-sig",errors="replace")):
            if not m.get("FTHG") or not m.get("Date"): continue
            d=m["Date"]; d=datetime.strptime(d,"%d/%m/%Y" if len(d)==10 else "%d/%m/%y").strftime("%Y-%m-%d")
            ms.append((d,m["HomeTeam"],m["AwayTeam"],int(m["FTHG"]),int(m["FTAG"]),m))
        ms.sort(key=lambda t:t[0]); TT=defaultdict(list);dom=defaultdict(int);ex=defaultdict(int);tot=n=i=0
        while i<len(ms):
            j=i
            while j<len(ms) and ms[j][0]==ms[i][0]: j+=1
            for d,h,a,x,y,m in ms[i:j]:
                if len(TT[h])<5 or len(TT[a])<5 or n<30 or dom[h]<4 or ex[a]<4: continue
                c=[fl(m.get(k)) for k in ("AvgCH","AvgCD","AvgCA","AvgC>2.5","AvgC<2.5")]
                if None in c: c=[fl(m.get(k)) for k in ("AvgH","AvgD","AvgA","Avg>2.5","Avg<2.5")]
                q=cale(*c)
                if not q: continue
                nb[s]+=1; e=np.mean(TT[h])-np.mean(TT[a])
                for mk in PM:
                    if mk not in CAL: continue
                    ct=float(np.exp(CAL[mk][0]+CAL[mk][1]*np.log(q[mk])))
                    if ct>=1.26: rows.append((d,f"{s}{os.path.basename(fn)}{d}{h}",mk,R.chance(P,mk,e,tot/n),bool(W[mk][min(x,12),min(y,12)]),ct,s))
            for d,h,a,x,y,m in ms[i:j]: TT[h].append(x-y);TT[a].append(y-x);dom[h]+=1;ex[a]+=1;tot+=x+y;n+=1
            i=j
print(dict(nb),sum(nb.values()))


def un_pari_par_match(saisons, marches, chance=0.70, cote_max=1.30):
    b = {}
    for r in rows:
        if r[6] in saisons and r[2] in marches and r[5] <= cote_max and r[3] >= chance and (r[1] not in b or b[r[1]][3] < r[3]):
            b[r[1]] = r
    return sum(r[4] for r in b.values()), len(b)


S4 = ("2122", "2223", "2324", "2425")
for marches in [(m,) for m in sorted(PM)] + [("N2", "1N", "1N&total_moins_4.5")]:
    print(marches, "4 saisons", un_pari_par_match(S4, marches), {s: un_pari_par_match((s,), marches) for s in S4 + ("2526",)},
          "| toutes cotes 1,26+", un_pari_par_match(S4, marches, 0.70, 99))
