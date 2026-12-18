import sys,os,json,collections
sys.path.insert(0,'/home/claude/archetype-foot'); os.chdir('/home/claude/archetype-foot')
from datetime import datetime,timedelta
import verif_pronostic as V, verif_matrice as VM, p1_page_donnees as P, archive_donnees_test as A
SC=P.scores('data/archive_test'); MAT=VM.matrice_figee()
arch=A.lire_archive(A.DOSSIER,None,None)
etat={}
for r in V.lire_journal(V.JOURNAL_SELECTIONS):
    if r['selection']=='categories': etat[r['match_id']]=r
crit={}
for r in VM._lire(VM.CRITERES):
    if r.get('coup_d_envoi_utc') and r['enregistre_le']>=r['coup_d_envoi_utc']: continue
    crit[(r['match_id'],r['marche'])]=r
MARCHES=[('+1,5 buts',lambda m:m=='total_plus_1.5'),('Victoire domicile',lambda m:m=='1'),('Victoire extérieur',lambda m:m=='2'),('Double chance X1',lambda m:m=='1N'),
 ('Double chance X2',lambda m:m=='N2'),('Équipe à domicile marque',lambda m:m=='dom_plus_0.5'),('Double chance +1,5 buts',lambda m:m in('1N&total_plus_1.5','N2&total_plus_1.5')),
 ('Double chance -4,5 buts',lambda m:m in('1N&total_moins_4.5','N2&total_moins_4.5')),('Moins de 3,5 buts',lambda m:m=='total_moins_3.5')]
def jour(ko): return (datetime.fromisoformat(ko.replace('Z','+00:00'))+timedelta(hours=1)).date().isoformat()
C=[]
for mid,r in etat.items():
    ko=r.get('coup_d_envoi_utc') or (arch.get(mid) or {}).get('coup_d_envoi_utc')
    if not ko: continue
    comp=(arch.get(mid) or {}).get('competition')
    for p in r['paris']:
        if p.get('verdict')=='NE TIENT PAS': continue
        M=(MAT.get('marches') or {}).get(p['marche']) or {}
        if M.get('statut')=='exclu': continue
        cr=(crit.get((mid,p['marche'])) or {}).get('criteres') or {}
        nt=VM.noter(p['marche'],comp,cr,MAT) if M.get('statut')!='fixe' else None
        if nt: sc=nt['score']
        else:
            x=cr.get('xg'); sc=float(p.get('taux') or 0)+(0.04 if x==1 else -0.04 if x==0 else 0.01 if x==0.5 else 0)+(0.01 if p.get('verdict')=='TIENT' else 0)
        C.append(dict(mid=mid,jour=jour(ko),marche=p['marche'],cote=p['cote'],taux=p.get('taux') or 0,score=sc,comp=comp,note=nt and nt['note']))
def best(C):
    pris=set(); out=[]
    for nom,t in MARCHES:
        L=sorted([c for c in C if t(c['marche'])],key=lambda c:(-c['score'],-float(c['taux'])))
        pj=collections.Counter()
        for c in L:
            if pj[c['jour']]>=5 or c['mid'] in pris: continue
            pris.add(c['mid']); pj[c['jour']]+=1; out.append({**c,'best':nom,'rang':pj[c['jour']]})
    return out
B=best(C)
json.dump(B,open('/tmp/b3/best_rejeu.json','w'),ensure_ascii=False)
def st(L):
    L=[b for b in L if b['mid'] in SC]
    g=sum(V.CATALOGUE[b['marche']](SC[b['mid']]['buts_dom'],SC[b['mid']]['buts_ext']) for b in L); return g,len(L),sorted({b['jour'] for b in L})
for depuis in ('2026-11-25','2026-12-05'):
    print('== depuis',depuis)
    for nom,_ in MARCHES:
        g,n,j=st([b for b in B if b['best']==nom and b['jour']>=depuis])
        if n: print(f'  {nom}: {g}/{n} {g/n:.1%} ({j[0]} → {j[-1]})')
    g,n,j=st([b for b in B if b['jour']>=depuis]); print(f'  TOUT: {g}/{n} {g/n:.1%}')
    g,n,_=st([c for c in C if c['marche']=='total_moins_3.5' and c['jour']>=depuis]); print(f'  (Catégories, tous ses moins de 3,5 : {g}/{n} {g/n:.1%})')
# détail −3,5
for b in sorted([b for b in B if b['best']=='Moins de 3,5 buts' and b['jour']>='2026-12-05' and b['mid'] in SC],key=lambda b:b['jour']):
    x=arch[b['mid']]; s=SC[b['mid']]; print(b['jour'],b['rang'],x['domicile'],'-',x['exterieur'],f"{s['buts_dom']}-{s['buts_ext']}",b['cote'],'✓' if s['buts_dom']+s['buts_ext']<=3 else '✗')
