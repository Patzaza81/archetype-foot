import numpy as np,pandas as pd,warnings
warnings.filterwarnings('ignore')
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import PolynomialFeatures,StandardScaler
from sklearn.pipeline import make_pipeline
import statsmodels.api as sm
def feats(Z):
    Z['SM']=Z.hM+Z.aM;Z['SC']=Z.hC+Z.aC;Z['ST']=(Z.hT+Z.aT)/2;Z['SA']=(Z.hA+Z.aA)/2
    Z['EH']=(Z.hM+Z.aC)/2;Z['EA']=(Z.aM+Z.hC)/2;Z['dE']=Z.EH-Z.EA;Z['dP']=Z.hP-Z.aP
    Z['F15']=(Z.hf15+Z.af15)/2;Z['F25']=(Z.hf25+Z.af25)/2;Z['F35']=(Z.hf35+Z.af35)/2;Z['FX1']=(Z.hnl+Z.anw)/2;Z['FX2']=(Z.hnw+Z.anl)/2;Z['FHm']=(Z.hfm+Z.afc)/2;Z['FAm']=(Z.afm+Z.hfc)/2;return Z
H=feats(pd.read_pickle('/tmp/w/H.pkl'));H=H[H.SM.notna()&H.po.between(.15,.9)&H.p1.between(.03,.95)].reset_index(drop=True)
B=feats(pd.read_pickle('/tmp/w/Z.pkl'));s=1/B['1x2|1']+1/B['1x2|N']+1/B['1x2|2'];B['p1']=1/B['1x2|1']/s;B['p2']=1/B['1x2|2']/s;B['pX']=1/B['1x2|N']/s
B['po']=(1/B['over_under_2.5|plus'])/(1/B['over_under_2.5|plus']+1/B['over_under_2.5|moins']);B=B[B.SM.notna()&B.po.notna()&B.p1.notna()].reset_index(drop=True)
print(len(H),len(B))
L=lambda p:np.log(p/(1-p))
def Y(Z):
    h,a=Z.h,Z.a;t=h+a
    return {'V1':h>a,'V2':h<a,'X1':h>=a,'X2':h<=a,'12':h!=a,'+1.5':t>1,'+2.5':t>2,'-2.5':t<3,'-3.5':t<4,'-4.5':t<5,'BTTS':(h>0)&(a>0),'D+.5':h>0,'D+1.5':h>1,'E+.5':a>0,'E-1.5':a<2,'E-2.5':a<3,'D-2.5':h<3,'X1-4.5':(h>=a)&(t<5),'X1+1.5':(h>=a)&(t>1),'X2-4.5':(h<=a)&(t<5),'X2+1.5':(h<=a)&(t>1)}
X=lambda Z:np.column_stack([L(Z.p1),L(Z.p2),L(Z.pX.clip(.02,.6)),L(Z.po)])
YH,YB=Y(H),Y(B);old=(H.s<2016).values;P={}
ST=['SM','SC','ST','SA','EH','EA','dE','dP','hM','hC','aM','aC','hP','aP','F15','F25','F35','FX1','FX2','FHm','FAm']
print('La stat ajoute-t-elle a la cote ? effet en points (quart haut - quart bas), 2005-15 | 2016-26 | BetPawa 2026')
E={}
for m in YH:
    md=make_pipeline(PolynomialFeatures(3),StandardScaler(),LogisticRegression(C=1,max_iter=400));md.fit(X(H)[old],YH[m][old]);
    E[m]=(YH[m].values-md.predict_proba(X(H))[:,1],YB[m].values-md.predict_proba(X(B))[:,1],md.predict_proba(X(H))[:,1],md.predict_proba(X(B))[:,1])
    o=[]
    for st in ST:
        q=H[st].quantile([.25,.75]).values
        f=lambda e,v,w:(e[w&(v>=q[1])].mean()-e[w&(v<=q[0])].mean())*100
        a,b,c=f(E[m][0],H[st].values,old),f(E[m][0],H[st].values,~old),f(E[m][1],B[st].values,np.ones(len(B),bool))
        if abs(a)>1.0 and a*b>0 and abs(b)>.8:o.append('%s %+.1f|%+.1f|%+.1f'%(st,a,b,c))
    print(m,'biais global BetPawa %+.1f'%(100*E[m][1].mean()),' ; '.join(o))
# exemple Patrick sur 20 saisons : tres forte ligne de buts
import pickle;pickle.dump((H,B,E,YH,YB),open('/tmp/w/h2.pkl','wb'))
# recherche : tranches d'odds x stat x marche, decouverte ancienne, validation recente
conds=[]
for nm,c,pr in(('V1','p1',1),('V2','p2',1),('+2.5','po',1)):
    e=H[c].quantile([0,.1,.2,.3,.4,.5,.6,.7,.8,.9,1]).values
    for i in range(10):
        conds.append((nm,'%.2f-%.2f'%(1/e[i+1]/1.08,1/e[i]/1.08),H[c].between(e[i],e[i+1]).values,B[c].between(e[i],e[i+1]).values))
# croisement V1 x +2,5
e1=H.p1.quantile(np.linspace(0,1,7)).values;e2=H.po.quantile(np.linspace(0,1,6)).values
for i in range(6):
    for j in range(5):
        conds.append(('V1&+2.5','%.2f-%.2f & %.2f-%.2f'%(1/e1[i+1]/1.08,1/e1[i]/1.08,1/e2[j+1]/1.08,1/e2[j]/1.08),(H.p1.between(e1[i],e1[i+1])&H.po.between(e2[j],e2[j+1])).values,(B.p1.between(e1[i],e1[i+1])&B.po.between(e2[j],e2[j+1])).values))
sc=[]
for st in ST:
    q=H[st].quantile([.1,.25,.75,.9]).values
    for lab,fh,fb in(('<=%.2f'%q[0],H[st]<=q[0],B[st]<=q[0]),('<=%.2f'%q[1],H[st]<=q[1],B[st]<=q[1]),('>=%.2f'%q[2],H[st]>=q[2],B[st]>=q[2]),('>=%.2f'%q[3],H[st]>=q[3],B[st]>=q[3])): sc.append((st,lab,fh.values,fb.values))
res=[]
mk=list(YH);e0=np.column_stack([E[m][0] for m in mk]);y0=np.column_stack([YH[m].values for m in mk]).astype(float);eb=np.column_stack([E[m][1] for m in mk]);yb=np.column_stack([YB[m].values for m in mk]).astype(float)
for c in conds:
    for s_ in sc:
        w=c[2]&s_[2];w1,w2,wb=w&old,w&~old,c[3]&s_[3]
        if w1.sum()<300 or w2.sum()<300: continue
        a,b,r1,r2=e0[w1].mean(0),e0[w2].mean(0),y0[w1].mean(0),y0[w2].mean(0);z=a/(e0[w1].std(0)/w1.sum()**.5)
        for k,m in enumerate(mk): res.append((c[0],c[1],s_[0],s_[1],m,w1.sum(),r1[k],a[k],z[k],w2.sum(),r2[k],b[k],wb.sum(),yb[wb][:,k].mean() if wb.sum() else np.nan,eb[wb][:,k].mean() if wb.sum() else np.nan))
T=pd.DataFrame(res,columns='cote tranche stat seuil marche n1 t1 gain1 z1 n2 t2 gain2 nb tb gainb'.split());pd.set_option('display.width',250)
print('\ncombinaisons',len(T),'correlation gain ancien/recent %.2f'%T[['gain1','gain2']].corr().iloc[0,1],' recent/betpawa(nb>=60) %.2f'%T[T.nb>=60][['gain2','gainb']].corr().iloc[0,1])
K=T[(T.t1>=.75)&(T.z1>2.5)];print('reussite>=75 et z>2.5 ancien:',len(K),'gain ancien %.3f -> recent %.3f ; betpawa %.3f ; part positive recent %.2f'%(K.gain1.mean(),K.gain2.mean(),K[K.nb>=40].gainb.mean(),(K.gain2>0).mean()))
K2=K[(K.gain2>.01)];print('confirmees +1pt:',len(K2));print(K2.sort_values('gain2',ascending=False).head(40).round(3).to_string())
