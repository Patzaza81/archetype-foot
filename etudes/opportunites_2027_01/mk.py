import numpy as np,pandas as pd,warnings
warnings.filterwarnings('ignore')
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import PolynomialFeatures,StandardScaler
from sklearn.pipeline import make_pipeline
L=lambda p:np.log(p/(1-p))
def Y(Z):
    h,a=Z.h.values,Z.a.values;t=h+a;x1,x2,d=h>=a,h<=a,h!=a
    r={'V1':h>a,'N':h==a,'V2':h<a,'X1':x1,'X2':x2,'12':d,'+1.5':t>1,'+2.5':t>2,'+3.5':t>3,'-1.5':t<2,'-2.5':t<3,'-3.5':t<4,'-4.5':t<5,'BTTS':(h>0)&(a>0),'BTTSnon':(h==0)|(a==0),'D+.5':h>0,'D+1.5':h>1,'D-1.5':h<2,'D-2.5':h<3,'E+.5':a>0,'E+1.5':a>1,'E-1.5':a<2,'E-2.5':a<3,
    'X1-4.5':x1&(t<5),'X1+1.5':x1&(t>1),'X2-4.5':x2&(t<5),'X2+1.5':x2&(t>1),'12+1.5':d&(t>1),'12-4.5':d&(t<5),'1&+1.5':(h>a)&(t>1),'1&-4.5':(h>a)&(t<5),'X1&BTTS':x1&(h>0)&(a>0),'X2&BTTS':x2&(h>0)&(a>0),'pair':t%2==0,'H1-1.5ext':h-a<2,'H+1.5dom':a-h<2}
    return {k:v.astype(float) for k,v in r.items()}
COL={'V1':'1x2|1','N':'1x2|N','V2':'1x2|2','X1':'double_chance|1N','X2':'double_chance|N2','12':'double_chance|12','+1.5':'over_under_1.5|plus','+2.5':'over_under_2.5|plus','+3.5':'over_under_3.5|plus','-1.5':'over_under_1.5|moins','-2.5':'over_under_2.5|moins','-3.5':'over_under_3.5|moins','-4.5':'over_under_4.5|moins','BTTS':'btts|Oui','BTTSnon':'btts|Non','D+.5':'over_under_domicile_0.5|plus','D+1.5':'over_under_domicile_1.5|plus','D-1.5':'over_under_domicile_1.5|moins','D-2.5':'over_under_domicile_2.5|moins','E+.5':'over_under_exterieur_0.5|plus','E+1.5':'over_under_exterieur_1.5|plus','E-1.5':'over_under_exterieur_1.5|moins','E-2.5':'over_under_exterieur_2.5|moins','1&+1.5':'1x2_total_1.5|1|plus','1&-4.5':'1x2_total_4.5|1|moins','X1&BTTS':'dc_btts|1N|Oui','X2&BTTS':'dc_btts|N2|Oui','pair':'pair_impair|pair','H1-1.5ext':'handicap_-1.5|exterieur','H+1.5dom':'handicap_1.5|domicile'}
DCT={'X1-4.5':('4.5','1N','moins'),'X1+1.5':('1.5','1N','plus'),'X2-4.5':('4.5','N2','moins'),'X2+1.5':('1.5','N2','plus'),'12+1.5':('1.5','12','plus'),'12-4.5':('4.5','12','moins')}
def odds(D):
    o={k:D[c].values for k,c in COL.items()}
    for k,(l,s,q) in DCT.items():
        u={'1N':'1N','N2':'N2','12':'12'}[s];c=D['dc_total_%s|%s|%s'%(l,s,q)];imp=1/sum(1/D['1x2_total_%s|%s|%s'%(l,j,q)] for j in u);r=c/imp;o[k]=c.where(r.between(.9,1.1)).values
    return o
X=lambda Z:np.column_stack([L(Z.p1.values.astype(float)),L(Z.p2.values.astype(float)),L(np.clip(Z.pX.values.astype(float),.02,.6)),L(Z.po.values.astype(float))])
def base():return make_pipeline(PolynomialFeatures(3),StandardScaler(),LogisticRegression(C=1,max_iter=400))
def price(pb,o):
    # prix BetPawa moyen en fonction de la chance (baseline) : log(o*p) poly2
    z=np.isfinite(o)&(o>1);co=np.polyfit(L(pb[z].clip(.02,.98)),np.log(o[z]*pb[z]),2)
    return lambda p:np.exp(np.polyval(co,L(p.clip(.02,.98))))/p
