import pickle,sys,os,math,numpy as np
sys.path.insert(0,'/home/claude/archetype-foot'); os.chdir('/home/claude/archetype-foot')
import archive_donnees_test as ADT
rows=[r for r in pickle.load(open('/tmp/scen/rows.pkl','rb')) if r['h'] is not None]
Dfav={d['mid']:d['side'] for d in pickle.load(open('/tmp/scen/D.pkl','rb'))}
arch=ADT.lire_archive(ADT.DOSSIER,None,None)
def fair(g):
    if not g: return None
    v={k:1/float(c) for k,c in g.items() if c}; s=sum(v.values()); return {k:x/s for k,x in v.items()}
out=[]
for r in rows:
    cb=arch[r['mid']].get('cotes_betpawa') or {}
    dc=cb.get('double_chance') or {}
    if r['mid'] in Dfav: side,src=Dfav[r['mid']],'moteur'
    elif '1N' in dc and 'N2' in dc: side,src=('dom' if dc['1N']<=dc['N2'] else 'ext'),'betpawa'
    else: continue
    k='1N' if side=='dom' else 'N2'
    c={f'{L}_{s}':(cb.get(f'dc_total_{L}') or {}).get(f'{k}|{s}') for L,s in (('1.5','plus'),('2.5','plus'),('2.5','moins'),('3.5','moins'),('4.5','moins'))}
    f={}
    for L in ('1.5','2.5','3.5','4.5'):
        p=fair(cb.get(f'over_under_{L}')); f[f'p_plus_{L}']=p.get('plus') if p else np.nan
    p=fair(cb.get('1x2')); f['p_fav_gagne']=(p.get('1') if side=='dom' else p.get('2')) if p else np.nan; f['p_nul']=p.get('N') if p else np.nan
    p=fair(cb.get('btts')); f['p_btts']=p.get('Oui') if p else np.nan
    p12=fair(cb.get('1x2')); pdc=(1-(p12.get('2') if side=='dom' else p12.get('1'))) if p12 else np.nan
    for L,s in (('1.5','plus'),('2.5','plus'),('2.5','moins'),('3.5','moins'),('4.5','moins')):
        g=cb.get(f'dc_total_{L}') or {}; cp,cm=g.get(f'{k}|plus'),g.get(f'{k}|moins')
        f[f'p_dc_{L}_{s}']=pdc*((1/cp if s=='plus' else 1/cm)/(1/cp+1/cm)) if cp and cm and pdc==pdc else np.nan   # proba BetPawa sans marge
    m=r['mes']; F,A=('h','a') if side=='dom' else ('a','h')
    for q in ('GF','GA','V','N','D','CS','O25','PPG','DIFF'):
        f['fav_'+q]=m.get(f'{F}_{q}'); f['adv_'+q]=m.get(f'{A}_{q}')
    for q in ('total_croise','ch_buts','ch_vdom','somme_encaisses','att_dom','att_ext','ecart_croise'): f[q]=m.get(q)
    f['att_fav']=m['att_dom'] if side=='dom' else m['att_ext']; f['att_adv']=m['att_ext'] if side=='dom' else m['att_dom']
    hf,ha=(r['h'],r['a']) if side=='dom' else (r['a'],r['h'])
    out.append(dict(mid=r['mid'],jour=r['jour'],src=src,side=side,f=f,cotes=c,hf=hf,ha=ha,tot=hf+ha,comp=r['comp']))
pickle.dump(out,open('/tmp/buts/ds.pkl','wb'))
import collections; print(len(out),collections.Counter(o['src'] for o in out))
print(sum(1 for o in out if all(o['cotes'][k] for k in ('1.5','3.5','4.5') if False) ))
print({k:sum(1 for o in out if o['cotes'][k]) for k in out[0]['cotes']})
