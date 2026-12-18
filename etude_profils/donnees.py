"""Jeu de données de la saison (archive de test ARCHETYPE Foot) : une ligne par match terminé, uniquement des mesures connues AVANT le coup d'envoi."""
import sys, json, math
sys.path.insert(0, '.')
import archive_donnees_test as A
import pandas as pd, os
SORTIE = os.environ.get('SORTIE', '/tmp/etude_profils_ds.pkl')
from collections import defaultdict

import datetime as _dt
AUJ = sys.argv[1] if len(sys.argv) > 1 else (_dt.datetime.utcnow() + _dt.timedelta(hours=1)).date().isoformat()
M = A.lire_archive(A.DOSSIER, None, A.calendrier_collecte() if hasattr(A, 'calendrier_collecte') else None)

def stats(matchs, lieu):
    L = [x for x in matchs if lieu is None or x['domicile'] == lieu]
    n = len(L)
    if not n:
        return None
    gf = [x['buts_marques'] for x in L]; ga = [x['buts_encaisses'] for x in L]
    pts = [3 if a > b else 1 if a == b else 0 for a, b in zip(gf, ga)]
    return dict(n=n, GF=sum(gf)/n, GA=sum(ga)/n, V=sum(a > b for a, b in zip(gf, ga))/n, N=sum(a == b for a, b in zip(gf, ga))/n,
                D=sum(a < b for a, b in zip(gf, ga))/n, CS=sum(b == 0 for b in ga)/n, ZM=sum(a == 0 for a in gf)/n,
                M2=sum(a >= 2 for a in gf)/n, E2=sum(b >= 2 for b in ga)/n, O25=sum(a+b >= 3 for a, b in zip(gf, ga))/n,
                U35=sum(a+b <= 3 for a, b in zip(gf, ga))/n, BT=sum(a > 0 and b > 0 for a, b in zip(gf, ga))/n,
                PPG=sum(pts)/n, PTS=sum(pts), DIFF=(sum(gf)-sum(ga))/n)

def cote(c, grp, issue):
    try:
        v = (c or {}).get(grp, {}).get(issue)
        return float(v) if v and float(v) > 1 else None
    except (TypeError, ValueError):
        return None

lignes = []
for mid, m in M.items():
    s = m.get('score') or {}
    if not m.get('equipe_dom') or not m.get('equipe_ext'):
        continue
    if s.get('buts_dom') is None and not (A.a_venir_confirme(m) and m.get('date', '') >= AUJ):
        continue
    md, me = m['equipe_dom'].get('matchs') or [], m['equipe_ext'].get('matchs') or []
    hd, ae = stats(md, True), stats(me, False)
    if not hd or not ae or hd['n'] < 4 or ae['n'] < 4:
        continue
    td, te = stats(md, None), stats(me, None)
    r5d, r5e = stats(sorted(md, key=lambda x: x['date'])[-5:], None), stats(sorted(me, key=lambda x: x['date'])[-5:], None)
    c = m.get('cotes_betpawa') or {}
    l = dict(mid=mid, date=m['date'], ko=m.get('coup_d_envoi_utc'), comp=m['competition'], dom=m['domicile'], ext=m['exterieur'],
             h=int(s['buts_dom']) if s.get('buts_dom') is not None else None, a=int(s['buts_ext']) if s.get('buts_ext') is not None else None,
             heure=m.get('heure_cameroun'), cle_dom=(m['equipe_dom'].get('url_equipe') or m['domicile']), cle_ext=(m['equipe_ext'].get('url_equipe') or m['exterieur']))
    for k, v in hd.items(): l['h_' + k] = v          # équipe qui reçoit, matchs à domicile
    for k, v in ae.items(): l['a_' + k] = v          # équipe qui se déplace, matchs à l'extérieur
    for k in ('PPG', 'PTS', 'GF', 'GA', 'DIFF', 'n'):
        l['td_' + k] = td[k]; l['te_' + k] = te[k]   # toutes rencontres de la saison
    l['f5d_PPG'], l['f5e_PPG'] = r5d['PPG'], r5e['PPG']
    l['ecart_pts'] = td['PTS'] - te['PTS']
    l['ecart_ppg'] = td['PPG'] - te['PPG']
    l['ecart_ppg_lieu'] = hd['PPG'] - ae['PPG']
    l['att_dom'] = hd['GF'] + ae['GA']               # croisement : attaque domicile + défense extérieure
    l['att_ext'] = ae['GF'] + hd['GA']
    l['total_croise'] = l['att_dom'] + l['att_ext']
    l['ecart_croise'] = l['att_dom'] - l['att_ext']
    l['somme_marques'] = hd['GF'] + ae['GF']
    l['somme_encaisses'] = hd['GA'] + ae['GA']
    # xG Football-Data (quand l'assemblage les donne, matchs avant le jour)
    for side, cle, lieu in (('xh', 'equipe_dom', True), ('xa', 'equipe_ext', False)):
        am = [x for x in ((m.get('assemblage') or {}).get(cle) or {}).get('matchs') or [] if x.get('xg') is not None and x['domicile'] == lieu and x['date'] < m['date']]
        l[side + '_xg'] = sum(x['xg'] for x in am)/len(am) if len(am) >= 4 else math.nan
        l[side + '_xga'] = sum(x['xg_concede'] for x in am)/len(am) if len(am) >= 4 else math.nan
    # cotes BetPawa figées avant le match
    for nom, g, i in [('1', '1x2', '1'), ('N', '1x2', 'N'), ('2', '1x2', '2'), ('1N', 'double_chance', '1N'), ('N2', 'double_chance', 'N2'),
                      ('12', 'double_chance', '12'), ('btts_oui', 'btts', 'Oui'), ('btts_non', 'btts', 'Non'),
                      ('cs_dom_non', 'cages_inviolees_domicile', 'non'), ('cs_ext_non', 'cages_inviolees_exterieur', 'non')]:
        l['c_' + nom] = cote(c, g, i)
    for ln in ('0.5', '1.5', '2.5', '3.5', '4.5'):
        l[f'c_o{ln}'] = cote(c, f'over_under_{ln}', 'plus'); l[f'c_u{ln}'] = cote(c, f'over_under_{ln}', 'moins')
        l[f'c_ho{ln}'] = cote(c, f'over_under_domicile_{ln}', 'plus'); l[f'c_hu{ln}'] = cote(c, f'over_under_domicile_{ln}', 'moins')
        l[f'c_ao{ln}'] = cote(c, f'over_under_exterieur_{ln}', 'plus'); l[f'c_au{ln}'] = cote(c, f'over_under_exterieur_{ln}', 'moins')
        for dc in ('1N', 'N2', '12'):
            l[f'c_{dc}_o{ln}'] = cote(c, f'dc_total_{ln}', f'{dc}|plus'); l[f'c_{dc}_u{ln}'] = cote(c, f'dc_total_{ln}', f'{dc}|moins')
    for ln in ('0.5', '1.5', '2.5', '-0.5', '-1.5', '-2.5'):
        l[f'c_hcp{ln}_dom'] = cote(c, f'handicap_{ln}', 'domicile'); l[f'c_hcp{ln}_ext'] = cote(c, f'handicap_{ln}', 'exterieur')
    lignes.append(l)

df = pd.DataFrame(lignes).sort_values('date').reset_index(drop=True)
# moyennes du championnat calculées seulement avec ses matchs déjà joués (avant le jour du match)
moy, vh = [], []
hist = defaultdict(list)
for _, r in df.iterrows():
    H = [x for x in hist[r.comp] if x[0] < r.date]
    moy.append(sum(x[1] + x[2] for x in H)/len(H) if len(H) >= 10 else math.nan)
    vh.append(sum(x[1] > x[2] for x in H)/len(H) if len(H) >= 10 else math.nan)
    if r.h is not None and r.h == r.h: hist[r.comp].append((r.date, r.h, r.a))
df['ch_buts'] = moy; df['ch_vdom'] = vh
df.to_pickle(SORTIE)
print(len(df), df.date.min(), df.date.max(), df.comp.nunique(), 'xG dispo', df.xh_xg.notna().sum())
