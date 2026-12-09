"""Candidats de TOUS les moteurs rejouables sur la base de 20 saisons (cotes BetPawa reconstruites), au format du sélecteur.
Entrées (dossier AUDIT_DONNEES, voir etudes/audit_2026_12/README.md) : base.pkl, p_es.pkl (Sigma, Élites), p_verdict.pkl (Verdict), p_cat.pkl (Catégories).
Best sélection est recalculée à partir de Catégories avec la règle de la page (archetype_verif.js, calculerBestSelection) : marchés dans
l'ordre de MARCHES_BEST, pari valable (matrice non exclue, intervalle au-dessus de son seuil, pas « ne tient pas »), 5 meilleures notes
par jour et par marché, un seul pari par match. Omega et Sigma Europe n'ont pas de rejeu sur cette base (journaux réels seulement).
Sortie : candidats_rejeu.pkl et pronostics_rejeu.pkl."""
import os, sys, pickle, time
import pandas as pd
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(ICI, '..', '..'))
DONNEES = os.environ.get('AUDIT_DONNEES', os.path.join(ICI, '..', 'audit_2026_12', 'donnees')); SORTIE = os.environ.get('SELECTEUR_DONNEES', DONNEES)
from archetype_selector import candidats as K
t = time.time()
M = pickle.load(open(os.path.join(DONNEES, 'base.pkl'), 'rb'))
meta = [(f"fd{i}", m['jour'], int(m['saison']), m['competition'], (m['h'], m['a'])) for i, m in enumerate(M)]; del M
L = []
def ajoute(i, moteur, marche, cote, avis, gagne):
    mid, jour, sa, comp, _ = meta[i]; L.append((mid, jour, sa, comp, moteur, marche, None, cote, avis, gagne))
for mo, i, mk, c, g in pickle.load(open(os.path.join(DONNEES, 'p_es.pkl'), 'rb')):
    if c: ajoute(i, mo, mk, c, 'propose', g)
AV = {'TIENT': 'TIENT', 'TIENT AVEC RÉSERVE': 'RESERVE', 'NE TIENT PAS': 'CONTRE'}
for i, mk, c, v, f, g in pickle.load(open(os.path.join(DONNEES, 'p_verdict.pkl'), 'rb')):
    ajoute(i, 'Verdict', mk, c, AV[v], g)
CAT = pickle.load(open(os.path.join(DONNEES, 'p_cat.pkl'), 'rb'))
for d in CAT: ajoute(d['i'], 'Catégories', d['marche'], d['cote'], 'propose', d['gagne'])
# Best sélection
MB = [['total_plus_1.5'], ['1'], ['2'], ['1N'], ['N2'], ['dom_plus_0.5'], ['1N&total_plus_1.5', 'N2&total_plus_1.5'], ['1N&total_moins_4.5', 'N2&total_moins_4.5'], ['total_moins_3.5']]
B = pd.DataFrame([d for d in CAT if d['statut'] == 'actif' and d['note'] is not None and d['verdict'] != 'NE TIENT PAS' and d['taux_vu'] is not None and d['seuil'] is not None and d['taux_vu'] >= d['seuil']])
pris = set()
for marches in MB:
    x = B[B.marche.isin(marches)].sort_values(['note', 'taux', 'marge'], ascending=False)
    for jour, y in x.groupby('jour', sort=False):
        n = 0
        for r in y.itertuples():
            if n >= 5: break
            if r.i in pris: continue
            pris.add(r.i); n += 1; ajoute(r.i, 'Best sélection', r.marche, r.cote, 'propose', r.gagne)
print('candidats', len(L), round(time.time() - t), 's', flush=True)
C = K.table(pd.DataFrame(L, columns=K.COLONNES)); print('table', len(C), 'marchés inconnus', C.attrs['marches_inconnus'], round(time.time() - t), 's', flush=True)
C.to_pickle(os.path.join(SORTIE, 'candidats_rejeu.pkl'))
P = K.regrouper(C); print('pronostics', len(P), round(time.time() - t), 's', flush=True)
P.to_pickle(os.path.join(SORTIE, 'pronostics_rejeu.pkl'))
print(C.groupby('moteur').size().to_string())
