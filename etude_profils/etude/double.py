import pandas as pd, numpy as np, math
df=pd.read_pickle('eq.pkl')
D_=sorted(pd.read_pickle('ds.pkl').date); C1,C2=D_[int(len(D_)*0.5)],D_[int(len(D_)*0.75)]
df['P']=np.where(df.date<C1,1,np.where(df.date<C2,2,3))
def lb(k,n,z=1.96):
    if not n: return 0
    p=k/n; return (p+z*z/(2*n)-z*math.sqrt(p*(1-p)/n+z*z/(4*n*n)))/(1+z*z/n)
d=df[df.side=='dom']; e=df[df.side=='ext']
# marchés du match vus des deux côtés (même nom côté domicile et côté extérieur, même cote)
equiv={'Plus de 1,5 buts':'Plus de 1,5 buts','Plus de 2,5 buts':'Plus de 2,5 buts','Moins de 2,5 buts':'Moins de 2,5 buts','Moins de 3,5 buts':'Moins de 3,5 buts',
 'Moins de 4,5 buts':'Moins de 4,5 buts','Les deux marquent : oui':'Les deux marquent : oui','Les deux marquent : non':'Les deux marquent : non','Pas de nul':'Pas de nul',
 'Domicile ou nul':'Domicile ou nul','Extérieur ou nul':'Extérieur ou nul','Domicile marque 1+':"Cage de l'extérieur touchée",'Extérieur marque 1+':'Cage du domicile touchée',
 'Domicile marque moins de 1,5':None,'Victoire domicile':None}
rows=[]
for mk,mk2 in equiv.items():
    if mk2 is None: continue
    if mk in ('Extérieur marque 1+',):
        A=e[e.marche==mk]; B=d[d.marche==mk2]
    else:
        A=d[d.marche==mk]; B=e[e.marche==mk2]
    j=A.merge(B[['mid','k','n','taux','serie']],on='mid',suffixes=('','_2'))
    best=None
    for r in (0.7,0.75,0.8,0.85,0.9,1.0):
        for nmin in range(4,10):
            s=j[(j.taux>=r)&(j.taux_2>=r)&(j.n>=nmin)&(j.n_2>=nmin)]
            a=s[s.P<3]; b=s[s.P==3]
            if len(a)<30 or len(b)<15: continue
            sc=lb(a.gagne.sum(),len(a))
            if best is None or sc>best[0]: best=(sc,r,nmin,a,b)
    if best:
        sc,r,nmin,a,b=best
        rows.append(dict(marche=mk,regle=f"les deux équipes ≥{int(r*100)}% sur ≥{nmin} matchs à leur lieu",base3=round(j[j.P==3].gagne.mean(),3),t12=round(a.gagne.mean(),3),n12=len(a),t3=round(b.gagne.mean(),3),n3=len(b),cote3=round(b.cote.mean(),2),rend3=round(np.where(b.gagne,b.cote-1,-1).mean(),3)))
pd.set_option('display.width',250)
print(pd.DataFrame(rows).sort_values('t3',ascending=False).to_string(index=False))
