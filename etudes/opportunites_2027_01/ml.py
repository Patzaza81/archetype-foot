import sys;sys.path.insert(0,'/tmp/w')
from mk import *
import lightgbm as lgb,pickle,time
F=pd.read_pickle('/tmp/w/FL.pkl');F=F[F.po.between(.1,.93)&F.p1.between(.02,.97)&F.p2.between(.02,.97)].reset_index(drop=True);B=pd.read_pickle('/tmp/w/FB.pkl');B=B[B.po.between(.1,.93)&B.p1.between(.02,.97)&B.p2.between(.02,.97)].reset_index(drop=True)
D=pd.read_pickle('/tmp/w/D.pkl').set_index('id').loc[B.id].reset_index();OB=odds(D)
non={'d','s','div','h','a','id','comp','marg'}
core=[c for c in F.columns if c not in non and not c.startswith('x_')];ext=core+[c for c in F.columns if c.startswith('x_')]
print(len(F),len(B),'variables',len(core),len(ext))
YF,YB=Y(F),Y(B);s=F.s.values;folds=[(2012,2015),(2015,2018),(2018,2021),(2021,2026)]
par=dict(objective='binary',learning_rate=.03,num_leaves=48,min_data_in_leaf=400,feature_fraction=.35,bagging_fraction=.7,bagging_freq=1,lambda_l2=20,verbose=-1,num_threads=2)
mk=['V1','N','V2','X1','X2','12','+1.5','+2.5','-2.5','-3.5','-4.5','BTTS','BTTSnon','D+.5','D+1.5','D-1.5','D-2.5','E+.5','E-1.5','E-2.5','X1-4.5','X1+1.5','X2-4.5','X2+1.5','1&+1.5','1&-4.5']
res={};t0=time.time()
for m in mk:
    y=YF[m];oos={k:np.full(len(F),np.nan) for k in('b','core','ext')};pbB=pcB=None
    for a,b in folds:
        tr=s<a;va=(s==a-1);tt=tr&~va;te=(s>=a)&(s<b)
        md=base().fit(X(F)[tr],y[tr]);p0=md.predict_proba(X(F))[:,1];off=L(p0);oos['b'][te]=p0[te]
        for nm,cs in(('core',core),('ext',ext)):
            dt=lgb.Dataset(F.loc[tt,cs],y[tt],init_score=off[tt]);dv=lgb.Dataset(F.loc[va,cs],y[va],init_score=off[va],reference=dt)
            g=lgb.train(par,dt,250,valid_sets=[dv],callbacks=[lgb.early_stopping(40,verbose=False)])
            oos[nm][te]=1/(1+np.exp(-(off[te]+g.predict(F.loc[te,cs],raw_score=True)*(g.best_iteration>3))))
    md=base().fit(X(F),y);pbB=md.predict_proba(X(B))[:,1]
    dt=lgb.Dataset(F.loc[s<2024,core],y[s<2024],init_score=L(md.predict_proba(X(F))[:,1])[s<2024]);dv=lgb.Dataset(F.loc[s>=2024,core],y[s>=2024],init_score=L(md.predict_proba(X(F))[:,1])[s>=2024],reference=dt)
    g=lgb.train(par,dt,250,valid_sets=[dv],callbacks=[lgb.early_stopping(40,verbose=False)]);pcB=1/(1+np.exp(-(L(pbB)+g.predict(B[core],raw_score=True))))
    te=np.isfinite(oos['b']);ll=lambda p:-(y[te]*np.log(p[te])+(1-y[te])*np.log(1-p[te]));pr=price(pbB,OB[m]);c=pr(oos['b'])
    out=[m,'gain info core %+.5f ext %+.5f'%((ll(oos['b'])-ll(oos['core'])).mean(),(ll(oos['b'])-ll(oos['ext'])).mean())]
    for nm in('core','ext'):
        for th in(1.0,1.03):
            w=te&(oos[nm]*c>th)&(c>=1.15)&(c<=2.2);out.append('%s>%.2f n%d %.1f%% cote %.2f rend %+.1f'%(nm,th,w.sum(),100*y[w].mean() if w.any() else 0,c[w].mean() if w.any() else 0,100*(y[w]*c[w]-1).mean() if w.any() else 0))
    w=np.isfinite(OB[m])&(pcB*OB[m]>1)&(OB[m]>=1.15)&(OB[m]<=2.2);yb=YB[m];out.append('BETPAWA n%d %.1f%% cote %.2f rend %+.1f'%(w.sum(),100*yb[w].mean() if w.any() else 0,np.nanmean(OB[m][w]) if w.any() else 0,100*(yb[w]*OB[m][w]-1).mean() if w.any() else 0))
    print(' | '.join(out),'%ds'%(time.time()-t0),flush=True);res[m]=(oos,pbB,pcB,c)
pickle.dump((F,B,OB,res),open('/tmp/w/ml.pkl','wb'))
