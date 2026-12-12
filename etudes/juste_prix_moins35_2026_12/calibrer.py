"""Calibrage du juste prix du « moins de 3,5 buts » (onglet « −3,5 buts » d'Analyse Verdict, Patrick, 12/12/2026).

Football-Data ne publie pas de cote « moins de 3,5 ». On déduit sa probabilité de deux marchés publiés pour tous les matchs :
la ligne plus / moins de 2,5 buts et le 1X2, sans marge. Régression logistique (numpy seul) sur les matchs JOUÉS de
2005-06 à 2025-26 (cotes moyennes des bookmakers, « Avg » ou « BbAv ») :
    P(total <= 3) = sigmoïde(b0 + b1*l + b2*l² + b3*e + b4*e² + b5*l*e),  l = logit(P moins de 2,5), e = |P(1) - P(2)|.
La saison 2026-27 n'entre pas dans le calibrage (elle sert au test, voir etude_archive.py).

Usage : python etudes/juste_prix_moins35_2026_12/calibrer.py [--historique DOSSIER]
  DOSSIER : CSV Football-Data nommés SSSS_DIV.csv (ex. 0506_E0.csv) pour les saisons absentes du dépôt ;
  sans ce dossier, ils sont téléchargés depuis football-data.co.uk dans un dossier temporaire.
Écrit les coefficients dans data/verif_pronostics/juste_prix_moins35.json (clé « modele »)."""
import argparse, csv, io, json, math, os, sys, tempfile, urllib.request
import numpy as np

RACINE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, RACINE)
import verif_juste_prix as VJ

DIVS = "E0 E1 E2 E3 EC SC0 SC1 SC2 SC3 D1 D2 I1 I2 SP1 SP2 F1 F2 N1 B1 P1 T1 G1".split()
ANCIENNES = [f"{a % 100:02d}{(a + 1) % 100:02d}" for a in range(2005, 2021)]          # 0506 ... 2021
DEPOT = ("2122", "2223", "2324", "2425", "2526")                                        # data/football_data/snapshots/


def fichiers(historique):
    for s in ANCIENNES:
        for d in DIVS:
            f = os.path.join(historique, f"{s}_{d}.csv")
            if not os.path.exists(f):
                try:
                    data = urllib.request.urlopen(f"https://www.football-data.co.uk/mmz4281/{s}/{d}.csv", timeout=60).read()
                    open(f, "wb").write(data)
                except Exception:
                    continue
            yield f
    for s in DEPOT:
        for d in DIVS:
            f = os.path.join(RACINE, "data", "football_data", "snapshots", s, "raw", f"{d}.csv")
            if os.path.exists(f):
                yield f


def lignes(historique):
    X, Y = [], []
    for f in fichiers(historique):
        with open(f, encoding="latin-1", newline="") as fh:
            for r in csv.DictReader(fh):
                try:
                    hg, ag = int(r["FTHG"]), int(r["FTAG"])
                except (KeyError, ValueError, TypeError):
                    continue
                g = lambda *cles: next((VJ.nombre(r.get(k)) for k in cles if VJ.nombre(r.get(k))), None)
                x = VJ.variables(g("Avg<2.5", "BbAv<2.5"), g("Avg>2.5", "BbAv>2.5"), g("AvgH", "BbAvH"), g("AvgD", "BbAvD"), g("AvgA", "BbAvA"))
                if x is None:
                    continue
                X.append(x); Y.append(1.0 if hg + ag <= 3 else 0.0)
    return np.array(X), np.array(Y)


def logistique(X, Y, iterations=50):
    """Maximum de vraisemblance (Newton), constante en tête."""
    A = np.hstack([np.ones((len(X), 1)), X]); b = np.zeros(A.shape[1])
    for _ in range(iterations):
        p = 1 / (1 + np.exp(-A @ b)); W = p * (1 - p)
        pas = np.linalg.solve(A.T @ (A * W[:, None]) + 1e-9 * np.eye(len(b)), A.T @ (Y - p)); b += pas
        if np.max(np.abs(pas)) < 1e-10:
            break
    return b


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--historique"); a = ap.parse_args()
    hist = a.historique or tempfile.mkdtemp(prefix="fd_hist_")
    X, Y = lignes(hist)
    b = logistique(X, Y); p = 1 / (1 + np.exp(-(np.hstack([np.ones((len(X), 1)), X]) @ b)))
    controle = []
    for lo, hi in ((0.5, 0.6), (0.6, 0.7), (0.7, 0.75), (0.75, 0.8), (0.8, 0.9)):
        k = (p >= lo) & (p < hi)
        controle.append({"tranche": [lo, hi], "matchs": int(k.sum()), "annonce": round(float(p[k].mean()), 4), "observe": round(float(Y[k].mean()), 4)})
    chemin = VJ.PARAMS
    P = json.load(open(chemin, encoding="utf-8")) if os.path.exists(chemin) else {}
    P["modele"] = {"coefficients": [round(float(x), 6) for x in b], "variables": ["constante", "l", "l²", "e", "e²", "l·e"],
                   "calibrage": {"matchs": int(len(Y)), "saisons": "2005-06 à 2025-26", "divisions": DIVS, "moins35_observe": round(float(Y.mean()), 4), "controle": controle}}
    json.dump(P, open(chemin, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(P["modele"], ensure_ascii=False))


if __name__ == "__main__":
    main()
