"""Croissance mesurée des gros fichiers publiés → AUDIT_CROISSANCE_FICHIERS.json.

Pour chaque fichier de plus de 5 Mio dans l'arbre de référence : sa taille à la fin de chaque jour (dernier commit
de main du jour qui l'a modifié), la pente sur les 14 derniers jours mesurés, et une PROJECTION LINÉAIRE de la date
à laquelle il atteindrait 25 Mio (limite par fichier de Cloudflare) s'il est publié sur Cloudflare, et 100 Mo (refus
de GitHub), sauf si le fichier n'a pas été modifié depuis plus de 3 jours (figé). Une projection n'est pas une mesure : elle suppose que le rythme des 14 derniers jours continue.

Usage : python audit_stockage/mesure_croissance.py
"""
from __future__ import annotations

import json
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import commun as c  # noqa: E402

MIO = 1024 * 1024
LIMITES = {"cloudflare_25mio": 25 * MIO, "github_100mo": 100 * 1000 * 1000}


def main():
    ref = c.reference()
    sha = ref["sha_reference"]
    A = json.loads((c.DOSSIER / "AUDIT_STOCKAGE_INITIAL.json").read_text(encoding="utf-8"))
    jour_ref = date.fromisoformat(ref["date_commit_reference"][:10])
    sortie = []
    for f in sorted(A["fichiers"], key=lambda x: -x["taille_octets"]):
        if f["taille_octets"] < 5 * MIO:
            continue
        lignes = c.git("log", sha, "--format=%cs %H", "--", f["chemin"]).decode().split("\n")
        par_jour = {}
        for l in lignes:
            if not l.strip():
                continue
            j, h = l.split()
            if j in par_jour:  # git log : le plus récent d'abord ; on garde le dernier état du jour
                continue
            try:
                par_jour[j] = int(c.git("cat-file", "-s", f"{h}:{f['chemin']}").decode())
            except RuntimeError:
                par_jour[j] = 0  # fichier supprimé ce jour-là
        serie = sorted(par_jour.items())
        recents = [(date.fromisoformat(j), t) for j, t in serie if date.fromisoformat(j) >= jour_ref - timedelta(days=14)]
        if not recents or recents[-1][0] != jour_ref:
            recents.append((jour_ref, f["taille_octets"]))  # taille inchangée jusqu'au jour de référence
        max_30j = max([t for j, t in serie if date.fromisoformat(j) >= jour_ref - timedelta(days=30)] or [f["taille_octets"]])
        pente = None
        if len(recents) >= 2 and recents[-1][0] != recents[0][0]:
            pente = (recents[-1][1] - recents[0][1]) / (recents[-1][0] - recents[0][0]).days
        projections = {}
        fige = f["jours_depuis_modification"] > 3
        for nom, lim in LIMITES.items():
            if fige:
                projections[nom] = f"figé : aucune modification depuis {f['jours_depuis_modification']:.1f} jours"
            elif nom.startswith("cloudflare") and not f["publie_cloudflare"]:
                projections[nom] = "non publié sur Cloudflare (.assetsignore)"
            elif f["taille_octets"] >= lim:
                projections[nom] = "déjà dépassée"
            elif pente and pente > 0:
                projections[nom] = (jour_ref + timedelta(days=int((lim - f["taille_octets"]) / pente) + 1)).isoformat()
            else:
                projections[nom] = "pas de croissance sur 14 jours"
        sortie.append({"chemin": f["chemin"], "taille_octets": f["taille_octets"], "publie_cloudflare": f["publie_cloudflare"],
                       "pente_14j_octets_par_jour": round(pente) if pente is not None else None,
                       "taille_max_30j_octets": max_30j,
                       "projection_lineaire": projections, "taille_par_jour": dict(serie)})
    c.ecrire_json(c.DOSSIER / "AUDIT_CROISSANCE_FICHIERS.json", {
        "reference": ref, "methode": __doc__.strip(), "fichiers": sortie})
    for s in sortie:
        print(f"{s['taille_octets']/MIO:6.2f} Mio  pente {((s['pente_14j_octets_par_jour'] or 0)/MIO):5.2f} Mio/j  {s['projection_lineaire']}  {s['chemin']}")


if __name__ == "__main__":
    main()
