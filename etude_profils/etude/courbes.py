import numpy as np, pandas as pd
exec(open('cherche.py').read().split("FEAT = {")[0])
D_=sorted(df.date); C1,C2=D_[int(len(df)*0.5)],D_[int(len(df)*0.75)]
per=np.where(df.date<C1,1,np.where(df.date<C2,2,3))
tests=[('ecart_ppg','Victoire domicile'),('ecart_ppg','Domicile ou nul'),('ecart_ppg','Extérieur ou nul'),('ecart_pts','Domicile ou nul'),
       ('att_dom','Domicile marque 1+'),('att_dom','Domicile marque 2+'),('att_ext','Extérieur marque 1+'),('att_ext','Extérieur marque moins de 1,5'),
       ('total_croise','Plus de 2,5 buts'),('total_croise','Moins de 3,5 buts'),('somme_marques','Plus de 2,5 buts'),('somme_marques','Moins de 3,5 buts'),
       ('ch_buts','Plus de 2,5 buts'),('ch_buts','Moins de 3,5 buts'),('ecart_croise','Victoire domicile'),('h_GF','Domicile marque 1+'),('a_GF','Extérieur marque 1+'),
       ('ecart_ppg','Victoire extérieur'),('xh_xg','Domicile marque 1+'),('total_croise','Les deux marquent : oui')]
for f,mk in tests:
    y,cc=MARCHES[mk]; c=df[cc].values.astype(float); x=df[f].values.astype(float)
    ok=(np.nan_to_num(c)>=1.0)&~np.isnan(x)
    q=np.nanquantile(x[ok],[0.2,0.4,0.6,0.8]); b=np.digitize(x,q)
    print(f"\n{mk} selon {f} (quintiles {np.round(q,2)})")
    for k in range(5):
        m=ok&(b==k); n=m.sum()
        pp=[f"{100*y[m&(per==p)].mean():.0f}" for p in (1,2,3)]
        imp=np.nanmean(1/c[m])
        print(f"  Q{k+1}: réussite {100*y[m].mean():5.1f}% sur {n:4d} (périodes {'/'.join(pp)}) | proba cote {100*imp:5.1f}% | cote moy {np.nanmean(c[m]):.2f}")
