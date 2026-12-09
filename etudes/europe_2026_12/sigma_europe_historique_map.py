# Étude du 09/12/2026 (1/2) : appariement des clubs de coupe d'Europe (data/historique_europe) aux équipes Football-Data (11 pays).
# Entrée : rejeu/base.pkl (matchs de championnat Football-Data 2005-2026, construit hors dépôt pour le rejeu des moteurs). Sortie : hist_map.pkl.
import json, glob, pickle, collections, difflib, re, unicodedata
AF='.'
M=[m for f in sorted(glob.glob(AF+'/data/historique_europe/coupes/*.json')) for m in json.load(open(f))]
B=pickle.load(open('rejeu/base.pkl','rb'))
PAYS={'ENG':('E0','E1','E2'),'ESP':('SP1','SP2'),'ITA':('I1','I2'),'GER':('D1','D2'),'FRA':('F1','F2'),'NED':('N1',),'POR':('P1',),
      'BEL':('B1',),'TUR':('T1',),'GRE':('G1',),'SCO':('SC0','SC1','SC2')}
print(collections.Counter(m['pays_dom'] for m in M).most_common(25))
equipes=collections.defaultdict(set)
for m in B:
    for p,ds in PAYS.items():
        if m['competition'] in ds: equipes[p].update((m['domicile'],m['exterieur']))
def norm(s):
    s=unicodedata.normalize('NFKD',s).encode('ascii','ignore').decode().lower()
    s=re.sub(r'\b(fc|cf|ac|as|sc|afc|ssc|sv|vfl|vfb|tsg|rcd|rc|ud|cd|sd|ca|fk|sk|kv|krc|rsc|psv|bv|bsc|1\.|club|de|calcio|football|futbol|clube|sporting clube|sad|spa|1899|1846|04|05|07|09|1909|1910|1913|1907)\b',' ',s)
    s=re.sub(r'[^a-z ]',' ',s); return ' '.join(s.split())
ALIAS={'manchester united':'Man United','manchester city':'Man City','paris saint germain':'Paris SG','internazionale':'Inter','inter':'Inter',
 'bayern munchen':'Bayern Munich','bayern':'Bayern Munich','borussia dortmund':'Dortmund','borussia monchengladbach':"M'gladbach",'bayer leverkusen':'Leverkusen',
 'atletico madrid':'Ath Madrid','athletic bilbao':'Ath Bilbao','athletic':'Ath Bilbao','real sociedad':'Sociedad','olympique lyonnais':'Lyon','olympique marseille':'Marseille','olympique de marseille':'Marseille',
 'tottenham hotspur':'Tottenham','newcastle united':'Newcastle','west ham united':'West Ham','wolverhampton wanderers':'Wolves','eintracht frankfurt':'Ein Frankfurt',
 'sporting cp':'Sp Lisbon','sporting':'Sp Lisbon','benfica':'Benfica','porto':'Porto','braga':'Sp Braga','vitoria guimaraes':'Guimaraes','psv eindhoven':'PSV Eindhoven',
 'az alkmaar':'AZ Alkmaar','az':'AZ Alkmaar','ajax':'Ajax','feyenoord':'Feyenoord','celtic':'Celtic','rangers':'Rangers','galatasaray':'Galatasaray','fenerbahce':'Fenerbahce',
 'besiktas':'Besiktas','olympiacos':'Olympiakos','olympiakos':'Olympiakos','paok':'PAOK','aek athens':'AEK','panathinaikos':'Panathinaikos','club brugge':'Club Brugge',
 'anderlecht':'Anderlecht','standard liege':'Standard','genk':'Genk','gent':'Gent','union saint gilloise':'St. Gilloise','royale union saint gilloise':'St. Gilloise','milan':'Milan','roma':'Roma','lazio':'Lazio','napoli':'Napoli',
 'juventus':'Juventus','atalanta':'Atalanta','fiorentina':'Fiorentina','real madrid':'Real Madrid','barcelona':'Barcelona','sevilla':'Sevilla','valencia':'Valencia','villarreal':'Villarreal','real betis':'Betis','betis':'Betis',
 'rb leipzig':'RB Leipzig','schalke':'Schalke 04','hoffenheim':'Hoffenheim','wolfsburg':'Wolfsburg','stuttgart':'Stuttgart','werder bremen':'Werder Bremen','hertha':'Hertha','koln':'FC Koln','union berlin':'Union Berlin','freiburg':'Freiburg','mainz':'Mainz',
 'monaco':'Monaco','lille':'Lille','losc lille':'Lille','stade rennais':'Rennes','rennes':'Rennes','nice':'Nice','lens':'Lens','girondins bordeaux':'Bordeaux','bordeaux':'Bordeaux','saint etienne':'St Etienne','nantes':'Nantes','toulouse':'Toulouse','brest':'Brest','stade brestois':'Brest',
 'trabzonspor':'Trabzonspor','istanbul basaksehir':'Buyuksehyr','basaksehir':'Buyuksehyr','twente':'Twente','utrecht':'Utrecht','vitesse':'Vitesse','heerenveen':'Heerenveen','go ahead eagles':'Go Ahead Eagles'}
MAP={}; inc=collections.Counter()
for m in M:
    for t,p in ((m['domicile'],m['pays_dom']),(m['exterieur'],m['pays_ext'])):
        k=f'{p}|{t}'
        if k in MAP or p not in PAYS: continue
        n=norm(t); cands=equipes[p]
        r=ALIAS.get(n)
        if r not in cands:
            nc={norm(c):c for c in cands}
            g=difflib.get_close_matches(n,list(nc),1,0.75)
            r=nc[g[0]] if g else None
            if r is None:  # mot principal
                w=[x for x in n.split() if len(x)>3]
                hits=[c for nn,c in nc.items() if w and any(x in nn.split() for x in w)]
                r=hits[0] if len(hits)==1 else None
        MAP[k]=r
        if r is None: inc[k]+=1
print('clubs pays couverts', len(MAP), 'appariés', sum(v is not None for v in MAP.values()))
print('non appariés', list(inc)[:60])
import random; random.seed(1)
print(random.sample([(k,v) for k,v in MAP.items() if v],60))
pickle.dump(MAP,open('hist_map.pkl','wb'))
