# openfootball/champions-league (football.txt) -> matchs normalisés : date, compétition, tour, équipes (+ pays), score 90 min, mi-temps, prolongation/tab.
import re, os, glob, json, datetime as dt
SRC = 'sources/ofcl'
COMP = {'cl': 'ldc', 'el': 'el', 'conf': 'ecl', 'clq': 'ldc_q', 'elq': 'el_q', 'confq': 'ecl_q'}
MOIS = {m: i for i, m in enumerate(['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'], 1)}
RX_DATE = re.compile(r'^\s*(Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+([A-Z][a-z]{2})\s+(\d{1,2})(?:\s+(\d{4}))?\s*$')
RX_M = re.compile(r'^\s*(?:(\d{1,2}[:.]\d{2})\s+)?(.+?)\s+\(([A-Z]{3})\)\s+v\s+(.+?)\s+\(([A-Z]{3})\)\s+(.*)$')
def score(s):
    s = s.strip()
    if 'awarded' in s or not s: return None
    m = re.search(r'a\.e\.t\.\s*\((\d+)-(\d+)(?:,\s*(\d+)-(\d+))?\)', s)
    if m:                                   # prolongation : 90 min = 1re parenthèse
        return dict(h=int(m[1]), a=int(m[2]), ht=[int(m[3]), int(m[4])] if m[3] else None, prolongation=True, tab='pen.' in s)
    m = re.match(r'^(\d+)-(\d+)(?:\s*\((\d+)-(\d+)\))?', s)
    if m: return dict(h=int(m[1]), a=int(m[2]), ht=[int(m[3]), int(m[4])] if m[3] else None, prolongation=False, tab=False)
    return None
out = []
for f in sorted(glob.glob(f'{SRC}/*/*.txt')):
    saison = f.split('/')[-2]; code = COMP.get(os.path.basename(f)[:-4]); y1 = int(saison[:4])
    if not code: continue
    tour, jour = None, None
    for line in open(f, encoding='utf-8'):
        if line.strip().startswith(('▪', '»')): tour = line.strip(' ▪»\n'); continue
        m = RX_DATE.match(line)
        if m:
            mo = MOIS[m[2]]; an = int(m[4]) if m[4] else (y1 if mo >= 7 else y1 + 1)
            jour = dt.date(an, mo, int(m[3])).isoformat(); continue
        m = RX_M.match(line.rstrip('\n'))
        if m and jour:
            sc = score(m[6])
            if sc is None: continue
            neutre = tour in ('Final', 'Finals, Final')
            out.append(dict(source='openfootball/champions-league', saison=saison, competition=code, tour=tour, date=jour, heure=m[1],
                            domicile=m[2].strip(), pays_dom=m[3], exterieur=m[4].strip(), pays_ext=m[5], neutre=neutre, **sc))
json.dump(out, open('of_matchs.json', 'w'), ensure_ascii=False)
import collections
c = collections.Counter((o['saison'], o['competition']) for o in out)
for k in sorted(c): print(k, c[k])
print('total', len(out), '| tours finale neutres', sum(o['neutre'] for o in out))
