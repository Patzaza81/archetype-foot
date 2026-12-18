import sys,os,pickle,collections
sys.path.insert(0,'/home/claude/archetype-foot'); os.chdir('/home/claude/archetype-foot')
import archive_donnees_test as ADT
arch=ADT.lire_archive(ADT.DOSSIER,None,None)
H=collections.defaultdict(dict)   # (competition, équipe) -> {date: (adv, gf, ga, dom, xg, xga)}
for x in arch.values():
    comp=x.get('competition')
    for cote in ('equipe_dom','equipe_ext'):
        nom=x['domicile'] if cote=='equipe_dom' else x['exterieur']
        for m in (x.get(cote) or {}).get('matchs') or []:
            if m.get('buts_marques') is None: continue
            H[(comp,nom)][m['date']]=(m.get('adversaire'),int(m['buts_marques']),int(m['buts_encaisses']),bool(m.get('domicile')),None,None)
        # xG de Football-Data quand il existe
        for m in ((x.get('assemblage') or {}).get(cote) or {}).get('matchs') or []:
            d=m.get('date'); e=H[(comp,nom)].get(d)
            if e and m.get('xg') is not None: H[(comp,nom)][d]=e[:4]+(m.get('xg'),m.get('xg_concede'))
print(len(H), sum(len(v) for v in H.values()), sum(1 for v in H.values() for e in v.values() if e[4] is not None))
pickle.dump(dict(H),open('/tmp/b2/H.pkl','wb'))
