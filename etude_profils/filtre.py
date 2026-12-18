"""Filtre quotidien ARCHETYPE Foot : chaque match à venir est passé dans les profils validés par l'étude (18/12/2026).
Trois niveaux : 1) profils de match (2 mesures croisées) ; 2) championnats réguliers ; 3) équipes fiables (signal confirmé au moins 4 fois).
Seuls les paris dont la cote BetPawa est connue et >= 1.26 sont proposés."""
import sys, os, json, math
sys.path.insert(0, '.')
import pandas as pd, numpy as np
import archive_donnees_test as A

DS = os.environ.get('SORTIE', '/tmp/etude_profils_ds.pkl')
df = pd.read_pickle(DS)
AUJ = sys.argv[1] if len(sys.argv) > 1 else df[df.h.isna()].date.min()
JOURS = int(sys.argv[2]) if len(sys.argv) > 2 else 3

# ---- 1) profils de match validés (réussite sur toute la saison, puis sur la période de contrôle jamais vue)
PROFILS = [
 ('Domicile marque au moins 1 but', 'c_ho0.5', lambda r: r.f5d_PPG >= 1.8 and r.ch_vdom >= 0.422, 'domicile à 9 pts ou plus sur ses 5 derniers, championnat où le domicile gagne 42 % ou plus', '87 % (94 matchs), 85 % sur la période de contrôle', 85),
 ('Plus de 1,5 buts', 'c_o1.5', lambda r: r.a_GF >= 1.5 and r.f5d_PPG <= 1.2, "l'extérieur marque 1,5 but ou plus par match dehors, domicile à 6 pts ou moins sur ses 5 derniers", '85 % (150), 80 % en contrôle', 80),
 ('Moins de 3,5 buts', 'c_u3.5', lambda r: r.h_CS <= 0.143 and r.total_croise <= 5.25, 'domicile presque jamais sans encaisser chez lui, total croisé de 5,25 ou moins', '84 % (141), 81 % en contrôle', 81),
 ('Moins de 3,5 buts', 'c_u3.5', lambda r: r.h_D >= 0.4 and r.f5d_PPG >= 2.0, 'domicile perd 40 % ou plus chez lui mais a pris 10 pts ou plus sur ses 5 derniers', '84 % (93), 90 % en contrôle', 90),
 ("L'extérieur marque moins de 1,5 but", 'c_au1.5', lambda r: r.a_DIFF <= -1.0 and r.somme_encaisses <= 2.967, "l'extérieur a −1 but de différence par match dehors, les deux défenses solides à leur lieu", '81 % (94), 80 % en contrôle', 80),
 ('Domicile ou nul + moins de 4,5 buts', 'c_1N_u4.5', lambda r: r.td_DIFF >= -0.417 and r.att_ext <= 1.5, "attaque de l'extérieur dehors + défense du domicile chez lui : 1,5 ou moins", '79 % (154), 77 % en contrôle', 77),
 ('Domicile ou nul', 'c_1N', lambda r: r.a_GA >= 1.833 and r.td_DIFF >= -0.077, "l'extérieur encaisse 1,83 but ou plus par match dehors, domicile à différence de buts positive ou nulle", '77 % (198), 78 % en contrôle', 78),
 ('Le domicile marque moins de 1,5 but', 'c_hu1.5', lambda r: r.td_DIFF <= -0.609 and r.ch_buts <= 2.667, 'domicile à −0,6 but de différence par match, championnat à 2,67 buts par match ou moins', '76 % (152), 82 % en contrôle', 82),
 ('Moins de 3,5 buts', 'c_u3.5', lambda r: r.a_GF <= 0.917 and r.a_V <= 0.125, "l'extérieur marque moins d'1 but par match dehors et y gagne une fois sur 8 au plus", '74 % (462), 75 % en contrôle', 75),
 ('Plus de 2,5 buts', 'c_o2.5', lambda r: r.h_O25 >= 0.8 and r.ecart_croise >= 2.167, 'matchs à 3 buts ou plus chez le domicile 80 % du temps, net avantage croisé du domicile', '73 % (103), 71 % en contrôle', 70),
 ('Extérieur ou nul + plus de 1,5 buts', 'c_N2_o1.5', lambda r: r.ecart_pts <= -12 and r.ch_vdom <= 0.562, "l'extérieur a 12 pts de plus ou davantage, championnat où le domicile gagne 56 % ou moins", '70 % (211), 71 % en contrôle', 71),
]
# ---- 2) championnats réguliers sur les trois périodes
LIGUES = {
 'Pologne : Ekstraklasa': [('Pas de nul', 'c_12', '87 % (46)', 86)],
 'Angleterre : Ligue Nationale': [('Pas de nul', 'c_12', '82 % (92)', 75)],
 'Pologne : 1. Ligue': [('Domicile ou nul', 'c_1N', '80 % (41)', 85)],
 'Pays-Bas : Eerste Divisie': [('Pas de nul + plus de 1,5 buts', 'c_12_o1.5', '80 % (55)', 84)],
 'Angleterre : League One': [('Moins de 3,5 buts', 'c_u3.5', '78 % (102)', 76)],
 'Autriche : Bundesliga': [('Plus de 2,5 buts', 'c_o2.5', '71 % (44)', 73)],
 'Angleterre : Championnat': [("L'extérieur marque moins de 1,5 but", 'c_au1.5', '69 % (120)', 69)],
}
# ---- 3) équipes fiables : signal actuel (80 % ou plus sur 5 matchs ou plus à son lieu) déjà confirmé à chaque fois, au moins 4 fois
exec(open(os.path.join(os.path.dirname(__file__), 'marches_equipe.py')).read())
M = A.lire_archive(A.DOSSIER, None, A.calendrier_collecte())
passe = {}
for mid, m in M.items():
    s = m.get('score') or {}
    if s.get('buts_dom') is None: continue
    h, a = int(s['buts_dom']), int(s['buts_ext'])
    for cle, lieu, MK, mm, ee in (('equipe_dom', True, MD, h, a), ('equipe_ext', False, ME, a, h)):
        eq = m.get(cle) or {}; hist = [x for x in eq.get('matchs') or [] if x['domicile'] == lieu]
        if len(hist) < 5: continue
        for nom, (f, _) in MK.items():
            k = sum(bool(f(x['buts_marques'], x['buts_encaisses'])) for x in hist)
            if k / len(hist) >= 0.8:
                passe.setdefault((eq.get('url_equipe'), lieu, nom), []).append((m['date'], bool(f(mm, ee))))

def cote_de(r, col):
    v = r.get(col); return float(v) if v is not None and v == v and v >= 1.26 else None

REJEU = os.environ.get('REJEU')
if REJEU:
    fut = df[(df.h.notna()) & (df.date >= REJEU)].copy()
else:
    fut = df[(df.h.isna()) & (df.date >= AUJ)].copy()
    fut = fut[fut.date < (pd.Timestamp(AUJ) + pd.Timedelta(days=JOURS)).strftime('%Y-%m-%d')]
sortie = []
for _, r in fut.sort_values(['date', 'heure']).iterrows():
    m = M.get(r.mid) or {}; paris = []
    for nom, col, cond, pourquoi, preuve, pc in PROFILS:
        try: ok = bool(cond(r))
        except Exception: ok = False
        c = cote_de(r, col)
        if ok and c: paris.append(dict(niveau='profil', marche=nom, cote=c, pourquoi=pourquoi, preuve=preuve, pc=pc))
    for nom, col, preuve, pc in LIGUES.get(r.comp, []):
        c = cote_de(r, col)
        if c: paris.append(dict(niveau='championnat', marche=nom, cote=c, pourquoi=f'{r.comp} : marché régulier toute la saison', preuve=preuve, pc=pc))
    c_b = m.get('cotes_betpawa') or {}
    for cle, lieu, MK, equipe in (('equipe_dom', True, MD, r.dom), ('equipe_ext', False, ME, r.ext)):
        eq = m.get(cle) or {}; hist = sorted([x for x in eq.get('matchs') or [] if x['domicile'] == lieu], key=lambda x: x['date'])
        if len(hist) < 5: continue
        for nom, (f, (g, i)) in MK.items():
            k = sum(bool(f(x['buts_marques'], x['buts_encaisses'])) for x in hist)
            if k / len(hist) < 0.8: continue
            P = passe.get((eq.get('url_equipe'), lieu, nom), [])
            P = [x for x in P if x[0] < r.date]
            if len(P) >= 4 and all(v for _, v in P):
                try: c = float(c_b.get(g, {}).get(i))
                except (TypeError, ValueError): c = None
                if c and c >= 1.26:
                    paris.append(dict(niveau='équipe fiable', marche=nom, cote=c, pourquoi=f"{equipe} : {k}/{len(hist)} {'à domicile' if lieu else 'à l’extérieur'}, signal confirmé {len(P)}/{len(P)} fois", preuve='seule : 65 % en contrôle, jamais proposée seule', pc=65))
    if paris:
        # un même marché trouvé par plusieurs niveaux = accord
        vus = {}
        for p in paris: vus.setdefault(p['marche'], []).append(p)
        # précision : 2 sources ou plus sur le même marché = 88 % en contrôle (43 paris) ; sinon celle de la source
        def niveau(v):
            if len(v) >= 2: return 88, 'Accord de sources'
            pc = v[0]['pc']; return pc, ('Fort' if pc >= 80 else 'Bon' if pc >= 75 else 'Faible')
        sortie.append(dict(mid=r.mid, ko=r.ko, h=None if r.h != r.h or r.h is None else int(r.h), a=None if r.a != r.a or r.a is None else int(r.a), date=r.date, heure=r.heure if isinstance(r.heure, str) else '', competition=r.comp, domicile=r.dom, exterieur=r.ext,
                           paris=[dict(marche=k, cote=v[0]['cote'], precision=niveau(v)[0], palier=niveau(v)[1], niveaux=[x['niveau'] for x in v], raisons=[x['pourquoi'] for x in v], preuves=[x['preuve'] for x in v]) for k, v in vus.items()]))
json.dump(dict(genere_pour=AUJ, jours=JOURS, matchs=sortie), open(os.environ.get('JSON', '/tmp/etude_profils_selection.json'), 'w'), ensure_ascii=False, indent=1)
print(len(fut), 'matchs passés au filtre ;', len(sortie), 'retenus')
choix = []
for s in sortie:
    p = max(s['paris'], key=lambda p: (p['precision'], len(p['niveaux'])))   # un pari par match : le plus précis
    if p['palier'] in ('Accord de sources', 'Fort', 'Bon'): choix.append((s, p))
choix.sort(key=lambda x: (-x[1]['precision'], x[0]['date'], x[0]['heure'] or ''))
json.dump([dict(date=s['date'], heure=s['heure'], competition=s['competition'], domicile=s['domicile'], exterieur=s['exterieur'], **p) for s, p in choix],
          open(os.environ.get('JSON', '/tmp/etude_profils_selection.json').replace('.json', '_choix.json'), 'w'), ensure_ascii=False, indent=1)
print(len(choix), 'paris proposés (un par match, palier Bon ou mieux)')
for s, p in ([] if REJEU else choix):
    if True:
        print(f"{p['palier']} {p['precision']}% | {s['date']} {s['heure']} | {s['domicile']} – {s['exterieur']} | {s['competition']} | {p['marche']} @ {p['cote']} | {' / '.join(p['raisons'])}")

# ---- gel avant le coup d'envoi (registre en ajout seulement) et résumé du jour : pas en rejeu
if not REJEU:
    import datetime as dt
    maint = dt.datetime.now(dt.timezone.utc)
    J = os.path.join('data', 'etude_profils', 'journal.jsonl')
    deja = {}
    if os.path.exists(J):
        for l in open(J, encoding='utf-8'):
            if l.strip():
                x = json.loads(l); deja[x['match_id']] = x
    n = 0
    with open(J, 'a', encoding='utf-8') as f:
        for s_, p in choix:
            ko = s_.get('ko')
            if not ko or dt.datetime.fromisoformat(str(ko).replace('Z', '+00:00')) <= maint: continue      # jamais après le coup d'envoi
            ligne = dict(match_id=s_['mid'], date=s_['date'], heure=s_['heure'], coup_d_envoi_utc=ko, competition=s_['competition'], domicile=s_['domicile'],
                         exterieur=s_['exterieur'], marche=p['marche'], cote=p['cote'], palier=p['palier'], precision=p['precision'], raisons=p['raisons'])
            ancien = deja.get(s_['mid'])
            if ancien and all(ancien.get(k) == ligne[k] for k in ('marche', 'cote', 'palier')): continue
            f.write(json.dumps({**ligne, 'gele_le': maint.strftime('%Y-%m-%dT%H:%M:%SZ')}, ensure_ascii=False) + '\n'); n += 1
    print(n, 'paris gelés dans', J)
    md = [f"# Filtre de l'étude des profils — {AUJ} (+{JOURS - 1} jours)", '',
          "Précision mesurée sur la période jamais vue de l'étude (29/11-16/12) : Accord de sources 85-88 %, Fort 80-90 %, Bon 75-79 %.", '']
    for pal in ('Accord de sources', 'Fort', 'Bon'):
        L = [(s_, p) for s_, p in choix if p['palier'] == pal]
        if not L: continue
        md += [f'## {pal} ({len(L)})', '', '| Jour | Heure | Match | Pari | Cote | Précision | Pourquoi |', '|---|---|---|---|---|---|---|']
        for s_, p in sorted(L, key=lambda x: (x[0]['date'], x[0]['heure'])):
            md.append(f"| {s_['date'][8:]}/{s_['date'][5:7]} | {s_['heure']} | {s_['domicile']} – {s_['exterieur']} ({s_['competition']}) | {p['marche']} | {p['cote']} | {p['precision']} % | {' ; '.join(p['raisons'])} |")
        md.append('')
    open(os.path.join('data', 'etude_profils', f'selection_{AUJ}.md'), 'w', encoding='utf-8').write('\n'.join(md))
