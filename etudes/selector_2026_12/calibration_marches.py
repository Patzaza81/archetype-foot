"""Calibration PAR MARCHÉ contre calibration globale, en chronologique strict, sur le rejeu (wf_selecteur.pkl : probabilité hors échantillon
de chaque pronostic de chaque saison 2011-25, modèle appris sur les saisons d'avant).

Pour chaque saison testée Y (2014-25, pour disposer d'au moins trois saisons d'historique) :
  - historique de calibration = les pronostics hors échantillon des saisons 2011 à Y-1 (un par match) : rien de Y ni d'après ;
  - cible = la réussite de référence gelée avant Y (meilleur moteur seul, wf_meta.json) ;
  - variantes, toutes gelées avant Y puis appliquées à Y :
      G0  seuil global d'origine (calibration sur les 3 saisons de validation du pli) ;
      G   seuil global, calibration isotonique sur tout l'historique ;
      M   seuil PROPRE à chaque marché (calibration isotonique du marché), cible commune ; marché à calibration insuffisante : jamais retenu ;
      Mg  idem, mais marché à calibration insuffisante : seuil global G (signalé) ;
      R   cible PROPRE à chaque marché (meilleur moteur seul sur ce marché, borne de Wilson), seuil du marché ; insuffisant : G ;
      G0+garde  seuil global d'origine, plus le contrôle par marché retenu pour le sélecteur : marché suspendu si la borne haute à 95 %
          de la réussite de ses retenus passés est sous la cible, marché sans historique jamais retenu.
Mesures sur Y : réussite, volume, gagnants par jour, et marché par marché (n, réussite, Wilson, écart à la cible, marchés nettement
sous la cible) ; erreur de calibration par marché hors échantillon (réussite réelle du marché contre réussite annoncée par sa courbe).
Sortie : resultats_calibration_marches.json."""
import os, sys, json
import numpy as np, pandas as pd
ICI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(ICI, '..', '..'))
D = os.environ.get('SELECTEUR_DONNEES', os.path.join(ICI, 'donnees'))
from archetype_selector.candidats import presence
from archetype_selector.modele import wilson
from archetype_selector.selecteur import (N_MIN_MARCHE, calibration_par_marche, controle_marches, seuils_lignes, taux_calibre, un_par_match,
                                          apprendre_seuil)

W = pd.read_pickle(os.path.join(D, 'wf_selecteur.pkl')); META = json.load(open(os.path.join(D, 'wf_meta.json')))
W = W[W.gagne.notna()].copy(); W['g'] = W.gagne.astype(float)
TESTS = list(range(2014, 2026))


def cibles_par_marche(H: pd.DataFrame, n_min: int) -> dict:
    """Variante R : pour chaque marché assez fourni, la réussite du moteur seul le plus sûr (plus haute borne de Wilson) sur ce marché."""
    pr = presence(H); out = {}
    for m, idx in H.groupby('canon').groups.items():
        x = H.loc[idx]
        if len(x) < n_min:
            continue
        best = None
        for e, msk in pr.items():
            if e == 'Verdict RÉSERVE':
                continue
            y = x[msk[H.index.get_indexer(x.index)]]
            if len(y) >= 30:
                w = wilson(y.g.sum(), len(y))
                if best is None or w > best[0]:
                    best = (w, y.g.mean(), e)
        if best:
            out[m] = (float(best[1]), best[2])
    return out


lignes, calib_err, suspensions, statuts = [], [], {}, []
for Y in TESTS:
    H = W[W.saison < Y]; UH = un_par_match(H, H.p.values)
    cible = META[str(Y)]['reference_reussite']
    tab = calibration_par_marche(UH.canon.values, UH.p.values, UH.g.values, cible)
    sG = tab['*']['seuil']
    T = W[W.saison == Y].copy()
    # R : seuils par marché avec la cible du marché
    cm = cibles_par_marche(UH, N_MIN_MARCHE); tabR = {}
    for m, (c, e) in cm.items():
        x = UH[UH.canon == m]; tabR[m] = {"statut": "suffisante", "seuil": apprendre_seuil(x.p.values, x.g.values, c), "cible": c, "moteur": e}
    s0 = T.seuil.iloc[0]; ctl = controle_marches(UH.canon.values, UH.p.values, UH.g.values, s0, cible)
    suspensions[Y] = sorted(m for m, t in ctl.items() if t['suspendu'])
    garde = np.array([s0 if (m in ctl and not ctl[m]['suspendu']) else np.inf for m in T.canon.values])
    u0 = un_par_match(T, T.p.values); r0 = u0[u0.p >= s0]
    statuts.append(r0.assign(statut=r0.canon.map(lambda m: ctl[m]['statut'] if m in ctl else 'sans historique'))[['statut', 'g']])
    V = {"G0": np.full(len(T), s0), "G0+garde": garde, "G": np.full(len(T), sG),
         "M": seuils_lignes(T.canon.values, tab, sG, "exclure"), "Mg": seuils_lignes(T.canon.values, tab, sG, "global"),
         "R": seuils_lignes(T.canon.values, tabR, sG, "global")}
    for v, s in V.items():
        u = un_par_match(T, T.p.values, s) if v not in ("G0", "G", "G0+garde") else un_par_match(T, T.p.values).pipe(lambda q: q.assign(seuil_ligne=s[T.index.get_indexer(q.index)]))
        r = u[u.p >= u.seuil_ligne]
        lignes.append(r.assign(variante=v, Y=Y, cible=cible)[['variante', 'Y', 'jour', 'match', 'canon', 'p', 'g', 'cote', 'cible']])
    # erreur de calibration par marché, hors échantillon : tous les pronostics (un par match) de Y
    UT = un_par_match(T, T.p.values)
    for m, x in UT.groupby('canon'):
        e = tab.get(m, {})
        calib_err.append({"Y": Y, "canon": m, "n": len(x), "reel": x.g.sum(), "p_modele": x.p.sum(),
                          "p_global": sum(taux_calibre(p, tab['*']['paliers']) for p in x.p),
                          "p_marche": sum(taux_calibre(p, e['paliers']) for p in x.p) if e.get('statut') == 'suffisante' else np.nan})
    print(Y, 'marchés calibrés :', sum(1 for k, v in tab.items() if k != '*' and v['statut'] == 'suffisante'), '/', len(tab) - 1,
          '| seuil global', round(sG, 3), '| cible', cible, flush=True)

R = pd.concat(lignes); E = pd.DataFrame(calib_err)
jours = W[W.saison.isin(TESTS)].jour.nunique()
out = {"n_min_marche": N_MIN_MARCHE, "saisons_testees": [TESTS[0], TESTS[-1]], "jours": int(jours), "variantes": {}}
for v, x in R.groupby('variante', sort=False):
    k = x.g.sum(); n = len(x)
    pm = x.groupby('canon').agg(n=('g', 'size'), k=('g', 'sum'), cible=('cible', 'mean'), cote=('cote', 'mean'))
    pm['reussite'] = pm.k / pm.n; pm['wilson'] = [wilson(a, b) for a, b in zip(pm.k, pm.n)]
    pm['haut'] = [1 - wilson(b - a, b) for a, b in zip(pm.k, pm.n)]          # borne haute à 95 %
    gros = pm[pm.n >= 300]
    out['variantes'][v] = {"retenus": n, "gagnants": int(k), "reussite": round(k / n, 4), "wilson": round(wilson(k, n), 4), "par_jour": round(n / jours, 2),
                           "gagnants_par_jour": round(k / jours, 2), "cote_moyenne": round(float(x.cote.mean()), 3),
                           "par_saison": {int(y): round(float(z.g.mean()), 4) for y, z in x.groupby('Y')},
                           "marches_300_plus": len(gros), "pire_marche_300_plus": None if gros.empty else [gros.reussite.idxmin(), round(float(gros.reussite.min()), 4), int(gros.loc[gros.reussite.idxmin(), 'n'])],
                           "marches_nettement_sous_la_cible": sorted(pm[(pm.n >= 100) & (pm.haut < pm.cible)].index.tolist()),
                           "ecart_type_reussite_marches_300_plus": round(float(np.sqrt(np.average((gros.reussite - k / n) ** 2, weights=gros.n))), 4) if len(gros) else None,
                           "par_marche": {m: {"n": int(r.n), "reussite": round(float(r.reussite), 4), "wilson": round(float(r.wilson), 4), "cote": round(float(r.cote), 3)}
                                          for m, r in pm.sort_values('n', ascending=False).iterrows()}}
# calibration par marché hors échantillon : erreur quadratique (en points) de la réussite annoncée par marché et par saison
Z = E.dropna(subset=['p_marche'])
def eqm(col): return round(float(np.sqrt(np.average(((Z.reel - Z[col]) / Z.n) ** 2, weights=Z.n))) * 100, 3)
bruit = round(float(np.sqrt(np.average((0.75 * 0.25 / Z.n), weights=Z.n))) * 100, 3)
out['erreur_calibration_par_marche_points'] = {"modele_seul": eqm('p_modele'), "courbe_globale": eqm('p_global'), "courbe_du_marche": eqm('p_marche'),
                                               "bruit_d_echantillonnage_attendu": bruit, "cellules_marche_saison": len(Z)}
Sx = pd.concat(statuts)
out['G0_retenus_selon_historique_du_marche'] = {st: {"n": len(x), "reussite": round(float(x.g.mean()), 4), "wilson": round(wilson(x.g.sum(), len(x)), 4)}
                                              for st, x in Sx.groupby('statut')}
out['marches_suspendus_par_saison'] = {int(k): v for k, v in suspensions.items()}
json.dump(out, open(os.path.join(ICI, 'resultats_calibration_marches.json'), 'w'), ensure_ascii=False, indent=1, default=str)
print('\nvariante  réussite  Wilson   retenus  /jour  gagnants/jour  pire marché (>=300)                marchés nettement sous la cible  dispersion')
for v, r in out['variantes'].items():
    print(f"{v:6s} {r['reussite']*100:7.2f}% {r['wilson']*100:7.2f}% {r['retenus']:8d} {r['par_jour']:6.2f} {r['gagnants_par_jour']:8.2f}      {str(r['pire_marche_300_plus']):36s} {len(r['marches_nettement_sous_la_cible']):3d} {r['marches_nettement_sous_la_cible']}  {r['ecart_type_reussite_marches_300_plus']}")
print('G0, retenus selon l\'historique du marché :', out['G0_retenus_selon_historique_du_marche'])
print('marchés suspendus :', {k: v for k, v in out['marches_suspendus_par_saison'].items() if v})
print('erreur de calibration par marché et par saison (points) :', out['erreur_calibration_par_marche_points'])
