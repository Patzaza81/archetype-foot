import pickle,collections,sys,os
sys.path.insert(0,'/home/claude/archetype-foot'); os.chdir('/home/claude/archetype-foot')
import archive_donnees_test as ADT
from moteur_trident import sigma as TS, regle as R
P=R.charger()['trident_sigma']
rows=pickle.load(open('/tmp/scen/rows.pkl','rb'))
arch=ADT.lire_archive(ADT.DOSSIER,None,None)
agg=collections.defaultdict(lambda:collections.defaultdict(lambda:[0,0]))
for r in rows:
    if r['h'] is None: continue
    picks=[]
    if r.get('sig'): picks.append(('Sigma',r['sig'][0],TS.ensemble_sigma(r['sig'][0])))
    if r['tri']: picks.append(('Trident',r['tri'][0],TS.ensemble_trident(r['tri'][0])))
    x=arch[r['mid']]
    for p in TS.evaluer(x,picks,r['mes'],P):
        per='P1' if r['jour']<='2026-11-07' else 'P2' if r['jour']<='2026-11-28' else 'P3'
        a=agg[p['scenario']][per]; a[0]+=1; a[1]+=TS.gagne(p,r['h'],r['a'])
for k in sorted(agg): print(k,{p:f'{v[1]}/{v[0]}' for p,v in sorted(agg[k].items())})
