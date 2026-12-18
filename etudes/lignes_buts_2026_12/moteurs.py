import sys,os,json,collections
sys.path.insert(0,'/home/claude/archetype-foot'); os.chdir('/home/claude/archetype-foot')
from pathlib import Path
import verif_pronostic as V, p1_page_donnees as P
from moteur_sigma import regle as SR
from pat_selection import suivi as PS
SC=P.scores('data/archive_test')
def lire(p): return [json.loads(l) for l in open(p) if l.strip()]
def avant(gel,ko): return str(gel).replace('Z','+00:00')[:19] < str(ko).replace('Z','+00:00')[:19]
picks=[]   # (moteur, mid, jour, dc, ligne, gagné)
def norm_cat(m):
    """'1N&total_moins_4.5' -> ('1N','−4,5')"""
    if '&' not in m: return None
    d,t=m.split('&',1)
    if d not in('1N','N2','12') or not t.startswith('total_'): return None
    _,s,l=t.split('_'); return d,('+' if s=='plus' else '−')+l.replace('.',',')
def gagne_cat(m,h,a): return bool(V.TABLE[min(h,V.CAP),min(a,V.CAP),V.IDX[m]])
# Analyse Verdict (onglets gelés)
etat={}
for r in V.lire_journal(V.JOURNAL_SELECTIONS): etat[(r['match_id'],r['selection'])]=r
for (mid,sel),r in etat.items():
    if mid not in SC: continue
    for p in r['paris']:
        n=norm_cat(p['marche'])
        if n: picks.append((f'Verdict {sel}',mid,r['date'],*n,gagne_cat(p['marche'],SC[mid]['buts_dom'],SC[mid]['buts_ext'])))
# Élites
last={}
for l in lire('data/elites/journal.jsonl'):
    if l['type']!='pronostic': continue
    f=l['fiche']
    if avant(l['gele_le'],f['coup_d_envoi_utc']): last[(l['match_id'],l['marche'])]=f
for (mid,m),f in last.items():
    if mid not in SC or f.get('statut')!='retenu': continue
    if m=='dc_moins_4_5': m='1N&total_moins_4.5'
    n=norm_cat(m)
    if n: picks.append(('Élites',mid,f['jour'],*n,gagne_cat(m,SC[mid]['buts_dom'],SC[mid]['buts_ext'])))
# Megapower v2
last={}
for l in lire('data/megapower/journal_v2.jsonl'):
    if l['type']!='pronostic': continue
    f=l['fiche']
    if avant(l['gele_le'],f['coup_d_envoi_utc']): last[l['match_id']]=f
for mid,f in last.items():
    if mid not in SC: continue
    for p in f.get('paris') or []:
        n=norm_cat(p['marche']) if p['marche'] in V.IDX else None
        if n: picks.append(('Megapower',mid,f['jour'],*n,gagne_cat(p['marche'],SC[mid]['buts_dom'],SC[mid]['buts_ext'])))
# Pat sélection
PATM={'x1_moins45':('1N','−4,5'),'x1_plus15':('1N','+1,5'),'x2_moins45':('N2','−4,5'),'x2_plus15':('N2','+1,5')}
for var in ('buts','points','robustes','classement'):
    for mid,l in PS.derniers_pronostics(PS._lire(Path(f'data/pat_selection/{var}/journal.jsonl'))).items():
        f=l['fiche']
        if mid not in SC or f.get('statut')!='retenu': continue
        for p in f.get('paris') or []:
            if p['marche'] in PATM: picks.append((f'Pat {var}',mid,f['jour'],*PATM[p['marche']],PS.gagne(p['marche'],SC[mid]['buts_dom'],SC[mid]['buts_ext'])))
# Sigma
from moteur_sigma import suivi as SS
for mid,l in SS.derniers_pronostics(SS._lire(Path('data/sigma/journal.jsonl'))).items():
    f=l['fiche']
    if mid not in SC or f.get('statut')!='retenu' or not str(f.get('marche','')).startswith('dc_total'): continue
    g,d,s=f['marche'].split('|'); L=g.split('_')[-1]
    picks.append(('Sigma',mid,f['jour'],d,('+' if s=='plus' else '−')+L.replace('.',','),SR.gagne(g,f'{d}|{s}',SC[mid]['buts_dom'],SC[mid]['buts_ext'])))
json.dump(picks,open('/tmp/b3/picks.json','w'))
a=collections.defaultdict(lambda:[0,0]); b=collections.defaultdict(lambda:[0,0]); j=collections.defaultdict(set)
for m,mid,jour,d,L,w in picks:
    a[(m,L)][0]+=1; a[(m,L)][1]+=w; b[L][0]+=1; b[L][1]+=w; j[m].add(jour)
for k in sorted(a): print(k,f'{a[k][1]}/{a[k][0]} {a[k][1]/a[k][0]:.0%}', min(j[k[0]]),max(j[k[0]]))
print('TOUS',{k:f'{v[1]}/{v[0]} {v[1]/v[0]:.0%}' for k,v in sorted(b.items())})
