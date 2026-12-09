"""Sélecteur sur le RÉEL : pronostics gelés avant le coup d'envoi dans les journaux des moteurs, vraies cotes BetPawa, scores réels du flux.

Contrôles appliqués à chaque entrée (archetype_selector.sources.journaux) : heure de gel et heure de coup d'envoi présentes,
gel strictement avant le coup d'envoi, chaîne d'empreintes intacte quand le journal en a une ; sinon l'entrée est rejetée (motif compté).
Omega et Sigma Europe sont NEUTRALISÉS (absents du rejeu, donc sans historique de calibration) : ils ne comptent ni dans l'accord,
ni dans les désaccords, ni dans la cote ; un pari proposé par eux seuls n'est jamais retenu. Best sélection n'a pas de journal gelé :
elle est absente de cette évaluation (signalé dans la sortie).

UNE SEULE validation sur le réel : A, le modèle, la référence et le seuil appris sur le rejeu (jusqu'au 03/09/2026) appliqués tels quels
aux journaux (depuis le 27/10/2026), sur toute la période. B (tout réappris sur les journaux jusqu'au 22/11, joué ensuite) porte sur
les MÊMES journées que la seconde moitié de A : c'est une variante de sensibilité, pas une seconde validation indépendante.
Sortie : resultats_reel.json (dossier de l'étude)."""
import os, sys, json, collections
import numpy as np, pandas as pd
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(ICI, '..', '..'))
D = os.environ.get('SELECTEUR_DONNEES', os.path.join(ICI, 'donnees'))
from archetype_selector import candidats as K, sources as S
from archetype_selector.apprentissage import apprendre, moteurs_calibres, vers_json
from archetype_selector.evaluation import comparer, combinaisons, resume, retenus, stabilite
from archetype_selector.modele import Modele
from archetype_selector.modele import wilson
from archetype_selector.selecteur import avis_marche, probas
COUPURE = '2026-11-23'

F = S.flux(); L, R = S.journaux(F); C = K.table(L)
mj = json.load(open(os.path.join(D, 'modele_rejeu.json'))); Rj = pd.read_pickle(os.path.join(D, 'pronostics_rejeu.pkl'))
val_rejeu = [int(x) for x in sorted(Rj.saison.unique())[-3:]]
CAL = mj.get('moteurs_calibres') or moteurs_calibres(Rj, val_rejeu)
P = K.regrouper(C, CAL); P = P[P.gagne.notna()].copy()
semaine = pd.to_datetime(P.jour).dt.isocalendar(); P['saison'] = (semaine.year * 100 + semaine.week).astype(int)


def jouable_avant_ko(mid, sig):
    """Dernier relevé BetPawa du flux pris avant le coup d'envoi : un marché équivalent y est-il coté au moins 1,26 ?"""
    x = F.get(mid) or {}; pr, ko = S.instant(x.get('cotes_prises_le')), S.instant(x.get('coup_d_envoi_utc'))
    if pr is None or ko is None or pr >= ko:
        return None
    c = S.meilleure_cote(x.get('cotes'), int(sig))
    return c is not None and c >= K.COTE_MIN - 1e-9


P['jouable_releve'] = [jouable_avant_ko(m, s) for m, s in zip(P.match, P.sig)]
nc = C[~C.moteur.isin(CAL) & (C.avis != 'CONTRE') & (C.cote >= K.COTE_MIN - 1e-9) & C.gagne.notna()].drop_duplicates(['match', 'moteur', 'sig'])
out = {"controles": {"entrees_acceptees": len(L), "entrees_rejetees": len(R),
                     "rejets_par_motif": {f"{m} | {r}": n for (m, r), n in collections.Counter((x['moteur'], x['motif']) for x in R).items()},
                     "paris_a_plusieurs_versions_gelees": int(sum(1 for x in L if x['versions'] > 1)),
                     "versions_gelees_lues": int(sum(x['versions'] for x in L)),
                     "chaines": {f: S.rupture_chaine(S._lignes(os.path.join(S.RACINE, 'data', 'verif_pronostics', f))) is None
                                 for f in ('journal.jsonl', 'journal_selections.jsonl')}},
       "best_selection": "ABSENTE : aucun journal gelé de Best sélection (journal_selections.jsonl ne garde ni la note de la matrice ni la catégorie "
                         "qu'elle utilise) ; elle n'est donc pas évaluée sur le réel. Au classement du jour, elle est recalculée et intégrée.",
       "moteurs_calibres": CAL, "moteurs_neutralises": [m for m in K.MOTEURS if m not in CAL],
       "moteurs_neutralises_seuls": {m: resume(x) for m, x in nc.groupby('moteur')},
       "pronostics_regles": len(P), "pronostics_non_eligibles": int((~P.eligible).sum()), "du": P.jour.min(), "au": P.jour.max(),
       "candidats_par_moteur": C.groupby('moteur').size().to_dict(),
       "pronostics_par_moteur_regles": {e: int(v.sum()) for e, v in K.presence(P).items()}}

# A. LA validation : transfert du rejeu sur toute la période réelle
m = Modele.depuis_json(mj['modele']); CTL = mj.get('controle_marches')
T = P.copy()
if CTL:   # contrôle par marché gelé avant la période (historique hors échantillon du rejeu) : marché suspendu écarté si la suspension est active
    T['eligible'] = T.eligible.astype(bool).values & np.array([avis_marche(c, CTL, bool(mj.get('suspension_marches_active', False)))[1] is None for c in T.canon])
T['p'] = probas(T, m); T['seuil'] = mj['seuil']
T['temoin'] = Modele(mj['modele']['lambda'], avec_moteurs=False).ajuster(Rj).proba(T); del Rj   # témoin « la cote seule » appris sur le rejeu
SA = retenus(T)
out['A_validation'] = {"seuil": mj['seuil'], "reference": mj['reference'], "toute_la_periode": comparer(T),
                       "retenus_jouables_au_dernier_releve": {"verifiables": int(SA.jouable_releve.notna().sum()),
                                                              "jouables": int((SA.jouable_releve == True).sum()),  # noqa: E712
                                                              "reussite_des_jouables": resume(SA[SA.jouable_releve == True], False)},  # noqa: E712
                       "retenus_par_marche": stabilite(SA, 'canon', 20),
                       "retenus_par_marche_tous": {c: {"n": len(x), "reussite": round(float(x.gagne.astype(float).mean()), 4),
                                                       "wilson": round(wilson(x.gagne.astype(float).sum(), len(x)), 4),
                                                       "calibration_du_marche_rejeu": (CTL or {}).get(c, {}).get('statut', 'sans historique')}
                                                   for c, x in sorted(SA.groupby('canon'), key=lambda kv: -len(kv[1]))},
                       "retenus_selon_calibration_du_marche": {st: resume(x, False) for st, x in
                                                               SA.assign(st=SA.canon.map(lambda c: (CTL or {}).get(c, {}).get('statut', 'sans historique'))).groupby('st')}, "retenus_par_championnat": stabilite(SA, 'competition', 15),
                       "jours_sans_selection": sorted(set(T.jour) - set(SA.jour)),
                       "detail_descriptif": {"avant_23_11": comparer(T[T.jour < COUPURE])['seuls']['Sélecteur'],
                                             "depuis_23_11": comparer(T[T.jour >= COUPURE])['seuls']['Sélecteur']}}
# B. variante de sensibilité (mêmes journées que la seconde moitié de A) : tout réappris sur les journaux d'avant le 23/11
# moteurs calibrés pour B : ceux du rejeu qui ont aussi un historique réel dans chacune des semaines de validation (même règle)
Ptous = K.regrouper(C); Ptous = Ptous[Ptous.gagne.notna()].copy()
Ptous['saison'] = (lambda w: (w.year * 100 + w.week).astype(int))(pd.to_datetime(Ptous.jour).dt.isocalendar())
per = sorted(P[P.jour < COUPURE].saison.unique()); val = [int(x) for x in per[-2:]]
CAL_B = [x for x in CAL if x in moteurs_calibres(Ptous[Ptous.jour < COUPURE], val)]
PB = K.regrouper(C, CAL_B); PB = PB[PB.gagne.notna()].copy()
PB['saison'] = (lambda w: (w.year * 100 + w.week).astype(int))(pd.to_datetime(PB.jour).dt.isocalendar())
A_ = PB[PB.jour < COUPURE]; B_ = PB[PB.jour >= COUPURE].copy()
RB = apprendre(A_, val)
B_['p'] = probas(B_, RB['modele']); B_['seuil'] = RB['seuil']
B_['temoin'] = Modele(RB['lambda'], avec_moteurs=False).ajuster(A_[A_.eligible]).proba(B_)
out['B_sensibilite'] = {"nature": "variante de sensibilité sur les mêmes journées que A depuis le 23/11 : pas une validation indépendante",
                        "moteurs_calibres_B": CAL_B,
                        **{k: v for k, v in vers_json(RB, f'journaux réels jusqu\'au {COUPURE}').items() if k != 'modele'},
                        "test": comparer(B_)['seuls']['Sélecteur'], "A_memes_journees": out['A_validation']['detail_descriptif']['depuis_23_11'],
                        "combinaisons_test": combinaisons(B_, 50)}
json.dump(out, open(os.path.join(ICI, 'resultats_reel.json'), 'w'), ensure_ascii=False, indent=1, default=str)


def ligne(nom, r):
    return f"{nom:22s} " + (f"{r['reussite']*100:5.1f}% sur {r['n']:5d} ({r['par_jour']}/jour) Wilson {r['wilson']*100:.1f}% cote {r['cote_moyenne']:.2f}"
                            + (f" IC95 {r['ic95_jours'][0]*100:.1f}-{r['ic95_jours'][1]*100:.1f}" if r.get('ic95_jours') else '')
                            + (f" témoin {r['temoin']*100:.1f}%" if 'temoin' in r else '') if r.get('n') else 'aucun')


c = out['A_validation']['toute_la_periode']
print('contrôles :', json.dumps(out['controles'], ensure_ascii=False)); print('Best sélection :', out['best_selection'])
print('\n== A. validation sur le réel (transfert du rejeu), toute la période'); [print(ligne(k, v)) for k, v in c['seuls'].items()]
print('neutralisés, seuls :'); [print(ligne(k, v)) for k, v in out['moteurs_neutralises_seuls'].items()]
print('mêmes matchs :'); [print(f"   {k:20s} {v['matchs_communs']} matchs | moteur {v['moteur'].get('reussite',0)*100:.1f}% | sélecteur {v['selecteur'].get('reussite',0)*100:.1f}%") for k, v in c['memes_matchs'].items()]
print('même volume par jour :'); [print(f"   {k:20s} moteur {v['moteur'].get('reussite',0)*100:.1f}% ({v['moteur'].get('n')}) | sélecteur {v['selecteur_meme_volume'].get('reussite',0)*100:.1f}% ({v['selecteur_meme_volume'].get('n')})") for k, v in c['meme_volume_par_jour'].items()]
print('par marché (réel) :'); [print(f"   {c:24s} {v['n']:4d} {v['reussite']*100:5.1f}% Wilson {v['wilson']*100:5.1f}% | calibration rejeu : {v['calibration_du_marche_rejeu']}") for c, v in out['A_validation']['retenus_par_marche_tous'].items()]
print('selon la calibration du marché :', {k: (v['n'], v['reussite']) for k, v in out['A_validation']['retenus_selon_calibration_du_marche'].items()})
print('retenus jouables au dernier relevé :', json.dumps(out['A_validation']['retenus_jouables_au_dernier_releve'], ensure_ascii=False))
print('A avant / depuis 23/11 :', ligne('', out['A_validation']['detail_descriptif']['avant_23_11']), '|', ligne('', out['A_validation']['detail_descriptif']['depuis_23_11']))
print('\n== B. sensibilité (mêmes journées que A depuis le 23/11) :', ligne('', out['B_sensibilite']['test']))
print('B : seuil', round(RB['seuil'], 3), '| référence', RB['reference'], round(RB['reference_reussite'] * 100, 1), '| lambda', RB['lambda'], '| calibrés', RB['moteurs_calibres'])
print('jours sans sélection (A) :', len(out['A_validation']['jours_sans_selection']))
