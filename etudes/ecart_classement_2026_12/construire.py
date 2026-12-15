"""Étude « écart au classement » (Patrick, 15/12/2026) — construction de la table d'étude.

Pour chaque match Football-Data 2005-06 à 2025-26 (22 championnats) et 2026-27 (saison en cours) :
- classement AVANT le match (matchs de la même saison et de la même division joués à une date strictement antérieure) :
  points, matchs joués, différence de buts, rang, pour l'équipe qui reçoit et celle qui se déplace ;
- profil de la carte d'Analyse Verdict : 10 derniers matchs de la saison à ce lieu (domicile pour l'équipe qui reçoit, extérieur pour
  celle qui se déplace), avant le match, buts marqués / encaissés / points par match ;
- cotes de clôture moyennes du marché (sinon d'ouverture, sinon Bet365) 1X2 et plus/moins 2,5, sans marge — ÉVALUATION SEULEMENT
  (décision de Patrick du 19/10/2026), jamais utilisées pour un pronostic ;
- score final.

Les pénalités de points (retraits administratifs) ne sont pas dans Football-Data : le classement est celui des résultats.
Usage : python etudes/ecart_classement_2026_12/construire.py --cache <dossier des CSV 2005-2021> --sortie <table.csv.gz>
"""
import argparse
import csv
import glob
import gzip
import os
from collections import defaultdict, deque
from datetime import datetime

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DIVS = ["B1", "D1", "D2", "E0", "E1", "E2", "E3", "EC", "F1", "F2", "G1", "I1", "I2", "N1", "P1",
        "SC0", "SC1", "SC2", "SC3", "SP1", "SP2", "T1"]
ANCIENNES = [f"{a:02d}{a + 1:02d}" for a in range(5, 21)]
RECENTES = ["2122", "2223", "2324", "2425", "2526"]
FENETRE = 10
COTES = {
    "oH": ["AvgCH", "AvgH", "B365CH", "B365H", "BbAvH"],
    "oD": ["AvgCD", "AvgD", "B365CD", "B365D", "BbAvD"],
    "oA": ["AvgCA", "AvgA", "B365CA", "B365A", "BbAvA"],
    "oP25": ["AvgC>2.5", "Avg>2.5", "B365C>2.5", "B365>2.5", "BbAv>2.5"],
    "oM25": ["AvgC<2.5", "Avg<2.5", "B365C<2.5", "B365<2.5", "BbAv<2.5"],
}


def _date(s):
    for fmt in ("%d/%m/%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(s.strip(), fmt).strftime("%Y-%m-%d")
        except ValueError:
            pass
    return None


def _f(x):
    try:
        v = float(x)
        return v if v > 1.0 else None
    except (TypeError, ValueError):
        return None


def lire(chemin):
    with open(chemin, encoding="latin1", newline="") as fh:
        rows = list(csv.DictReader(fh))
    out = []
    for r in rows:
        d = _date(r.get("Date") or "")
        try:
            hg, ag = int(r["FTHG"]), int(r["FTAG"])
        except (KeyError, TypeError, ValueError):
            continue
        if not d or not r.get("HomeTeam") or not r.get("AwayTeam"):
            continue
        m = {"date": d, "dom": r["HomeTeam"].strip(), "ext": r["AwayTeam"].strip(), "bd": hg, "be": ag}
        for k, cols in COTES.items():
            m[k] = next((v for v in (_f(r.get(c)) for c in cols) if v), None)
        out.append(m)
    out.sort(key=lambda m: m["date"])
    return out


def saison(matchs, sais, div):
    """Lignes d'étude d'une saison d'une division (anti-fuite : seuls les matchs d'une date antérieure comptent)."""
    tab = defaultdict(lambda: {"pts": 0, "j": 0, "bp": 0, "bc": 0})
    lieu = defaultdict(lambda: deque(maxlen=FENETRE))   # (équipe, 'D'|'E') -> (marqués, encaissés, points)
    lignes = []
    i = 0
    while i < len(matchs):
        d = matchs[i]["date"]
        jour = [m for m in matchs[i:] if m["date"] == d]
        # rangs avant ce jour
        ordre = sorted(tab.items(), key=lambda kv: (-kv[1]["pts"], -(kv[1]["bp"] - kv[1]["bc"]), -kv[1]["bp"]))
        rang = {t: k + 1 for k, (t, _) in enumerate(ordre)}
        nb_equipes = len(tab)
        for m in jour:
            h, a = tab[m["dom"]], tab[m["ext"]]
            ld, le = lieu[(m["dom"], "D")], lieu[(m["ext"], "E")]
            l = {"saison": sais, "div": div, "date": d, "dom": m["dom"], "ext": m["ext"], "bd": m["bd"], "be": m["be"],
                 "pts_d": h["pts"], "j_d": h["j"], "dif_d": h["bp"] - h["bc"], "rang_d": rang.get(m["dom"]),
                 "pts_e": a["pts"], "j_e": a["j"], "dif_e": a["bp"] - a["bc"], "rang_e": rang.get(m["ext"]),
                 "nb_eq": nb_equipes, "n_d": len(ld), "n_e": len(le)}
            if ld:
                l["dm"] = sum(x[0] for x in ld) / len(ld); l["de"] = sum(x[1] for x in ld) / len(ld); l["dp"] = sum(x[2] for x in ld) / len(ld)
            if le:
                l["em"] = sum(x[0] for x in le) / len(le); l["ee"] = sum(x[1] for x in le) / len(le); l["ep"] = sum(x[2] for x in le) / len(le)
            for k in COTES:
                l[k] = m[k]
            lignes.append(l)
        for m in jour:
            hg, ag = m["bd"], m["be"]
            pd_, pe = (3, 0) if hg > ag else (1, 1) if hg == ag else (0, 3)
            for t, bp, bc, p in ((m["dom"], hg, ag, pd_), (m["ext"], ag, hg, pe)):
                s = tab[t]; s["pts"] += p; s["j"] += 1; s["bp"] += bp; s["bc"] += bc
            lieu[(m["dom"], "D")].append((hg, ag, pd_))
            lieu[(m["ext"], "E")].append((ag, hg, pe))
        i += len(jour)
    return lignes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", required=True)
    ap.add_argument("--sortie", required=True)
    a = ap.parse_args()
    fichiers = [(s, d, os.path.join(a.cache, f"{s}_{d}.csv")) for s in ANCIENNES for d in DIVS]
    for s in RECENTES:
        fichiers += [(s, os.path.basename(f)[:-4], f) for f in sorted(glob.glob(os.path.join(RACINE, "data", "football_data", "snapshots", s, "raw", "*.csv")))]
    fichiers += [("2627", os.path.basename(f)[:-4], f) for f in sorted(glob.glob(os.path.join(RACINE, "data", "football_data", "raw", "2627", "*.csv")))]
    lignes = []
    for s, d, f in fichiers:
        if d in DIVS and os.path.exists(f):
            lignes += saison(lire(f), s, d)
    cols = list(lignes[0].keys())
    cols += [k for k in ("dm", "de", "dp", "em", "ee", "ep") if k not in cols]
    with gzip.open(a.sortie, "wt", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(lignes)
    print(len(lignes), "matchs", min(l["date"] for l in lignes), max(l["date"] for l in lignes))


if __name__ == "__main__":
    main()
