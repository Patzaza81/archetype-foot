#!/usr/bin/env python3
"""Indexe les fichiers à publier pour un workflow (étapes « Publier » de pipeline.yml et journal.yml).

Réglages : config/publication_git.json, un bloc par workflow.

  mode « observation » (départ, AUCUN changement de comportement) : exécute exactement l'ajout d'aujourd'hui
      (`git add <ajout_actuel>`), puis signale les fichiers indexés qui ne correspondent à aucun motif de « chemins »
      (annotation ::warning:: et résumé du run). Rien n'est retiré de la publication.
  mode « ciblee » (plus tard, décision de Patrick) : même ajout, puis désindexe les fichiers hors « chemins »
      (ils restent dans le dossier de travail, jamais supprimés) et les signale.
      Prérequis avant de l'activer sur pipeline.yml : mettre les restes non indexés de côté avant le rebase
      (`git stash push -u`, comme journal.yml), sinon `git rebase` refuse et le repli « remet_artefacts_du_run » prend la main.

Codes de sortie : 0 = ajout fait ; 2 = réglages illisibles ou workflow inconnu (le workflow retombe alors sur son
ajout d'aujourd'hui grâce au filet `|| git add ...`) ; autre = l'ajout git lui-même a échoué (comme aujourd'hui).
"""
import argparse
import fnmatch
import json
import os
import subprocess
import sys

MAX_LISTE = 60


def git(*a, **kw):
    return subprocess.run(["git", *a], check=True, **kw)


def indexes():
    sortie = subprocess.run(["git", "diff", "--cached", "--name-only", "-z", "--no-renames"],
                            capture_output=True, check=True).stdout.decode("utf-8", "surrogateescape")
    return [f for f in sortie.split("\0") if f]


def couvert(chemin, motifs):
    return any(fnmatch.fnmatchcase(chemin, m) for m in motifs)


def resume(cle, mode, total, hors, retires, fichier_resume):
    lignes = [f"### Publication Git — {cle} (mode {mode})", "",
              f"- fichiers indexés : {total}",
              f"- hors liste config/publication_git.json : {len(hors)}" + (" (désindexés)" if retires else " (publiés comme avant)")]
    if hors:
        lignes += ["", "| fichier hors liste |", "|---|"] + [f"| `{f}` |" for f in hors[:MAX_LISTE]]
        if len(hors) > MAX_LISTE:
            lignes.append(f"| … et {len(hors) - MAX_LISTE} autres |")
    if fichier_resume:
        with open(fichier_resume, "a", encoding="utf-8") as fh:
            fh.write("\n".join(lignes) + "\n")
    for f in hors[:MAX_LISTE]:
        etat = "non publié (mode ciblée)" if retires else "publié, mais absent de config/publication_git.json"
        print(f"::warning title=Publication Git ({cle})::{f} : {etat}")
    print(f"[ajout_cible] {cle} ({mode}) : {total} indexés, {len(hors)} hors liste")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("workflow")
    ap.add_argument("--config", default="config/publication_git.json")
    ap.add_argument("--sans-rapport", action="store_true", help="ajout seul (deuxième passage d'un même run)")
    a = ap.parse_args(argv)
    try:
        with open(a.config, encoding="utf-8") as fh:
            bloc = json.load(fh)["workflows"][a.workflow]
        mode = bloc["mode"]
        ajout = list(bloc["ajout_actuel"])
        motifs = list(bloc["chemins"])
        if mode not in ("observation", "ciblee") or not ajout or not all(isinstance(m, str) for m in motifs):
            raise ValueError(f"réglage invalide (mode={mode!r})")
    except Exception as e:  # réglages absents ou faux : on rend la main au filet du workflow
        print(f"::warning title=Publication Git ({a.workflow})::réglages illisibles ({e}) : ajout d'origine utilisé")
        return 2

    git("add", *ajout)  # ajout d'aujourd'hui, à l'identique (une erreur ici fait échouer l'étape comme avant)
    tout = indexes()
    hors = [f for f in tout if not couvert(f, motifs)]
    retires = mode == "ciblee" and bool(hors)
    if retires:
        for i in range(0, len(hors), 200):
            git("reset", "-q", "--", *hors[i:i + 200])
    if not a.sans_rapport:
        resume(a.workflow, mode, len(tout), hors, retires, os.environ.get("GITHUB_STEP_SUMMARY"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
