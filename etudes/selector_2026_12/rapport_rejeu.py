"""Résultats du rejeu saison par saison (wf_selecteur.pkl) : sélecteur contre chaque moteur seul (même période, mêmes matchs, même volume),
combinaisons de moteurs, stabilité par saison, championnat et marché, courbe volume/réussite. Périodes séparées selon la contamination
des paramètres des moteurs. Sortie : resultats_rejeu.json + résumé texte."""
import os, sys, json
import numpy as np, pandas as pd
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(ICI, '..', '..'))
D = os.environ.get('SELECTEUR_DONNEES', os.path.join(ICI, 'donnees'))
from archetype_selector.evaluation import comparer, combinaisons, resume, retenus, stabilite
from archetype_selector.selecteur import un_par_match
T = pd.read_pickle(os.path.join(D, 'wf_selecteur.pkl')); META = json.load(open(os.path.join(D, 'wf_meta.json')))
PERIODES = {"2011-16 (Catégories réglée dessus ; Sigma/Élites réglés après)": (2011, 2016),
            "2017-20 (aucun moteur rejoué réglé sur ces saisons)": (2017, 2020),
            "2021-25 (Sigma et Élites réglés sur ces saisons)": (2021, 2025)}
out = {"saisons_testees": [2011, 2025], "par_periode": {}, "meta": META}
out["toutes"] = comparer(T)
for lab, (a, b) in PERIODES.items():
    out["par_periode"][lab] = comparer(T[(T.saison >= a) & (T.saison <= b)])
S = retenus(T)
out["selecteur_par_saison"] = stabilite(S, 'saison', 1)
out["selecteur_par_championnat"] = stabilite(S, 'competition', 200)
out["selecteur_par_marche"] = stabilite(S, 'canon', 100)
out["selecteur_par_combinaison"] = stabilite(S, 'moteurs', 100)
out["combinaisons_tous_pronostics"] = combinaisons(T, 500)
U = un_par_match(T, T.p.values); U['rang'] = U.groupby('jour').p.rank(ascending=False, method='first')
out["courbe_top_k_par_jour"] = [{"k": k, **resume(U[U.rang <= k], False)} for k in (1, 2, 3, 5, 8, 12, 20)]
# moteurs seuls par saison (stabilité)
from archetype_selector.selecteur import moteurs_seuls
out["moteurs_par_saison"] = {e: stabilite(x, 'saison', 1) for e, x in moteurs_seuls(T).items()}
json.dump(out, open(os.path.join(ICI, 'resultats_rejeu.json'), 'w'), ensure_ascii=False, indent=1, default=str)
def l(nom, r): return f"{nom:16s} " + (f"{r['reussite']*100:5.1f}% sur {r['n']:6d} ({r['par_jour']:5.1f}/jour) Wilson {r['wilson']*100:.1f}% cote {r['cote_moyenne']:.2f} témoin {r.get('temoin', float('nan'))*100:.1f}% écart {r.get('ecart_temoin', float('nan'))*100:+.1f}" if r.get('n') else 'aucun')
for lab, c in [("TOUTES 2011-25", out["toutes"])] + list(out["par_periode"].items()):
    print('\n==', lab); [print(l(k, v)) for k, v in c['seuls'].items()]
    print(' mêmes matchs :'); [print(f"   {k:16s} {v['matchs_communs']:6d} | moteur {v['moteur'].get('reussite',0)*100:.1f}% | sélecteur {v['selecteur'].get('reussite',0)*100:.1f}%") for k, v in c['memes_matchs'].items()]
    print(' même volume par jour :'); [print(f"   {k:16s} moteur {v['moteur'].get('reussite',0)*100:.1f}% ({v['moteur'].get('n')}) | sélecteur {v['selecteur_meme_volume'].get('reussite',0)*100:.1f}% ({v['selecteur_meme_volume'].get('n')})") for k, v in c['meme_volume_par_jour'].items()]
print('\nsélecteur par saison :', ' '.join(f"{r['saison']}:{r['reussite']*100:.1f}({r['n']})" for r in sorted(out['selecteur_par_saison'], key=lambda r: r['saison'])))
print('pire championnat (≥200) :', min(out['selecteur_par_championnat'], key=lambda r: r['reussite']))
print('marchés :', [(r['canon'], round(r['reussite']*100, 1), r['n']) for r in out['selecteur_par_marche'][:12]])
print('courbe top-k :', [(r['k'], round(r['reussite']*100, 1), r['par_jour']) for r in out['courbe_top_k_par_jour']])
print('combinaisons :'); [print(f"   {c['combinaison']:45s} {c['reussite']*100:5.1f}% ({c['n']}) cote {c['cote_moyenne']:.2f} écart témoin {c['ecart_temoin']*100:+.1f} | saisons positives {c['saisons_ecart_positif']}/{c['saisons']}") for c in out['combinaisons_tous_pronostics'][:16]]
