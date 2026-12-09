# Étude du 09/12/2026 (2/2) : moteur Europe rejoué sur les coupes d'Europe 2006-2026 (historiques européens + Football-Data avant chaque match).
# Sortie : hist_T.pkl (une ligne par match et marché : probabilité moteur Europe p, championnat seul q, gagné).
import json, glob, pickle, collections, bisect, sys
AF='.'; sys.path.insert(0,AF)
from moteur_europe.model import build_model_europe
from moteur_europe.socle.markets import derive_markets
from moteur_europe.socle.model import score_matrix
from moteur_sigma_europe.regle import depuis_moteur_europe, gagne
import pandas as pd
exec(open('etudes/europe_2026_12/sigma_europe_historique_map.py').read().split("print(collections.Counter")[0])   # M, B, PAYS, norm, ALIAS
MAP=pickle.load(open('hist_map.pkl','rb'))
MAP.update({'NED|PSV':'PSV Eindhoven','ENG|Leeds United FC':'Leeds','GER|TSV 1860 Munchen':'Munich 1860','ESP|Celta Vigo':'Celta','SCO|Heart of Midlothian':'Hearts',
            'ITA|AC Chievo Verona':'Chievo','GER|Bor. Mönchengladbach':"M'gladbach",'GRE|AEK Athen':'AEK'})
# nom brut -> FD ; dom_id -> FD
ID={}
for m in M:
    for t,p,i in ((m['domicile'],m['pays_dom'],m['dom_id']),(m['exterieur'],m['pays_ext'],m['ext_id'])):
        v=MAP.get(f'{p}|{t}')
        if v: ID[i]=(p,v)
LG=collections.defaultdict(list)
for m in B:
    for p,ds in PAYS.items():
        if m['competition'] in ds:
            LG[(p,m['domicile'])].append((m['jour'],True,m['h'],m['a'])); LG[(p,m['exterieur'])].append((m['jour'],False,m['a'],m['h']))
for k in LG: LG[k].sort()
def hist(lst, jour, dom):
    i=bisect.bisect_left(lst,(jour,)); out=[x for x in lst[max(0,i-60):i] if x[1]==dom][-6:]
    return [{'date':d,'domicile':v,'buts_marques':g,'buts_encaisses':c} for d,v,g,c in out]
EU=collections.defaultdict(list)
M.sort(key=lambda m:m['date'])
R=[]; n_ok=0
for m in M:
    d=m['date']
    if not m['neutre'] and m['dom_id'] in ID and m['ext_id'] in ID and d>='2006-08-01':
        eu_d=[x for x in EU[m['dom_id']] if x['domicile']][-6:]; eu_e=[x for x in EU[m['ext_id']] if not x['domicile']][-6:]
        lg_d=hist(LG[ID[m['dom_id']]],d,True); lg_e=hist(LG[ID[m['ext_id']]],d,False)
        try:
            mod=build_model_europe(eu_d,eu_e,lg_d,lg_e); n_ok+=1
            P=derive_markets(mod,[-2,-1.5,-1,-0.5,0.5,1,1.5,2])
            import dataclasses
            lh,la=mod.diagnostics['lambda_championnat_seul']
            Q=derive_markets(dataclasses.replace(mod,score=score_matrix(lh,la)),[-2,-1.5,-1,-0.5,0.5,1,1.5,2])
            for k,p in P.items():
                c=depuis_moteur_europe(k)
                if c is None: continue
                R.append((m['saison'],d,m['competition'],m['dom_id'],m['ext_id'],c,p,Q[k],gagne(*c.split('|',1),m['h'],m['a'])))
        except ValueError: pass
    if not m['neutre']:
        EU[m['dom_id']].append({'date':d,'domicile':True,'buts_marques':m['h'],'buts_encaisses':m['a']})
        EU[m['ext_id']].append({'date':d,'domicile':False,'buts_marques':m['a'],'buts_encaisses':m['h']})
print('matchs évalués', n_ok)
T=pd.DataFrame(R,columns=['saison','date','comp','dom','ext','k','p','q','w'])
T.to_pickle('hist_T.pkl')
