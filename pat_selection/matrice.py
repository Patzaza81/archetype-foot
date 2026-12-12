"""Pat sélection — la matrice (Patrick, 12/12/2026) : pour chaque match, son profil tel que la carte l'affiche, testé sur l'historique.

Profil d'un match = les quatre moyennes affichées sur la carte d'Analyse Verdict (« Marque » / « Encaisse », une décimale) : buts marqués et
encaissés de l'équipe qui reçoit, À DOMICILE ; buts marqués et encaissés de l'équipe qui se déplace, À L'EXTÉRIEUR ; et les points par match
de chacune à ce lieu (3 par victoire, 1 par nul : victoires, nuls et défaites de la carte ; Patrick, 12/12/2026). Ce sont les `fenetre`
(10) derniers matchs de la saison en cours à ce lieu, avant le match (`verif_pronostic.derniers_matchs`, la liste de la carte). Au moins `n_min`
matchs au même lieu de chaque côté.

Matchs du même profil = matchs passés dont chaque moyenne est AU MOINS AUSSI MARQUÉE que celle du match, dans le sens où elle s'écarte de la
médiane de l'historique : valeur ≥ médiane → « ≥ valeur » ; valeur < médiane → « ≤ valeur ». Exemple Hertha–Darmstadt (12/12/2026) :
Hertha marque ≥ 2,5 et encaisse ≤ 0,7 chez lui, Darmstadt marque ≤ 0,2 et encaisse ≥ 2,8 dehors.

Deux cas, chacun son onglet, son journal gelé et son bilan (Patrick, 12/12/2026 : « on n'annule pas le travail passé ») :
« buts » (les quatre moyennes de buts, la matrice d'origine) et « points » (buts + points par match). `parametres.json` : `variantes`.

Pour chaque marché de la liste de Patrick, réussite sur ces matchs : retenu si elle DÉPASSE `seuil` (70 %, règle de l'onglet Étude) ;
admis si, en plus, la cote BetPawa est d'au moins `cote_min` (1,26). La cote n'entre pas dans l'étude, seulement à l'admission.

Historique (même calcul : `fenetre` derniers matchs au même lieu, même saison, avant le match) : Football-Data 2005-06 à 2025-26
(`data/pat_selection/base_historique.csv.gz`, figé, construit par etudes/pat_selection/construire_base.py),
saison 2026-27 de Football-Data (data/football_data/raw/2627, mise à jour par la pipeline) et matchs terminés de l'archive BetPawa des
championnats que Football-Data ne couvre pas. Seuls les matchs joués AVANT le match étudié comptent.
C'est une étude sur des matchs passés : le bilan réel sera celui des paris gelés avant le coup d'envoi.
"""
from __future__ import annotations

import csv
import glob
import gzip
import json
import os
from collections import defaultdict, deque

import numpy as np

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PARAMS = os.path.join(RACINE, "data", "pat_selection", "parametres.json")
BASE = os.path.join(RACINE, "data", "pat_selection", "base_historique.csv.gz")
FENETRE = 10                                              # = verif_pronostic.NB_DERNIERS : la liste « À domicile » / « À l'extérieur » de la carte
SAISON_EN_COURS = os.path.join(RACINE, "data", "football_data", "raw", "2627")
COLONNES = ["date", "div", "dom", "ext", "nh", "hbm", "hbe", "na", "abm", "abe", "bd", "be", "hpts", "apts"]      # pts = somme des points (3 V, 1 N)
MESURES = [("dom_marque", "buts marqués par l'équipe qui reçoit, à domicile"), ("dom_encaisse", "buts encaissés par l'équipe qui reçoit, à domicile"),
           ("ext_marque", "buts marqués par l'équipe qui se déplace, à l'extérieur"), ("ext_encaisse", "buts encaissés par l'équipe qui se déplace, à l'extérieur"),
           ("dom_points", "points par match de l'équipe qui reçoit, à domicile (3 par victoire, 1 par nul)"),
           ("ext_points", "points par match de l'équipe qui se déplace, à l'extérieur (3 par victoire, 1 par nul)")]

# Marchés de Patrick (12/12/2026) : clé, libellé, résultat (buts domicile h, buts extérieur a), cote BetPawa (marché, issue)
MARCHES = [
    ("victoire_dom", "Victoire domicile", lambda h, a: h > a, ("1x2", "1")),
    ("x1_plus15", "X1 + plus de 1,5 buts", lambda h, a: h >= a and h + a >= 2, ("dc_total_1.5", "1N|plus")),
    ("x1_moins45", "X1 + moins de 4,5 buts", lambda h, a: h >= a and h + a <= 4, ("dc_total_4.5", "1N|moins")),
    ("plus25", "Plus de 2,5 buts", lambda h, a: h + a >= 3, ("over_under_2.5", "plus")),
    ("plus15", "Plus de 1,5 buts", lambda h, a: h + a >= 2, ("over_under_1.5", "plus")),
    ("dc_x1", "Double chance X1", lambda h, a: h >= a, ("double_chance", "1N")),
    ("dc_x2", "Double chance X2", lambda h, a: a >= h, ("double_chance", "N2")),
    ("btts", "Les deux équipes marquent", lambda h, a: h > 0 and a > 0, ("btts", "Oui")),
    ("dom_plus15", "L'équipe à domicile marque plus de 1,5 buts", lambda h, a: h >= 2, ("over_under_domicile_1.5", "plus")),
    ("ext_plus15", "L'équipe à l'extérieur marque plus de 1,5 buts", lambda h, a: a >= 2, ("over_under_exterieur_1.5", "plus")),
]


def charger(chemin=None, variante="points"):
    """Réglages d'un des deux cas de la matrice (Patrick, 12/12/2026 : deux onglets, le travail passé n'est pas annulé) :
    « buts » = les quatre moyennes de buts seulement (la matrice d'origine) ; « points » = buts + points par match.
    Les réglages communs (n_min, seuil, cote_min, medianes, base) et ceux du cas (`variantes`) sont réunis ; variante=None : fichier brut."""
    P = json.load(open(chemin or PARAMS, encoding="utf-8"))
    if variante is None:
        return P
    return {**P, **P["variantes"][variante], "variante": variante}


def variantes(chemin=None):
    """Les cas de la matrice, dans l'ordre des onglets de la page."""
    return list(json.load(open(chemin or PARAMS, encoding="utf-8"))["variantes"])


def arrondi(somme, n):
    """Moyenne somme/n à une décimale, arrondi au demi supérieur (comme toFixed(1) sur la carte : 1,25 → 1,3), en entiers : aucun écart de flottant."""
    return ((20 * somme + n) // (2 * n)) / 10


def profil(nh, hbm, hbe, na, abm, abe, hpts, apts):
    """Profil de la carte : moyennes de buts (une décimale, comme la carte) et points par match (victoires, nuls, défaites ; Patrick, 12/12/2026)."""
    return {"dom_marque": arrondi(hbm, nh), "dom_encaisse": arrondi(hbe, nh), "ext_marque": arrondi(abm, na), "ext_encaisse": arrondi(abe, na),
            "dom_points": arrondi(hpts, nh), "ext_points": arrondi(apts, na)}


def points(liste):
    """[(marqués, encaissés)] -> somme des points : 3 par victoire, 1 par nul, 0 par défaite."""
    return sum(3 if m > e else 1 if m == e else 0 for m, e in liste)


def sommes(liste):
    """[(marqués, encaissés)] -> (matchs, buts marqués, buts encaissés)."""
    return len(liste), sum(m for m, _ in liste), sum(e for _, e in liste)


def lignes_saison(matchs, div, fenetre=FENETRE):
    """matchs triés par date [{date, domicile, exterieur, h, a}] d'UNE saison et d'UNE division -> lignes de la base : sommes des `fenetre`
    derniers matchs de chaque équipe à son lieu, joués AVANT le jour du match (les matchs du même jour ne se voient pas entre eux)."""
    s = defaultdict(lambda: deque(maxlen=fenetre))        # (équipe, lieu) -> derniers (marqués, encaissés)
    out, jour, attente = [], None, []
    for m in matchs:
        if m["date"] != jour:
            for e in attente:
                s[(e["domicile"], "d")].append((e["h"], e["a"])); s[(e["exterieur"], "e")].append((e["a"], e["h"]))
            jour, attente = m["date"], []
        H, A = s[(m["domicile"], "d")], s[(m["exterieur"], "e")]
        out.append([m["date"], div, m["domicile"], m["exterieur"], *sommes(H), *sommes(A), m["h"], m["a"], points(H), points(A)])
        attente.append(m)
    return out


def lire_base(chemin=None):
    with gzip.open(chemin or BASE, "rt", encoding="utf-8", newline="") as f:
        r = csv.reader(f); next(r)
        return [[l[0], l[1], l[2], l[3], *map(int, l[4:])] for l in r]


def ecrire_base(lignes, chemin=None):
    import io
    tampon = io.StringIO(newline="")
    w = csv.writer(tampon); w.writerow(COLONNES); w.writerows(lignes)
    with gzip.GzipFile(chemin or BASE, "wb", mtime=0) as f:              # mtime=0 : même contenu -> même fichier
        f.write(tampon.getvalue().encode("utf-8"))


def lignes_saison_en_cours(dossier=None):
    from moteur_elites.etude import lire_division
    out = []
    for f in sorted(glob.glob(os.path.join(dossier or SAISON_EN_COURS, "*.csv"))):
        out += lignes_saison(lire_division(f), os.path.basename(f)[:-4])
    return out


def listes_carte(x):
    """Les deux listes de la carte d'Analyse Verdict : (équipe qui reçoit à domicile, équipe qui se déplace à l'extérieur), [(marqués, encaissés)]."""
    import verif_pronostic as VP
    d = VP.derniers_matchs(x)
    return [(m["marques"], m["encaisses"]) for m in d["dom"]], [(m["marques"], m["encaisses"]) for m in d["ext"]]


def lignes_archive(archive):
    """Matchs terminés de l'archive BetPawa hors championnats de Football-Data (ceux-là sont déjà dans la base) : mêmes listes que la carte."""
    out = []
    for x in archive.values():
        sc = x.get("score") or {}
        if x.get("donnees_football_data") or sc.get("buts_dom") is None or sc.get("buts_ext") is None:
            continue
        H, A = listes_carte(x)
        out.append([x["date"], x.get("competition") or "", x["domicile"], x["exterieur"], *sommes(H), *sommes(A), sc["buts_dom"], sc["buts_ext"], points(H), points(A)])
    return out


class Historique:
    """Tableaux numpy des matchs historiques jugeables (au moins n_min matchs au même lieu de chaque côté)."""

    def __init__(self, lignes, n_min):
        L = [l for l in lignes if l[4] >= n_min and l[7] >= n_min]
        self.lignes = L
        self.date = np.array([l[0] for l in L], dtype=str)
        P = [profil(*l[4:10], l[12], l[13]) for l in L]
        self.v = {k: np.array([p[k] for p in P], dtype=float) for k, _ in MESURES}
        self.h = np.array([l[10] for l in L], dtype=int); self.a = np.array([l[11] for l in L], dtype=int)

    def medianes(self):
        return {k: float(np.median(v)) for k, v in self.v.items()}


def conditions(p, medianes, mesures=None):
    """Conditions du profil sur les mesures du cas (`mesures` ; toutes si None)."""
    return [{"mesure": k, "sens": ">=" if p[k] >= medianes[k] else "<=", "valeur": p[k]} for k, _ in MESURES if mesures is None or k in mesures]


def etude(p, hist, avant, P):
    """Matchs du même profil joués avant `avant` (AAAA-MM-JJ) et réussite de chaque marché."""
    C = conditions(p, P["medianes"], P.get("mesures"))
    ok = hist.date < avant
    for c in C:
        v = hist.v[c["mesure"]]
        ok &= (v >= c["valeur"] - 1e-9) if c["sens"] == ">=" else (v <= c["valeur"] + 1e-9)
    idx = np.flatnonzero(ok); h, a = hist.h[idx], hist.a[idx]
    res = []
    for cle, lib, f, _ in MARCHES:
        k = int(sum(f(int(x), int(y)) for x, y in zip(h, a)))
        t = k / len(idx) if len(idx) else None
        res.append({"marche": cle, "libelle": lib, "reussis": k, "matchs": len(idx), "taux": None if t is None else round(t, 4), "retenu": t is not None and t > P["seuil"]})
    return {"conditions": C, "matchs": int(len(idx)), "exemples": [hist.lignes[i][:4] + hist.lignes[i][10:12] for i in idx[-5:]], "marches": res}


def evaluer(x, hist, P):
    """Profil du match x (enregistrement de l'archive), étude et admission (cote BetPawa >= cote_min). None si moins de n_min matchs au même lieu."""
    H, A = listes_carte(x)
    if len(H) < P["n_min"] or len(A) < P["n_min"]:
        return None
    p = profil(*sommes(H), *sommes(A), points(H), points(A))
    E = etude(p, hist, x["date"], P)
    cb = x.get("cotes_betpawa") or {}
    for r, (_, _, _, (mk, issue)) in zip(E["marches"], MARCHES):
        c = (cb.get(mk) or {}).get(issue)
        r["cote"] = c
        r["admis"] = bool(r["retenu"] and c is not None and c >= P["cote_min"])
    E["paris"] = [r["marche"] for r in E["marches"] if r["admis"]]
    return {"match_id": x.get("match_id"), "date": x["date"], "heure": x.get("heure_cameroun"), "competition": x.get("competition"),
            "domicile": x["domicile"], "exterieur": x["exterieur"], "profil": p, "n_dom": len(H), "n_ext": len(A), **E}


def gagne(cle, h, a):
    return next(f for k, _, f, _ in MARCHES if k == cle)(h, a)


def libelle(cle):
    return next(l for k, l, _, _ in MARCHES if k == cle)


def historique(archive, P, base=None, saison_en_cours=None):
    return Historique(lire_base(base) + lignes_saison_en_cours(saison_en_cours) + lignes_archive(archive), P["n_min"])


if __name__ == "__main__":
    import sys
    sys.path.insert(0, RACINE)
    import archive_donnees_test as ADT
    jour = sys.argv[1] if len(sys.argv) > 1 else __import__("datetime").date.today().isoformat()
    P = charger()
    A = ADT.lire_archive(os.path.join(RACINE, "data", "archive_test"), None, None)
    hist = historique(A, P)
    out = [e for x in A.values() if x.get("date") == jour and (e := evaluer(x, hist, P))]
    out.sort(key=lambda e: (e["heure"] or "", e["domicile"]))
    print(json.dumps(out, ensure_ascii=False, indent=1))
