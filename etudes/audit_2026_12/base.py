import os; ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.join(ICI, '..', '..'); DONNEES = os.environ.get('AUDIT_DONNEES', os.path.join(ICI, 'donnees'))
"""Les 20 saisons de la base publique au format de l'archive ARCHETYPE : historique de chaque équipe (même saison, même championnat), cotes de type BetPawa."""
import sys, pickle, numpy as np, pandas as pd
sys.path.insert(0,ICI); import cotes as C
d=pd.read_csv(os.path.join(DONNEES, 'Matches.csv'),low_memory=False)
d=d.dropna(subset=['FTHome','FTAway','OddHome','OddDraw','OddAway','Over25','Under25'])
d=d[(d.OddHome>1)&(d.OddDraw>1)&(d.OddAway>1)&(d.Over25>1)&(d.Under25>1)].copy()
d['jour']=pd.to_datetime(d.MatchDate).dt.strftime('%Y-%m-%d'); mo=pd.to_datetime(d.MatchDate).dt.month; an=pd.to_datetime(d.MatchDate).dt.year
d['saison']=np.where(mo>=7,an,an-1).astype(str)
d=d.sort_values('jour').reset_index(drop=True)
L={}
for r in d.itertuples():
    h,a=int(r.FTHome),int(r.FTAway)
    L.setdefault((r.Division,r.saison,r.HomeTeam),[]).append({'date':r.jour,'domicile':True,'adversaire':r.AwayTeam,'buts_marques':h,'buts_encaisses':a,'saison':r.saison,'source':'football-data'})
    L.setdefault((r.Division,r.saison,r.AwayTeam),[]).append({'date':r.jour,'domicile':False,'adversaire':r.HomeTeam,'buts_marques':a,'buts_encaisses':h,'saison':r.saison,'source':'football-data'})
M=[]
for i,r in enumerate(d.itertuples()):
    s=1/r.OddHome+1/r.OddDraw+1/r.OddAway; p1,pX,p2=1/r.OddHome/s,1/r.OddDraw/s,1/r.OddAway/s; po=(1/r.Over25)/(1/r.Over25+1/r.Under25)
    cb,ld,le=C.cotes_betpawa(p1,pX,p2,po)
    M.append({'match_id':f"fd{i}",'jour':r.jour,'date':r.jour,'competition':r.Division,'saison':r.saison,'domicile':r.HomeTeam,'exterieur':r.AwayTeam,
              'h':int(r.FTHome),'a':int(r.FTAway),'cotes':cb,'p1':p1,'pX':pX,'p2':p2,'po25':po,'lam_d':ld,'lam_e':le,
              'dom_matchs':L[(r.Division,r.saison,r.HomeTeam)],'ext_matchs':L[(r.Division,r.saison,r.AwayTeam)]})
    if i%20000==0: print(i,flush=True)
pickle.dump(M,open(os.path.join(DONNEES, 'base.pkl'),'wb'),protocol=4)
print(len(M), M[0]['jour'], M[-1]['jour'])
