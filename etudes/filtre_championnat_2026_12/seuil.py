import sys,os,collections
sys.path.insert(0,'/home/claude/archetype-foot'); os.chdir('/home/claude/archetype-foot')
import verif_pronostic as V, p1_page_donnees as P, filtre_championnat as FC
SC=P.scores('data/archive_test'); cfg=FC.config()
etat={}
for r in V.lire_journal(V.JOURNAL_SELECTIONS): etat[(r['match_id'],r['selection'])]=r
vus={}; info={}
for (mid,sel),r in etat.items():
    if mid not in SC: continue
    for p in r['paris']:
        if not FC.type_marche(p['marche']): continue
        k=(mid,p['marche'])
        if k in vus: vus[k][1].add(sel); continue
        if mid not in info: info[mid]=FC.pour_match(mid,cfg={**cfg,'matchs_min':30})
        h,a=SC[mid]['buts_dom'],SC[mid]['buts_ext']
        vus[k]=[dict(jour=r['date'],marche=p['marche'],seul=p['marche']=='total_moins_3.5',moy=(info[mid] or {}).get('moyenne'),comp=(info[mid] or {}).get('competition'),
                     g=bool(V.TABLE[min(h,V.CAP),min(a,V.CAP),V.IDX[p['marche']]])),{sel}]
L=[v[0] for v in vus.values()]
print(len(L),'paris moins de 3,5 distincts (match, marché), du',min(l['jour'] for l in L),'au',max(l['jour'] for l in L), '| sans moyenne:',sum(l['moy'] is None for l in L))
mid_j=sorted({l['jour'] for l in L})[len({l['jour'] for l in L})//2]
for fam,F in (('seul',lambda l:l['seul']),('combinés',lambda l:not l['seul']),('tous',lambda l:True)):
    E=[l for l in L if F(l) and l['moy'] is not None]
    g=sum(l['g'] for l in E); print(f'\n== {fam} : {g}/{len(E)} {g/len(E):.1%} sans filtre')
    for s in (2.6,2.7,2.8,2.9,3.0,3.1,3.2,3.3):
        K=[l for l in E if l['moy']<s]; X=[l for l in E if l['moy']>=s]
        h1=[l for l in X if l['jour']<mid_j]; h2=[l for l in X if l['jour']>=mid_j]
        r=lambda Z:f"{sum(z['g'] for z in Z)}/{len(Z)} {sum(z['g'] for z in Z)/len(Z):.0%}" if Z else '-'
        print(f'  seuil {s}: gardés {r(K)} | écartés {r(X)} (1re moitié {r(h1)}, 2e {r(h2)})')
print('\n== championnats écartés au seuil 3,0 (réel)')
c=collections.defaultdict(lambda:[0,0,[]])
for l in L:
    if l['moy'] is not None and l['moy']>=3.0: v=c[l['comp']]; v[0]+=1; v[1]+=l['g']; v[2].append(l['moy'])
for k,v in sorted(c.items(),key=lambda z:-z[1][0]): print(f'  {k}: {v[1]}/{v[0]} (moyenne {min(v[2]):.2f}-{max(v[2]):.2f})')
