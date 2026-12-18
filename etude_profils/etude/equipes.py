"""Étude par équipe : quand une équipe répète un marché à son lieu (domicile chez elle, extérieur dehors), le match suivant le confirme-t-il ?
Anti-fuite : seulement les matchs de l'équipe joués AVANT le match jugé (déjà filtrés dans l'archive). Cote >= 1.26 exigée."""
import sys, json, math
sys.path.insert(0, '.')
import archive_donnees_test as A
import numpy as np, pandas as pd
M = A.lire_archive(A.DOSSIER, None, None)

# marchés d'équipe à son lieu : f(marqués, encaissés) ; et la cote correspondante dans le match jugé
MD = {  # équipe qui reçoit, lue sur ses matchs à domicile
 'Domicile marque 1+': (lambda m, e: m >= 1, ('over_under_domicile_0.5', 'plus')),
 'Domicile marque 2+': (lambda m, e: m >= 2, ('over_under_domicile_1.5', 'plus')),
 'Domicile marque moins de 2,5': (lambda m, e: m <= 2, ('over_under_domicile_2.5', 'moins')),
 'Domicile marque moins de 1,5': (lambda m, e: m <= 1, ('over_under_domicile_1.5', 'moins')),
 'Cage du domicile touchée': (lambda m, e: e >= 1, ('cages_inviolees_domicile', 'non')),
 'Domicile ou nul': (lambda m, e: m >= e, ('double_chance', '1N')),
 'Victoire domicile': (lambda m, e: m > e, ('1x2', '1')),
 'Extérieur ou nul': (lambda m, e: m <= e, ('double_chance', 'N2')),
 'Pas de nul': (lambda m, e: m != e, ('double_chance', '12')),
 'Plus de 1,5 buts': (lambda m, e: m + e >= 2, ('over_under_1.5', 'plus')),
 'Plus de 2,5 buts': (lambda m, e: m + e >= 3, ('over_under_2.5', 'plus')),
 'Moins de 2,5 buts': (lambda m, e: m + e <= 2, ('over_under_2.5', 'moins')),
 'Moins de 3,5 buts': (lambda m, e: m + e <= 3, ('over_under_3.5', 'moins')),
 'Moins de 4,5 buts': (lambda m, e: m + e <= 4, ('over_under_4.5', 'moins')),
 'Les deux marquent : oui': (lambda m, e: m > 0 and e > 0, ('btts', 'Oui')),
 'Les deux marquent : non': (lambda m, e: m == 0 or e == 0, ('btts', 'Non')),
 'Domicile +1,5': (lambda m, e: m - e >= -1, ('handicap_1.5', 'domicile')),
}
ME = {  # équipe qui se déplace, lue sur ses matchs à l'extérieur (m = ses buts, e = buts encaissés)
 'Extérieur marque 1+': (lambda m, e: m >= 1, ('over_under_exterieur_0.5', 'plus')),
 'Extérieur marque 2+': (lambda m, e: m >= 2, ('over_under_exterieur_1.5', 'plus')),
 'Extérieur marque moins de 1,5': (lambda m, e: m <= 1, ('over_under_exterieur_1.5', 'moins')),
 'Extérieur marque moins de 2,5': (lambda m, e: m <= 2, ('over_under_exterieur_2.5', 'moins')),
 'Cage de l\'extérieur touchée': (lambda m, e: e >= 1, ('cages_inviolees_exterieur', 'non')),
 'Extérieur ou nul': (lambda m, e: m >= e, ('double_chance', 'N2')),
 'Victoire extérieur': (lambda m, e: m > e, ('1x2', '2')),
 'Domicile ou nul': (lambda m, e: m <= e, ('double_chance', '1N')),
 'Pas de nul': (lambda m, e: m != e, ('double_chance', '12')),
 'Plus de 1,5 buts': (lambda m, e: m + e >= 2, ('over_under_1.5', 'plus')),
 'Plus de 2,5 buts': (lambda m, e: m + e >= 3, ('over_under_2.5', 'plus')),
 'Moins de 2,5 buts': (lambda m, e: m + e <= 2, ('over_under_2.5', 'moins')),
 'Moins de 3,5 buts': (lambda m, e: m + e <= 3, ('over_under_3.5', 'moins')),
 'Moins de 4,5 buts': (lambda m, e: m + e <= 4, ('over_under_4.5', 'moins')),
 'Les deux marquent : oui': (lambda m, e: m > 0 and e > 0, ('btts', 'Oui')),
 'Les deux marquent : non': (lambda m, e: m == 0 or e == 0, ('btts', 'Non')),
 'Extérieur +1,5': (lambda m, e: m - e >= -1, ('handicap_-1.5', 'exterieur')),
}
# résultat du match jugé, vu du côté de l'équipe (dom : m=h, e=a ; ext : m=a, e=h)
def cote(c, g, i):
    try:
        v = float((c or {}).get(g, {}).get(i)); return v if v > 1 else None
    except (TypeError, ValueError):
        return None

L = []
for mid, m in M.items():
    s = m.get('score') or {}
    if s.get('buts_dom') is None: continue
    h, a = int(s['buts_dom']), int(s['buts_ext']); c = m.get('cotes_betpawa') or {}
    for cote_cle, side, lieu, MK, mm, ee in (('equipe_dom', 'dom', True, MD, h, a), ('equipe_ext', 'ext', False, ME, a, h)):
        eq = m.get(cote_cle) or {}
        hist = sorted([x for x in eq.get('matchs') or [] if x['domicile'] == lieu], key=lambda x: x['date'])
        if len(hist) < 4: continue
        for nom, (f, (g, i)) in MK.items():
            ct = cote(c, g, i)
            if not ct or ct < 1.26: continue
            seq = [bool(f(x['buts_marques'], x['buts_encaisses'])) for x in hist]
            k = sum(seq); n = len(seq)
            serie = 0
            for v in reversed(seq):
                if v: serie += 1
                else: break
            L.append(dict(mid=mid, date=m['date'], comp=m['competition'], equipe=eq.get('nom') or m['domicile' if side == 'dom' else 'exterieur'],
                          url=eq.get('url_equipe'), side=side, marche=nom, k=k, n=n, taux=k/n, serie=serie, k6=sum(seq[-6:]), n6=len(seq[-6:]),
                          gagne=bool(f(mm, ee)), cote=ct))
df = pd.DataFrame(L)
df.to_pickle('/tmp/etude/eq.pkl')
print(len(df), df.mid.nunique())
