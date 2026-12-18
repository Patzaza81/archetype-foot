"""Bilan RÉEL du filtre : dernier gel de chaque match AVANT son coup d'envoi, matchs terminés seulement (règle de Patrick du 29/10/2026).
Usage : python -I etude_profils/bilan.py [depuis AAAA-MM-JJ]"""
import sys, json, os, datetime as dt
sys.path.insert(0, '.')
import p1_page_donnees as pd
R = {'Domicile marque au moins 1 but': lambda h, a: h >= 1, 'Domicile marque 1+': lambda h, a: h >= 1, 'Plus de 1,5 buts': lambda h, a: h + a >= 2,
     'Moins de 3,5 buts': lambda h, a: h + a <= 3, "L'extérieur marque moins de 1,5 but": lambda h, a: a <= 1, 'Extérieur marque moins de 1,5': lambda h, a: a <= 1,
     'Domicile ou nul + moins de 4,5 buts': lambda h, a: h >= a and h + a <= 4, 'Domicile ou nul': lambda h, a: h >= a, 'Le domicile marque moins de 1,5 but': lambda h, a: h <= 1,
     'Domicile marque moins de 1,5': lambda h, a: h <= 1, 'Plus de 2,5 buts': lambda h, a: h + a >= 3, 'Extérieur ou nul + plus de 1,5 buts': lambda h, a: h <= a and h + a >= 2,
     'Pas de nul': lambda h, a: h != a, 'Pas de nul + plus de 1,5 buts': lambda h, a: h != a and h + a >= 2, 'Domicile marque 2+': lambda h, a: h >= 2,
     'Domicile marque moins de 2,5': lambda h, a: h <= 2, 'Cage du domicile touchée': lambda h, a: a >= 1, "Cage de l'extérieur touchée": lambda h, a: h >= 1,
     'Victoire domicile': lambda h, a: h > a, 'Victoire extérieur': lambda h, a: a > h, 'Extérieur ou nul': lambda h, a: h <= a, 'Moins de 2,5 buts': lambda h, a: h + a <= 2,
     'Moins de 4,5 buts': lambda h, a: h + a <= 4, 'Les deux marquent : oui': lambda h, a: h > 0 and a > 0, 'Les deux marquent : non': lambda h, a: h == 0 or a == 0,
     'Domicile +1,5': lambda h, a: h - a >= -1, 'Extérieur +1,5': lambda h, a: a - h >= -1, 'Extérieur marque 1+': lambda h, a: a >= 1, 'Extérieur marque 2+': lambda h, a: a >= 2,
     'Extérieur marque moins de 2,5': lambda h, a: a <= 2}
T = lambda s: dt.datetime.fromisoformat(str(s).replace('Z', '+00:00'))
depuis = sys.argv[1] if len(sys.argv) > 1 else ''
dernier = {}
for l in open(os.path.join('data', 'etude_profils', 'journal.jsonl'), encoding='utf-8'):
    if l.strip():
        x = json.loads(l)
        if T(x['gele_le']) < T(x['coup_d_envoi_utc']) and x['date'] >= depuis: dernier[x['match_id']] = x
S = pd.scores(os.path.join('data', 'archive_test')); out = {}
for mid, x in dernier.items():
    s = S.get(mid)
    if not s: continue
    g = R[x['marche']](s['buts_dom'], s['buts_ext'])
    for k in (x['palier'], 'Tous'):
        o = out.setdefault(k, [0, 0, 0.0, set()]); o[0] += 1; o[1] += g; o[2] += (x['cote'] - 1) if g else -1; o[3].add(x['date'])
for k, (n, g, r, j) in out.items():
    print(f"{k} : {g}/{n} paris gagnés = {100 * g / n:.1f} % ({n} matchs, du {min(j)} au {max(j)}) | rendement à mise égale {100 * r / n:+.1f} %")
if not out: print('aucun pari réglé pour le moment')
