import os; ICI = os.path.dirname(os.path.abspath(__file__)); RACINE = os.path.join(ICI, '..', '..'); DONNEES = os.environ.get('AUDIT_DONNEES', os.path.join(ICI, 'donnees'))
# Mesures Sigma (fonction de production SR.mesures) pour tous les matchs de la base de rejeu.
import sys, pickle, numpy as np, pandas as pd, time
sys.path.insert(0, RACINE)
import moteur_sigma.regle as SR
M = pickle.load(open(os.path.join(DONNEES, 'base.pkl'), 'rb'))
p = SR.charger_parametres(); FEAT = ['hM','hC','hV','hN','hD','hT2','hF2','hZ','hCS','aM','aC','aV','aN','aD','aT2','aF2','aZ','aCS','dM','dC','SM','TOT','pN','pO','p1']
R = []; t = time.time()
for i, m in enumerate(M):
    x = SR.mesures(m['dom_matchs'], m['ext_matchs'], m['jour'], m['cotes'], p)
    R.append([np.nan]*len(FEAT) if 'manque' in x else [x[f] for f in FEAT])
    if i % 40000 == 0: print(i, round(time.time()-t), flush=True)
F = pd.DataFrame(R, columns=FEAT)
F['saison'] = [int(m['saison']) for m in M]; F['jour'] = [m['jour'] for m in M]; F['h'] = [m['h'] for m in M]; F['a'] = [m['a'] for m in M]
F.to_pickle(os.path.join(DONNEES, 'F.pkl')); print('ok', F[FEAT[0]].notna().sum(), 'matchs mesurés sur', len(F))
