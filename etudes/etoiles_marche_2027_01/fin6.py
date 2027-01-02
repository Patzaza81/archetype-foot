import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): from scen4 import *
CH['N2']=('N2','appris sur paris du moteur','3 conditions');CH['1N&total_moins_4.5']=('1N&total_moins_4.5','appris sur tous les matchs','note')
tot=[];rst=[]
for m in MS:
    P=page[m] if m not in SEL else (C[m]>=1.255)&(C[m]<1.355);A=np.where(P&(s>=2014))[0];i=np.concatenate([x[2] for x in R[CH[m]]]);r=np.setdiff1d(A,i)
    FN[m]=R[('FINAL',m,CH[m][1])][CH[m][2]];print(m,CH[m][1:],t(i,m),'reste',t(r,m),[(a,b,round(c,3)) for a,b,c in FN[m]])
    if m not in SEL: tot+=[(m,x) for x in i];rst+=[(m,x) for x in r]
a,n=f(tot);b,k=f(rst);print('total hors Selector',int(a),n,round(100*a/n,1),int(b),k,round(100*b/k,1))
pickle.dump((CH,FN),open('choix.pkl','wb'))
