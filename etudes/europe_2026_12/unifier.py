# Noms de clubs unifiés par pays : clé normalisée (accents, mots génériques retirés), puis rapprochement flou dans le même pays.
import json, re, unicodedata, difflib, collections
M = json.load(open('fcsv_matchs.json')) + json.load(open('of_matchs.json'))
GEN = {'fc','cf','ac','as','sc','afc','fk','sk','nk','cd','ud','sv','vfl','vfb','tsg','rsc','rc','ss','ssc','us','if','ik','bk','aik','ff','sl','sporting','club','de','da','do','del','la','le','1','04','05','1899','1900','1909','1846','pfk','sfk','jk','ks','mks','gks','fcsb','calcio','football','futbol','fútbol','kv','krc','kaa','rcd','real','sd','ca','cs','csd','ofk','hnk','gnk','pae','gs','apoel','osc','ogc','stade','olympique','borussia','bayer','hellas','vfr'}
KEEP = {'real','sporting','olympique','borussia','stade'}           # gardés si seuls
def cle(nom):
    s = unicodedata.normalize('NFKD', nom).encode('ascii', 'ignore').decode().lower()
    t = [w for w in re.findall(r'[a-z0-9]+', s)]
    u = [w for w in t if w not in GEN or w in KEEP and len(t) == 1]
    return ' '.join(u) or ' '.join(t)
ALIAS = {('ITA','FC Internazionale Milano'):'Inter',('ITA','Internazionale'):'Inter',('ITA','Atalanta BC'):'Atalanta',('ITA','Lazio Roma'):'SS Lazio',
 ('POR','Sport Lisboa e Benfica'):'SL Benfica',('POR','Sporting Clube de Portugal'):'Sporting CP',('POR','Sporting Clube de Braga'):'Sporting Braga',
 ('NED','Feyenoord Rotterdam'):'Feyenoord',('NED','PSV Eindhoven'):'PSV',('FRA','Olympique Lyon'):'Olympique Lyonnais',('FRA','Racing Club de Lens'):'RC Lens',
 ('TUR','Beşiktaş İstanbul JK'):'Beşiktaş',('TUR','Fenerbahçe İstanbul SK'):'Fenerbahçe',('TUR','Galatasaray İstanbul AŞ'):'Galatasaray',('TUR','Galatasaray SK'):'Galatasaray',
 ('GRE','Olympiakos Piraeus'):'Olympiacos',('GRE','PAE Olympiakos SFP'):'Olympiacos',('GRE','PAOK Saloniki'):'PAOK FC',('BEL','Royale Union Saint-Gilloise'):'Union Saint-Gilloise',
 ('CYP','Paphos FC'):'Pafos FC',('FRO','B36 Tórshavn'):'B36 Torshavn',('FRO','HB'):'HB Tórshavn',('FRO','NSI'):'NSÍ Runavík'}
INTERDIT = {('AND','FC Santa Coloma'),('AND','UE Santa Coloma'),('FRO','HB Tórshavn'),('FRO','B36 Tórshavn'),('FRO','B36 Torshavn')}
for m in M:
    for c in ('domicile','exterieur'):
        p = m['pays_dom' if c == 'domicile' else 'pays_ext']; m[c] = ALIAS.get((p, m[c]), m[c])
noms = collections.Counter()
for m in M:
    noms[(m['pays_dom'], m['domicile'])] += 1; noms[(m['pays_ext'], m['exterieur'])] += 1
groupes = {}                                            # (pays, clé) -> nom canonique (le plus récent / le plus fréquent)
canon = {}
par_pays = collections.defaultdict(dict)
for (p, n), c in sorted(noms.items(), key=lambda x: -x[1]):
    k = cle(n); cles = par_pays[p]
    if k in cles and (p, n) not in INTERDIT: canon[(p, n)] = cles[k]; continue
    proche = [] if (p, n) in INTERDIT else difflib.get_close_matches(k, list(cles), n=1, cutoff=0.86)
    if proche: canon[(p, n)] = cles[proche[0]]; cles[k] = cles[proche[0]]; continue
    cles[k] = n; canon[(p, n)] = n
for m in M:
    m['dom_id'] = f"{m['pays_dom']}|{canon[(m['pays_dom'], m['domicile'])]}"; m['ext_id'] = f"{m['pays_ext']}|{canon[(m['pays_ext'], m['exterieur'])]}"
fusion = collections.defaultdict(set)
for (p, n), c in canon.items(): fusion[f'{p}|{c}'].add(n)
mult = {k: sorted(v) for k, v in fusion.items() if len(v) > 1}
print('équipes distinctes', len(fusion), '| noms fusionnés', len(mult))
for k in list(mult)[:40]: print(' ', k, '<-', mult[k])
M.sort(key=lambda m: (m['date'], m['competition']))
json.dump(M, open('coupes_unifiees.json', 'w'), ensure_ascii=False)
json.dump(mult, open('fusions.json', 'w'), ensure_ascii=False, indent=0)
