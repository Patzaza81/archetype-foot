import sys,os,pickle,collections
sys.path.insert(0,'/home/claude/archetype-foot'); os.chdir('/home/claude/archetype-foot')
exec(open('/tmp/comp/conv.py').read())
from moteur_sigma import suivi as SS, regle as SR
arch=ADT.lire_archive(ADT.DOSSIER,None,None)
Pm=TR.charger(); champ,passe=TR.Championnats(arch,Pm['championnat_min_matchs']),TR.signaux_passes(arch,Pm)
ps=SR.charger_parametres()
M={m['match_id']:m for m in SS.charger_matchs(avec_futurs=True)}
rows=[]
for mid,x in arch.items():
    s=x.get('score') or {}
    jour=str(x.get('date'))
    joue=s.get('buts_dom') is not None
    if not joue and jour<'2026-12-18': continue
    e=TR.evaluer(x,champ,passe,Pm)
    if not e or not e.get('mesures'): continue
    r=dict(mid=mid,jour=jour,dom=x.get('domicile'),ext=x.get('exterieur'),comp=x.get('competition'),heure=x.get('heure_cameroun'),
           mes=e['mesures'],tri=(e['pari']['marche'],e['pari']['palier'],e['pari']['cote']) if e.get('pari') else None,
           h=int(s['buts_dom']) if joue else None,a=int(s['buts_ext']) if joue else None,
           of=[(f'{g}|{i}',c) for g,i,c,S in offres(x)])
    m=M.get(mid)
    if m:
        es=SR.evaluer(m.get('dom_matchs'),m.get('ext_matchs'),m['jour'],m.get('cotes'),ps)
        if es['statut']=='retenu': r['sig']=(es['marche'],es['cote'])
    rows.append(r)
pickle.dump(rows,open('/tmp/scen/rows.pkl','wb'))
print(len(rows),sum(1 for r in rows if r['h'] is not None),sum(1 for r in rows if r.get('sig')),sum(1 for r in rows if r['tri']))
