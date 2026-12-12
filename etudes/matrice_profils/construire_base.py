"""Construit la base figée de la matrice des profils (Patrick, 12/12/2026) : Football-Data 2005-06 à 2025-26, 22 championnats.

Saisons 2021-22 à 2025-26 : data/football_data/snapshots/<saison>/raw ; saisons plus anciennes : fichiers <saison>_<div>.csv du dossier
--cache, téléchargés depuis football-data.co.uk s'ils manquent. Écrit data/verif_pronostics/matrice_profils_base.csv.gz (une ligne par
match : sommes de buts au même lieu de chaque équipe AVANT le match, même saison, même division) et les médianes du profil dans
data/verif_pronostics/matrice_profils.json. Usage : python etudes/matrice_profils/construire_base.py --cache <dossier>"""
import argparse, glob, json, os, sys, urllib.request
RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RACINE)
import verif_profils as VPR
from moteur_elites.etude import NOMS, lire_division

ANCIENNES = [f"{a:02d}{a + 1:02d}" for a in range(5, 21)]
RECENTES = ["2122", "2223", "2324", "2425", "2526"]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--cache", required=True); a = ap.parse_args()
    os.makedirs(a.cache, exist_ok=True)
    lignes = []
    for s in ANCIENNES:
        for div in NOMS:
            f = os.path.join(a.cache, f"{s}_{div}.csv")
            if not os.path.exists(f):
                try:
                    urllib.request.urlretrieve(f"https://www.football-data.co.uk/mmz4281/{s}/{div}.csv", f)
                except Exception as e:
                    print("absent", s, div, e); continue
            lignes += VPR.lignes_saison(lire_division(f), div)
    for s in RECENTES:
        for f in sorted(glob.glob(os.path.join(RACINE, "data", "football_data", "snapshots", s, "raw", "*.csv"))):
            lignes += VPR.lignes_saison(lire_division(f), os.path.basename(f)[:-4])
    VPR.ecrire_base(lignes)
    P = VPR.charger()
    hist = VPR.Historique(lignes, P["n_min"])
    P["medianes"] = hist.medianes()
    P["base"] = {"matchs": len(lignes), "matchs_jugeables": len(hist.lignes), "premier": min(l[0] for l in lignes), "dernier": max(l[0] for l in lignes)}
    json.dump(P, open(VPR.PARAMS, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(P["base"]), P["medianes"])


if __name__ == "__main__":
    main()
