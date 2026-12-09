import re, numpy as np
def predicat(marche, issue):
    """Fonction (h, a) -> gagné, vectorisée ; None si marché non traité."""
    if marche == '1x2': return {'1': lambda h,a: h>a, 'N': lambda h,a: h==a, '2': lambda h,a: a>h}[issue]
    if marche == 'double_chance': return {'1N': lambda h,a: h>=a, 'N2': lambda h,a: a>=h, '12': lambda h,a: h!=a}[issue]
    if marche == 'btts': return (lambda h,a: (h>0)&(a>0)) if issue == 'Oui' else (lambda h,a: (h==0)|(a==0))
    if marche == 'pair_impair': return (lambda h,a: (h+a)%2==0) if issue == 'pair' else (lambda h,a: (h+a)%2==1)
    if marche == 'cages_inviolees_domicile': return (lambda h,a: a==0) if issue == 'oui' else (lambda h,a: a>0)
    if marche == 'cages_inviolees_exterieur': return (lambda h,a: h==0) if issue == 'oui' else (lambda h,a: h>0)
    r = re.fullmatch(r'over_under_(domicile_|exterieur_)?(\d\.5)', marche)
    if r:
        x = float(r.group(2)); t = {'': lambda h,a: h+a, 'domicile_': lambda h,a: h, 'exterieur_': lambda h,a: a}[r.group(1) or '']
        return (lambda h,a: t(h,a) > x) if issue == 'plus' else (lambda h,a: t(h,a) < x)
    r = re.fullmatch(r'handicap_(-?\d\.5)', marche)
    if r:
        x = float(r.group(1)); return (lambda h,a: h+x > a) if issue == 'domicile' else (lambda h,a: h+x < a)
    r = re.fullmatch(r'handicap_3issues_(-?\d)', marche)
    if r:
        x = int(r.group(1)); return {'1': lambda h,a: h+x > a, 'X': lambda h,a: h+x == a, '2': lambda h,a: h+x < a}[issue]
    r = re.fullmatch(r'(1x2|dc)_(btts|total_(\d\.5))', marche)
    if r:
        p, q = issue.split('|')
        f = predicat('1x2' if r.group(1) == '1x2' else 'double_chance', p)
        g = predicat('btts', q) if r.group(2) == 'btts' else predicat('over_under_' + r.group(3), q)
        return lambda h,a: f(h,a) & g(h,a)
    return None
NOMS_MARCHES = {'1x2': '1X2', 'double_chance': 'Double chance', 'btts': 'Les deux marquent', 'pair_impair': 'Pair/impair'}
def nom(marche, issue):
    return f"{marche} {issue}"
