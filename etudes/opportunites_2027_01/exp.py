import sys;sys.path.insert(0,'/tmp/w')
from mk import *
import pickle,json,os
F,B,OB,res=pickle.load(open('/tmp/w/ml.pkl','rb'));out,nm=pickle.load(open('/tmp/w/op.pkl','rb'));YF,YB=Y(F),Y(B);s=F.s.values
CODE={'V1':'1','V2':'2','X1':'1N','X2':'N2','12':'12','+1.5':'total_plus_1.5','-3.5':'total_moins_3.5','-4.5':'total_moins_4.5','D+.5':'dom_plus_0.5','D+1.5':'dom_plus_1.5','D-1.5':'dom_moins_1.5','D-2.5':'dom_moins_2.5','E+.5':'ext_plus_0.5','E-1.5':'ext_moins_1.5','E-2.5':'ext_moins_2.5','X1-4.5':'1N&total_moins_4.5','X1+1.5':'1N&total_plus_1.5','X2-4.5':'N2&total_moins_4.5','X2+1.5':'N2&total_plus_1.5'}
hi={1.26:1.36,1.36:1.5};LF={};LIB=[];MOD={}
def lit(i):
    v,o,x=nm[i]
    if i not in LF:LF[i]=(F[v]<=x).values if o=='<=' else (F[v]>x).values
    return LF[i]
def simpl(bs):
    d={}
    for i in bs:
        v,o,x=nm[i];k=(v,o)
        if k not in d or (x<nm[d[k]][2] if o=='<=' else x>nm[d[k]][2]):d[k]=i
    return tuple(sorted(d.values()))
for m,code in CODE.items():
    md=base().fit(X(F),YF[m]);po,sc,lr=[q[1] for q in md.steps];MOD[code]={'centre':[round(float(v),8) for v in sc.mean_],'echelle':[round(float(v),8) for v in sc.scale_],'poids':[round(float(v),8) for v in lr.coef_[0]],'constante':round(float(lr.intercept_[0]),8)}
    c=price(md.predict_proba(X(B))[:,1],OB[m])(md.predict_proba(X(F))[:,1])
    for lo in hi:
        if (m,lo) not in out:continue
        b0,b1=out[(m,lo)][:2];z=(c>=lo-.02)&(c<hi[lo]+.02);C={}
        for lb,bs,n,t,n2,t2,*_ in out[(m,lo)][5]:
            bs=simpl(bs)
            if bs in C or t2<b1+.03 or t<b0+.03:continue
            w=z&np.logical_and.reduce([lit(i) for i in bs]);k,N=YF[m][w].sum(),w.sum();p=k/N;C[bs]=(p-1.64*np.sqrt(p*(1-p)/N),w)
        ch=[]
        for bs,(wl,w) in sorted(C.items(),key=lambda t:-t[1][0]):
            if any((w&u).sum()>.6*min(w.sum(),u.sum()) for u in ch):continue
            ch.append(w);o,r=w&(s<2019),w&(s>=2019)
            LIB.append({'marche':code,'cote_de':lo,'cote_a':hi[lo],'conditions':[[nm[i][0],nm[i][1],round(float(nm[i][2]),4)] for i in bs],'avant':[int(YF[m][o].sum()),int(o.sum())],'recent':[int(YF[m][r].sum()),int(r.sum())],'plancher':round(float(wl),4),'normal':round(float(YF[m][z&(s>=2019)].mean()),4)})
            if len(ch)>=3:break
LIB.sort(key=lambda q:(q['cote_de'],-q['plancher']))
for i,q in enumerate(LIB,1):q['id']=i
P=[[int(v) for v in r] for r in po.powers_]
os.makedirs('/tmp/w/repo/moteur_opportunites',exist_ok=True)
json.dump({'puissances':P,'marches':MOD},open('/tmp/w/repo/moteur_opportunites/chances.json','w'),separators=(',',':'))
lg=',\n'.join(json.dumps({'id':q['id'],**{k:v for k,v in q.items() if k!='id'}},ensure_ascii=False) for q in LIB)
open('/tmp/w/repo/moteur_opportunites/scenarios.json','w').write('{"version":"2027-01-01a","source":"Football-Data, 121 847 matchs, 2005-2026 (etudes/opportunites_2027_01)","matchs_historiques":%d,"derniere_saison_decouverte":2018,"gain_min":0.03,"n_min_lieu":4,"n_min_equipe":6,"n_min_championnat":30,"scenarios":[\n%s\n]}\n'%(len(F),lg))
print(len(LIB),len(P));print(LIB[0]);
