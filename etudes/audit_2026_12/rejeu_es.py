import os; ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.join(ICI, '..', '..'); DONNEES = os.environ.get('AUDIT_DONNEES', os.path.join(ICI, 'donnees'))
import sys, pickle, time
sys.path.insert(0,RACINE)
import moteur_sigma.regle as SR, moteur_elites.suivi as ES, moteur_elites.regle as ER
M=pickle.load(open(os.path.join(DONNEES, 'base.pkl'),'rb'))
ps=SR.charger_parametres(); pe=ER.charger_parametres(); P=[]; t=time.time()
for i,m in enumerate(M):
    h,a=m['h'],m['a']
    e=SR.evaluer(m['dom_matchs'],m['ext_matchs'],m['jour'],m['cotes'],ps)
    if e['statut']=='retenu':
        k,s=e['marche'].split('|',1); P.append(('Sigma',i,e['marche'],e['cote'],SR.gagne(k,s,h,a)))
    e=ER.evaluer(m['dom_matchs'],m['ext_matchs'],m['jour'],ES.cote_domicile(m),pe)
    if e['statut']=='retenu': P.append(('Élites',i,'victoire_domicile',e['cote'],h>a))
    for mk,(cp,_) in ES.COMBINES.items():
        if cp in pe and ES.evaluer_combine(m,mk,pe)['statut']=='retenu': P.append(('Élites',i,mk,ES.COTE_COMBINE[mk](m),ES.MARCHES[mk]['gagne'](h,a)))
    for mk in pe.get('marches_regles') or {}:
        if mk in ES.MARCHES:
            e=ES.evaluer_regle(m,mk,pe)
            if e['statut']=='retenu': P.append(('Élites',i,mk,e['cote'],ES.MARCHES[mk]['gagne'](h,a)))
    if i%40000==0: print(i,len(P),round(time.time()-t),flush=True)
pickle.dump(P,open(os.path.join(DONNEES, 'p_es.pkl'),'wb')); print(len(P))
