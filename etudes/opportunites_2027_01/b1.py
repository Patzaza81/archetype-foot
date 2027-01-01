import sys;sys.path.insert(0,'/tmp/w')
import pandas as pd,numpy as np
from collections import defaultdict
from ft import one,combo
m=pd.read_csv('/home/claude/audit/hist/Matches.csv',low_memory=False);m=m[m.FTHome.notna()&(m.MatchDate>='2004-07-01')].copy()
m['dt']=pd.to_datetime(m.MatchDate);m=m.sort_values('dt').reset_index(drop=True);m['o']=m.dt.map(lambda x:x.toordinal())
m['s']=np.where(m.dt.dt.month>=7,m.dt.dt.year,m.dt.dt.year-1)
T=defaultdict(list);LG=defaultdict(list);H2=defaultdict(list);S=defaultdict(list);PS=defaultdict(list);R=[];buf=[];cur=None
def fl():
    for x in buf:
        s=(x.Division,x.s);h,a=x.FTHome,x.FTAway
        T[(s,x.HomeTeam)].append((x.o,1,h,a));T[(s,x.AwayTeam)].append((x.o,0,a,h));LG[s].append((h+a,h==a,h>a))
        H2[frozenset((x.HomeTeam,x.AwayTeam))].append((x.HomeTeam,h,a))
        if x.HomeTarget==x.HomeTarget:
            S[(s,x.HomeTeam)].append((x.HomeShots,x.AwayShots,x.HomeTarget,x.AwayTarget,x.HomeCorners,x.AwayCorners,(x.HomeYellow or 0),x.HTHome+x.HTAway))
            S[(s,x.AwayTeam)].append((x.AwayShots,x.HomeShots,x.AwayTarget,x.HomeTarget,x.AwayCorners,x.HomeCorners,(x.AwayYellow or 0),x.HTHome+x.HTAway))
        PS[(x.Division[:2],x.s,x.HomeTeam)].append(h-a);PS[(x.Division[:2],x.s,x.AwayTeam)].append(a-h)
for x in m.itertuples(index=False):
    if x.o!=cur: fl();buf=[];cur=x.o
    buf.append(x);s=(x.Division,x.s)
    if not(x.OddHome>1 and x.OddDraw>1 and x.OddAway>1 and x.Over25>1 and x.Under25>1): continue
    r=[one(T[(s,x.HomeTeam)],x.o,1),one(T[(s,x.AwayTeam)],x.o,0)]
    if None in r: continue
    l=np.array(LG[s],float)
    if len(l)<30: continue
    k=1/x.OddHome+1/x.OddDraw+1/x.OddAway;p1,pX,p2=1/x.OddHome/k,1/x.OddDraw/k,1/x.OddAway/k;po=(1/x.Over25)/(1/x.Over25+1/x.Under25)
    o=combo(r,dict(lT=l[:,0].mean(),lX=l[:,1].mean(),lH=l[:,2].mean(),mois=(x.dt.month+5)%12,jour=x.dt.weekday()))
    # extras
    q=H2[frozenset((x.HomeTeam,x.AwayTeam))][-5:]
    if len(q)>=2:
        d=[(a if t==x.HomeTeam else b)-(b if t==x.HomeTeam else a) for t,a,b in q];o.update(x_h2d=np.mean(d),x_h2t=np.mean([a+b for _,a,b in q]),x_h2n=np.mean([v>=0 for v in d]))
    a,b=S[(s,x.HomeTeam)],S[(s,x.AwayTeam)]
    if len(a)>=5 and len(b)>=5:
        a,b=np.nanmean(np.array(a,float),0),np.nanmean(np.array(b,float),0)
        o.update(x_shd=(a[0]-a[1])-(b[0]-b[1]),x_sott=a[2]+a[3]+b[2]+b[3],x_sotd=(a[2]-a[3])-(b[2]-b[3]),x_cor=a[4]+a[5]+b[4]+b[5],x_yel=a[6]+b[6],x_ht=a[7]+b[7],x_luckh=o['h_M']/max(a[2],.5),x_lucka=o['a_M']/max(b[2],.5))
    u,v=PS.get((x.Division[:2],x.s-1,x.HomeTeam)),PS.get((x.Division[:2],x.s-1,x.AwayTeam))
    if u and v:o.update(x_psd=np.mean(u)-np.mean(v))
    o.update(x_elo=x.HomeElo-x.AwayElo,x_elos=x.HomeElo+x.AwayElo,x_max1=x.MaxHome*p1,x_maxX=x.MaxDraw*pX,x_max2=x.MaxAway*p2,x_maxo=x.MaxOver25*po,x_maxu=x.MaxUnder25*(1-po),x_hs=x.HandiSize,x_hh=x.HandiHome)
    o.update(d=x.MatchDate,s=x.s,div=x.Division,h=x.FTHome,a=x.FTAway,p1=p1,pX=pX,p2=p2,po=po,marg=k);R.append(o)
F=pd.DataFrame(R);f=F.select_dtypes('float64').columns;F[f]=F[f].astype('float32');F.to_pickle('/tmp/w/FL.pkl');print(F.shape,F.groupby('s').size().to_dict())
