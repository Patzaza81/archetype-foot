"""Matrice des profils (Patrick, 12/12/2026) : pour chaque match, son profil tel que la carte l'affiche, testé sur l'historique.

Profil d'un match = les quatre moyennes affichées sur la carte d'Analyse Verdict (une décimale, saison en cours, avant le match) :
buts marqués et encaissés de l'équipe qui reçoit, À DOMICILE ; buts marqués et encaissés de l'équipe qui se déplace, À L'EXTÉRIEUR.
Au moins `n_min` matchs au même lieu de chaque côté.

Matchs du même profil = matchs passés dont chaque moyenne est AU MOINS AUSSI MARQUÉE que celle du match, dans le sens où elle s'écarte de la
médiane de l'historique : valeur ≥ médiane → « ≥ valeur » ; valeur < médiane → « ≤ valeur ». Exemple Hertha–Darmstadt (12/12/2026) :
Hertha marque ≥ 2,5 et encaisse ≤ 0,7 chez lui, Darmstadt marque ≤ 0,2 et encaisse ≥ 2,8 dehors.

Pour chaque marché de la liste de Patrick, réussite sur ces matchs : retenu si elle DÉPASSE `seuil` (70 %, règle de l'onglet Étude) ;
admis si, en plus, la cote BetPawa est d'au moins `cote_min` (1,26). La cote n'entre pas dans l'étude, seulement à l'admission.

Historique : Football-Data 2005-06 à 2025-26 (`matrice_profils_base.csv.gz`, figé, construit par etudes/matrice_profils/construire_base.py),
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
from collections import defaultdict

import numpy as np

RACINE = os.path.dirname(os.path.abspath(__file__))
PARAMS = os.path.join(RACINE, "data", "verif_pronostics", "matrice_profils.json")
BASE = os.path.join(RACINE, "data", "verif_pronostics", "matrice_profils_base.csv.gz")
SAISON_EN_COURS = os.path.join(RACINE, "data", "football_data", "raw", "2627")
COLONNES = ["date", "div", "dom", "ext", "nh", "hbm", "hbe", "na", "abm", "abe", "bd", "be"]
MESURES = [("dom_marque", "buts marqués par l'équipe qui reçoit, à domicile"), ("dom_encaisse", "buts encaissés par l'équipe qui reçoit, à domicile"),
           ("ext_marque", "buts marqués par l'équipe qui se déplace, à l'extérieur"), ("ext_encaisse", "buts encaissés par l'équipe qui se déplace, à l'extérieur")]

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


def charger(chemin=None):
    return json.load(open(chemin or PARAMS, encoding="utf-8"))


def arrondi(somme, n):
    """Moyenne somme/n à une décimale, arrondi au demi supérieur (comme toFixed(1) sur la carte : 1,25 → 1,3), en entiers : aucun écart de flottant."""
    return ((20 * somme + n) // (2 * n)) / 10


def profil(nh, hbm, hbe, na, abm, abe):
    return {"dom_marque": arrondi(hbm, nh), "dom_encaisse": arrondi(hbe, nh), "ext_marque": arrondi(abm, na), "ext_encaisse": arrondi(abe, na)}


def lignes_saison(matchs, div):
    """matchs triés par date [{date, domicile, exterieur, h, a}] d'UNE saison et d'UNE division -> lignes de la base (sommes au même lieu AVANT le match)."""
    s = defaultdict(lambda: [0, 0, 0])                    # (équipe, lieu) -> [matchs, buts marqués, buts encaissés]
    out, jour, attente = [], None, []
    for m in matchs:
        if m["date"] != jour:                             # les matchs du même jour ne se voient pas entre eux
            for e in attente:
                for cle, bm, be in ((e["domicile"], "d"), e["h"], e["a"]), ((e["exterieur"], "e"), e["a"], e["h"]):
                    s[cle][0] += 1; s[cle][1] += bm; s[cle][2] += be
            jour, attente = m["date"], []
        H, A = s[(m["domicile"], "d")], s[(m["exterieur"], "e")]
        out.append([m["date"], div, m["domicile"], m["exterieur"], H[0], H[1], H[2], A[0], A[1], A[2], m["h"], m["a"]])
        attente.append(m)
    return out


def lire_base(chemin=None):
    with gzip.open(chemin or BASE, "rt", encoding="utf-8", newline="") as f:
        r = csv.reader(f); next(r)
        return [[l[0], l[1], l[2], l[3], *map(int, l[4:])] for l in r]


def ecrire_base(lignes, chemin=None):
    with gzip.open(chemin or BASE, "wt", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(COLONNES); w.writerows(lignes)


def lignes_saison_en_cours(dossier=None):
    from moteur_elites.etude import lire_division
    out = []
    for f in sorted(glob.glob(os.path.join(dossier or SAISON_EN_COURS, "*.csv"))):
        out += lignes_saison(lire_division(f), os.path.basename(f)[:-4])
    return out


def lignes_archive(archive):
    """Matchs terminés de l'archive BetPawa hors championnats de Football-Data (déjà comptés par la base) : sommes au même lieu, saison en cours, avant le match."""
    import verif_pronostic as VP
    out = []
    for x in archive.values():
        sc = x.get("score") or {}
        if x.get("donnees_football_data") or sc.get("buts_dom") is None or sc.get("buts_ext") is None:
            continue
        H, A = VP.matchs_meme_lieu(x, "equipe_dom", True), VP.matchs_meme_lieu(x, "equipe_ext", False)
        out.append([x["date"], x.get("competition") or "", x["domicile"], x["exterieur"], len(H), sum(m for m, _ in H), sum(e for _, e in H),
                    len(A), sum(m for m, _ in A), sum(e for _, e in A), sc["buts_dom"], sc["buts_ext"]])
    return out


class Historique:
    """Tableaux numpy des matchs historiques jugeables (au moins n_min matchs au même lieu de chaque côté)."""

    def __init__(self, lignes, n_min):
        L = [l for l in lignes if l[4] >= n_min and l[7] >= n_min]
        self.lignes = L
        self.date = np.array([l[0] for l in L])
        P = [profil(*l[4:10]) for l in L]
        self.v = {k: np.array([p[k] for p in P]) for k, _ in MESURES}
        self.h = np.array([l[10] for l in L]); self.a = np.array([l[11] for l in L])

    def medianes(self):
        return {k: float(np.median(v)) for k, v in self.v.items()}


def conditions(p, medianes):
    return [{"mesure": k, "sens": ">=" if p[k] >= medianes[k] else "<=", "valeur": p[k]} for k, _ in MESURES]


def etude(p, hist, avant, P):
    """Matchs du même profil joués avant `avant` (AAAA-MM-JJ) et réussite de chaque marché."""
    C = conditions(p, P["medianes"])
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
    return {"conditions": C, "matchs": int(len(idx)), "exemples": [hist.lignes[i][:4] + hist.lignes[i][10:] for i in idx[-5:]], "marches": res}


def evaluer(x, hist, P):
    """Profil du match x (enregistrement de l'archive), étude et admission (cote BetPawa >= cote_min). None si moins de n_min matchs au même lieu."""
    import verif_pronostic as VP
    H, A = VP.matchs_meme_lieu(x, "equipe_dom", True), VP.matchs_meme_lieu(x, "equipe_ext", False)
    if len(H) < P["n_min"] or len(A) < P["n_min"]:
        return None
    p = profil(len(H), sum(m for m, _ in H), sum(e for _, e in H), len(A), sum(m for m, _ in A), sum(e for _, e in A))
    E = etude(p, hist, x["date"], P)
    cb = x.get("cotes_betpawa") or {}
    for r, (_, _, _, (mk, issue)) in zip(E["marches"], MARCHES):
        c = (cb.get(mk) or {}).get(issue)
        r["cote"] = c
        r["admis"] = bool(r["retenu"] and c is not None and c >= P["cote_min"])
    return {"match_id": x.get("match_id"), "date": x["date"], "heure": x.get("heure_cameroun"), "competition": x.get("competition"),
            "domicile": x["domicile"], "exterieur": x["exterieur"], "profil": p, "n_dom": len(H), "n_ext": len(A), **E}


def historique(archive, P, base=None, saison_en_cours=None):
    return Historique(lire_base(base) + lignes_saison_en_cours(saison_en_cours) + lignes_archive(archive), P["n_min"])


if __name__ == "__main__":
    import sys
    import archive_donnees_test as ADT
    jour = sys.argv[1] if len(sys.argv) > 1 else __import__("datetime").date.today().isoformat()
    P = charger()
    A = ADT.lire_archive(os.path.join(RACINE, "data", "archive_test"), None, None)
    hist = historique(A, P)
    out = [e for x in A.values() if x.get("date") == jour and (e := evaluer(x, hist, P))]
    out.sort(key=lambda e: (e["heure"] or "", e["domicile"]))
    print(json.dumps(out, ensure_ascii=False, indent=1))
