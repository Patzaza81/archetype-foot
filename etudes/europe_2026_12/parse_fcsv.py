# footballcsv/europe-champions-league (Ligue des champions et qualifications) 1999-00 à 2010-11 : réchauffement de l'Elo avant openfootball.
import csv, glob, re, json, datetime as dt
out = []
for f in sorted(glob.glob('sources/fcsv/*/champs.csv')):
    saison = f.split('/')[-2]
    if not ('1999-00' <= saison <= '2010-11'): continue
    for r in csv.DictReader(open(f, encoding='utf-8')):
        m = re.search(r'(\d{1,2}) ([A-Z][a-z]{2}) (\d{4})', r['Date']); s = re.match(r'(\d+)-(\d+)', r['FT'] or '')
        if not m or not s: continue
        d = dt.datetime.strptime(f'{m[1]} {m[2]} {m[3]}', '%d %b %Y').date().isoformat()
        eq = lambda x: (re.sub(r'\s*›.*$', '', x).strip(), (re.search(r'›\s*([A-Z]{3})', x) or [None, None])[1])
        (h, ph), (a, pa) = eq(r['Team 1']), eq(r['Team 2']); ht = re.match(r'(\d+)-(\d+)', r['HT'] or '')
        out.append(dict(source='footballcsv/europe-champions-league', saison=saison, competition='ldc' if r['Stage'] != 'Qualifying' else 'ldc_q',
                        tour=r['Round'], date=d, heure=None, domicile=h, pays_dom=ph, exterieur=a, pays_ext=pa, neutre=r['Round'].startswith('Final'),
                        h=int(s[1]), a=int(s[2]), ht=[int(ht[1]), int(ht[2])] if ht else None, prolongation=bool(r['ET']), tab=bool(r['P'])))
json.dump(out, open('fcsv_matchs.json', 'w'), ensure_ascii=False)
print(len(out), sorted({o['pays_dom'] for o in out})[:60])
of = json.load(open('of_matchs.json')); a = {o['domicile'] for o in out}; b = {o['domicile'] for o in of}
print('noms communs', len(a & b), 'sur', len(a), '|', sorted(a & b)[:15]); print('openfootball pays', sorted({o['pays_dom'] for o in of})[:60])
