# -*- coding: utf-8 -*-
"""Garde-fous de l'exécution automatique (workflow .github/workflows/selector.yml).

1. `declenchement` : le gel automatique n'est autorisé qu'après une « Calibration P1 (mode parallèle) »
   - terminée avec succès (conclusion == success : jamais après un échec, une annulation, un dépassement de délai…) ;
   - exécutée sur la branche main de ce dépôt (jamais depuis une autre branche ni un fork) ;
   - dont le « Pipeline quotidien » qui l'a précédée sur main a lui aussi réussi : la calibration se lance après CHAQUE fin du
     pipeline, même en échec (le 04/12/2026, le pipeline 47438978831 a échoué à 23:04:33 et la calibration 47443703181 est partie
     à 23:04:37). Si l'API GitHub ne répond pas, le gel est refusé.
   Le lancement manuel (workflow_dispatch) reste possible, depuis main seulement : c'est une décision humaine.
2. `perimetre` : avant chaque push, les fichiers des commits envoyés sur main doivent tous être dans data/selector/.

Ces décisions sont des fonctions pures, testées dans tests/test_archetype_selector.py ; la ligne de commande ne fait que lire
l'environnement GitHub Actions et écrire `lancer=true|false` dans $GITHUB_OUTPUT."""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
import urllib.request

CALIBRATION = "Calibration P1 (mode parallèle)"
PIPELINE = "Pipeline quotidien Archetype Foot"
PIPELINE_FICHIER = "pipeline.yml"
BRANCHE = "main"
PERIMETRE = "data/selector/"
TOLERANCE_S = 300          # la calibration est créée quelques secondes après la fin du pipeline qui la déclenche


def _instant(t: str) -> dt.datetime:
    return dt.datetime.fromisoformat(t.replace("Z", "+00:00"))


def pipeline_amont(calibration: dict, pipelines: list[dict]) -> dict | None:
    """Le dernier pipeline terminé sur main avant le départ de la calibration (celui dont elle lit les données)."""
    depart = _instant(calibration["created_at"]) + dt.timedelta(seconds=TOLERANCE_S)
    c = [p for p in pipelines if p.get("head_branch") == BRANCHE and p.get("status") == "completed" and p.get("updated_at")
         and _instant(p["updated_at"]) <= depart]
    return max(c, key=lambda p: _instant(p["updated_at"])) if c else None


def decision(evenement: str, charge: dict, depot: str, ref: str, pipelines: list[dict] | None) -> tuple[bool, str]:
    """(lancer ?, motif). `pipelines` : derniers passages du pipeline quotidien (API GitHub), None si l'API n'a pas répondu."""
    if evenement == "workflow_dispatch":
        if ref != f"refs/heads/{BRANCHE}":
            return False, f"lancement manuel depuis {ref} refusé : le sélecteur ne se lance que depuis {BRANCHE}"
        return True, f"lancement manuel depuis {BRANCHE}"
    if evenement != "workflow_run":
        return False, f"événement {evenement!r} non prévu : aucun gel"
    w = charge.get("workflow_run") or {}
    nom, fin, branche = w.get("name"), w.get("conclusion"), w.get("head_branch")
    origine = ((w.get("head_repository") or {}).get("full_name"))
    if nom != CALIBRATION:
        return False, f"déclenché par {nom!r} et non par {CALIBRATION!r} : aucun gel"
    if fin != "success":
        return False, f"calibration {w.get('id')} terminée en {fin!r} : aucun gel (données du jour possiblement incomplètes)"
    if branche != BRANCHE or origine != depot:
        return False, f"calibration {w.get('id')} exécutée sur {origine}:{branche}, pas sur {depot}:{BRANCHE} : aucun gel"
    if w.get("event") == "pull_request":
        return False, f"calibration {w.get('id')} lancée par une pull request : aucun gel"
    if pipelines is None:
        return False, "API GitHub injoignable : impossible de vérifier que le pipeline quotidien a réussi, aucun gel"
    p = pipeline_amont(w, pipelines)
    if p is None:
        return False, f"aucun {PIPELINE!r} terminé sur {BRANCHE} avant la calibration {w.get('id')} : aucun gel"
    if p.get("conclusion") != "success":
        return False, (f"{PIPELINE!r} {p.get('id')} (fini le {p.get('updated_at')}) terminé en {p.get('conclusion')!r} : "
                       f"la calibration {w.get('id')} a tourné sur des données non actualisées, aucun gel")
    return True, f"calibration {w.get('id')} réussie sur {BRANCHE}, après le pipeline {p.get('id')} réussi"


def hors_perimetre(fichiers: list[str]) -> list[str]:
    return sorted(f for f in fichiers if f and not f.startswith(PERIMETRE))


def _pipelines(depot: str, jeton: str | None) -> list[dict] | None:
    url = f"https://api.github.com/repos/{depot}/actions/workflows/{PIPELINE_FICHIER}/runs?branch={BRANCHE}&status=completed&per_page=50"
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", **({"Authorization": f"Bearer {jeton}"} if jeton else {})})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)["workflow_runs"]
    except Exception as e:  # noqa: BLE001 - toute erreur d'API = refus
        print(f"API GitHub : {e}", file=sys.stderr)
        return None


def _sortie(cle: str, val: str):
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            f.write(f"{cle}={val}\n")


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["declenchement"]:
        ev = os.environ.get("GITHUB_EVENT_NAME", ""); chemin = os.environ.get("GITHUB_EVENT_PATH")
        charge = json.load(open(chemin, encoding="utf-8")) if chemin and os.path.exists(chemin) else {}
        depot = os.environ.get("GITHUB_REPOSITORY", "")
        pip = _pipelines(depot, os.environ.get("GITHUB_TOKEN")) if ev == "workflow_run" else []
        ok, motif = decision(ev, charge, depot, os.environ.get("GITHUB_REF", ""), pip)
        print(("GEL AUTORISÉ : " if ok else "GEL REFUSÉ : ") + motif)
        _sortie("lancer", "true" if ok else "false")
        if os.environ.get("GITHUB_STEP_SUMMARY"):
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
                f.write(("**Gel autorisé** : " if ok else "**Gel refusé** : ") + motif + "\n")
        return 0
    if argv[:1] == ["perimetre"]:
        base = argv[1] if len(argv) > 1 else f"origin/{BRANCHE}"
        noms = subprocess.run(["git", "diff", "--name-only", f"{base}..HEAD"], capture_output=True, text=True, check=True).stdout.split("\n")
        mauvais = hors_perimetre(noms)
        print("périmètre respecté : " + (", ".join(n for n in noms if n) or "aucun fichier") if not mauvais
              else "HORS PÉRIMÈTRE, push refusé : " + ", ".join(mauvais))
        return 1 if mauvais else 0
    print("usage : python -m archetype_selector.automatisation declenchement|perimetre [base]", file=sys.stderr)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
