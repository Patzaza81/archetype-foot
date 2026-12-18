import pandas as pd, numpy as np, math
df=pd.read_pickle('eq.pkl')
D_=sorted(pd.read_pickle('ds.pkl').date); C1,C2=D_[int(len(D_)*0.5)],D_[int(len(D_)*0.75)]
df['P']=np.where(df.date<C1,1,np.where(df.date<C2,2,3))
df['cle']=df.url.fillna(df.equipe)+'|'+df.side+'|'+df.marche
# « équipe fiable sur un marché » = signalée (≥80 % sur ≥5 matchs à son lieu) et a confirmé à chaque fois avant P3
sig=df[(df.taux>=0.8)&(df.n>=5)]
avant=sig[sig.P<3].groupby('cle').agg(k=('gagne','sum'),n=('gagne','size'))
for kmin in (2,3,4):
    ok=avant[(avant.n>=kmin)&(avant.k==avant.n)].index
    p3=sig[(sig.P==3)&sig.cle.isin(ok)]
    p3n=sig[(sig.P==3)&~sig.cle.isin(ok)]
    print(f"équipes signalées et 100 % confirmées ≥{kmin} fois avant P3 → P3 : {p3.gagne.mean():.3f} sur {len(p3)} (cote {p3.cote.mean():.2f}) | autres signalées : {p3n.gagne.mean():.3f} sur {len(p3n)}")
# par marché pour kmin=3
ok=avant[(avant.n>=3)&(avant.k==avant.n)].index
p3=sig[(sig.P==3)&sig.cle.isin(ok)]
print(p3.groupby('marche').agg(t=('gagne','mean'),n=('gagne','size'),cote=('cote','mean')).sort_values('n',ascending=False).head(20))
# palmarès : précision quand signalée, toute la saison
tout=sig.groupby(['equipe','comp','side','marche']).agg(k=('gagne','sum'),n=('gagne','size'),cote=('cote','mean')).reset_index()
tout=tout[tout.n>=5].sort_values(['k','n'],ascending=False)
tout['taux']=tout.k/tout.n
top=tout[tout.taux==1].sort_values('n',ascending=False)
pd.set_option('display.width',250); pd.set_option('display.max_rows',200)
print(len(top)); print(top.head(60).to_string(index=False))
tout.to_pickle('palmares.pkl')
