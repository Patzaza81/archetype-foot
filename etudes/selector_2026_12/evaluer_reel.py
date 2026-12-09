"""Sélecteur sur le RÉEL : pronostics gelés avant le coup d'envoi dans les journaux des moteurs, vraies cotes BetPawa, scores réels du flux.
Deux tests chronologiques, sans chevauchement avec le rejeu (rejeu jusqu'au 03/09/2026, journaux depuis le 27/10/2026) :
 A. transfert : le modèle, la référence et le seuil appris sur le rejeu (cotes reconstruites) appliqués tels quels au réel ;
 B. réel seul : tout est réappris sur les journaux jusqu'au 22/11 (périodes = semaines), puis gelé et joué du 23/11 au dernier match réglé.
Sortie : resultats_reel.json (dossier de l'étude)."""
import os, sys, json
import numpy as np, pandas as pd
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(ICI, '..', '..'))
D = os.environ.get('SELECTEUR_DONNEES', os.path.join(ICI, 'donnees'))
from archetype_selector import candidats as K, sources as S
from archetype_selector.apprentissage import apprendre, vers_json
from archetype_selector.evaluation import comparer, combinaisons, resume, stabilite
from archetype_selector.modele import Modele
COUPURE = '2026-11-23'
F = S.flux(); C = K.table(S.journaux(F)); P = K.regrouper(C); P = P[P.gagne.notna()].copy()
semaine = pd.to_datetime(P.jour).dt.isocalendar(); P['saison'] = (semaine.year * 100 + semaine.week).astype(int)
out = {"pronostics_regles": len(P), "du": P.jour.min(), "au": P.jour.max(), "candidats_par_moteur": C.groupby('moteur').size().to_dict(),
       "pronostics_par_moteur_regles": {e: int(v.sum()) for e, v in K.presence(P).items()}}
# A. transfert du rejeu
mj = json.load(open(os.path.join(D, 'modele_rejeu.json'))); m = Modele.depuis_json(mj['modele'])
T = P.copy(); T['p'] = m.proba(T); T['seuil'] = mj['seuil']; Rj = pd.read_pickle(os.path.join(D, 'pronostics_rejeu.pkl'))
T['temoin'] = Modele(mj['modele']['lambda'], avec_moteurs=False).ajuster(Rj).proba(T); del Rj   # témoin « la cote seule » appris sur le rejeu
out['A_transfert'] = {"seuil": mj['seuil'], "reference": mj['reference'], "toute_la_periode": comparer(T)}
for lab, x in (("avant_coupure", T[T.jour < COUPURE]), ("apres_coupure", T[T.jour >= COUPURE])):
    out['A_transfert'][lab] = comparer(x)
# B. réel seul
A_ = P[P.jour < COUPURE]; B_ = P[P.jour >= COUPURE].copy()
per = sorted(A_.saison.unique()); val = [int(x) for x in per[-2:]]
R = apprendre(A_, val)
B_['p'] = R['modele'].proba(B_); B_['seuil'] = R['seuil']
tem = Modele(R['lambda'], avec_moteurs=False).ajuster(A_); B_['temoin'] = tem.proba(B_)
out['B_reel_seul'] = {**{k: v for k, v in vers_json(R, f'journaux réels jusqu\'au {COUPURE}').items()}, "test": comparer(B_),
                      "combinaisons_test": combinaisons(B_, 50)}
from archetype_selector.evaluation import retenus
S_ = retenus(B_)
out['B_reel_seul']['retenus_par_marche'] = stabilite(S_, 'canon', 20); out['B_reel_seul']['retenus_par_championnat'] = stabilite(S_, 'competition', 15)
out['B_reel_seul']['retenus_par_jour'] = {j: {"n": len(x), "gagnes": int(x.gagne.astype(int).sum())} for j, x in S_.groupby('jour')}
out['B_reel_seul']['jours_sans_selection'] = sorted(set(B_.jour) - set(S_.jour))
json.dump(out, open(os.path.join(ICI, 'resultats_reel.json'), 'w'), ensure_ascii=False, indent=1, default=str)
def ligne(nom, r): return f"{nom:22s} " + (f"{r['reussite']*100:5.1f}% sur {r['n']:5d} ({r['par_jour']}/jour) Wilson {r['wilson']*100:.1f}% cote {r['cote_moyenne']:.2f}" + (f" témoin {r['temoin']*100:.1f}%" if 'temoin' in r else '') if r.get('n') else 'aucun')
for titre, c in (("A. transfert du rejeu, après le 23/11", out['A_transfert']['apres_coupure']), ("B. réel seul, test après le 23/11", out['B_reel_seul']['test'])):
    print('\n==', titre); [print(ligne(k, v)) for k, v in c['seuls'].items()]
    print('mêmes matchs :'); [print(f"   {k:20s} {v['matchs_communs']} matchs | moteur {v['moteur'].get('reussite',0)*100:.1f}% | sélecteur {v['selecteur'].get('reussite',0)*100:.1f}%") for k, v in c['memes_matchs'].items()]
    print('même volume par jour :'); [print(f"   {k:20s} moteur {v['moteur'].get('reussite',0)*100:.1f}% ({v['moteur'].get('n')}) | sélecteur {v['selecteur_meme_volume'].get('reussite',0)*100:.1f}% ({v['selecteur_meme_volume'].get('n')})") for k, v in c['meme_volume_par_jour'].items()]
print('\nB : seuil', round(R['seuil'], 3), '| référence', R['reference'], round(R['reference_reussite'] * 100, 1), '| lambda', R['lambda'], '| jours sans sélection', len(out['B_reel_seul']['jours_sans_selection']))
