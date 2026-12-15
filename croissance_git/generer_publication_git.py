#!/usr/bin/env python3
"""Propose config/publication_git.json à partir de ce que chaque workflow a VRAIMENT commité (LECTURE SEULE sur Git).

Pour chaque workflow suivi, liste des chemins commités par ses commits de bot depuis --depuis, encore présents
dans l'arbre de --ref ; les parties datées (AAAA-MM-JJ, AAAA-MM) deviennent « * » pour couvrir les jours suivants.
Le fichier produit démarre en mode « observation » : le helper fait exactement l'ajout d'aujourd'hui et signale
seulement les fichiers indexés hors liste. Passer un workflow en mode « ciblee » = décision de Patrick.

Usage : python croissance_git/generer_publication_git.py [--depuis 2026-10-15] [--sortie config/publication_git.json]
"""
import argparse
import fnmatch
import json
import re
import subprocess

SUIVIS = {
    # clé : (préfixe du message de commit, ajout fait aujourd'hui par le workflow)
    "pipeline": ("Mise à jour pipeline", ["-A"]),
    "journal": ("Journal de rentabilité", ["-A", "data", "journal.json", "etat_systeme.json", "controle_saisons.json"]),
}
DATE = re.compile(r"\d{4}-\d{2}-\d{2}|\d{4}-\d{2}")


def git(*a):
    return subprocess.run(["git", *a], capture_output=True, text=True, check=True).stdout


def motif(chemin):
    return DATE.sub("*", chemin)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--depuis", default="2026-10-15")
    ap.add_argument("--ref", default="origin/main")
    ap.add_argument("--sortie", default="config/publication_git.json")
    a = ap.parse_args()
    arbre = set(git("ls-tree", "-r", "--name-only", a.ref).splitlines())
    conf = {
        "_lisez_moi": [
            "Lu par .github/scripts/ajout_cible.py (étapes de publication de pipeline.yml et journal.yml).",
            "mode 'observation' : ajout IDENTIQUE à aujourd'hui (ajout_actuel) ; les fichiers indexés hors 'chemins' sont signalés "
            "(annotation ::warning:: et résumé du run), jamais retirés.",
            "mode 'ciblee' : seuls les fichiers modifiés qui correspondent à 'chemins' sont ajoutés ; les autres sont signalés. "
            "Passer en 'ciblee' = décision de Patrick, après plusieurs jours d'observation sans signalement.",
            "Toute erreur du helper retombe sur l'ajout d'aujourd'hui (filet '|| git add ...' dans le workflow).",
            f"Généré par croissance_git/generer_publication_git.py sur {git('rev-parse', '--short', a.ref).strip()} "
            f"(commits de bot depuis {a.depuis}).",
        ],
        "workflows": {},
    }
    for cle, (prefixe, ajout) in SUIVIS.items():
        noms = git("log", a.ref, f"--since={a.depuis}T00:00:00Z", "--no-merges", "--author=archetype-foot-bot",
                   "--author=github-actions", f"--grep=^{prefixe}", "--name-only", "--format=").split()
        motifs = sorted({motif(n) for n in noms if n in arbre})
        # motifs datés : gardés seulement s'ils couvrent un fichier encore présent (déjà assuré) ; on ne généralise rien d'autre
        couverts = sum(1 for f in arbre if any(fnmatch.fnmatchcase(f, m) for m in motifs))
        conf["workflows"][cle] = {
            "mode": "observation",
            "message_de_commit": prefixe,
            "ajout_actuel": ajout,
            "chemins": motifs,
            "_mesure": {"motifs": len(motifs), "fichiers_de_l_arbre_couverts": couverts},
        }
        print(f"{cle:10} {len(motifs):4} motifs, {couverts} fichiers de l'arbre couverts")
    with open(a.sortie, "w", encoding="utf-8") as fh:
        json.dump(conf, fh, ensure_ascii=False, indent=1)
        fh.write("\n")


if __name__ == "__main__":
    main()
