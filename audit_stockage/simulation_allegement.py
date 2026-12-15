"""Mesure (et non estimation) du gain d'une réécriture d'historique, sur des COPIES JETABLES → AUDIT_SIMULATION_ALLEGEMENT.json.

SÉCURITÉ — ce script ne réécrit jamais l'historique du projet :
- il travaille sur une copie (`cp -a`) d'un clone miroir désigné par AUDIT_GIT_DIR, dans un dossier temporaire ;
- il refuse de démarrer si AUDIT_GIT_DIR est le dépôt de travail du projet ;
- dans chaque copie, il SUPPRIME tous les remotes avant toute opération : aucun push n'est possible ;
- chaque copie est effacée après la mesure.

Pour chaque scénario : les références de la copie sont ramenées aux SHA relevés (REFERENCES_RELEVEES.tsv), puis
`git filter-repo --invert-paths --paths-from-file` retire les chemins du scénario (pris dans AUDIT_CLASSEMENT.json,
historique compris), puis `git reflog expire --expire=now --all`, `git gc --prune=now` et `git repack -a -d` ramènent
tout à un seul pack, mesuré en octets. La référence (« base ») subit exactement les mêmes commandes, sans filtre.

Mesures par scénario : taille du pack (historique complet, toutes références), nombre d'objets, taille d'un clone
superficiel de main (`git rev-list --objects -n 1` | `git pack-objects`), c'est-à-dire ce que télécharge chaque
workflow (`actions/checkout`, fetch-depth 1), et taille de l'arbre de main.

Usage : AUDIT_GIT_DIR=/chemin/miroir.git python audit_stockage/simulation_allegement.py [scenario ...]
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import commun as c  # noqa: E402


def sh(args, cwd, entree=None):
    r = subprocess.run(args, cwd=str(cwd), input=entree, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if r.returncode != 0:
        raise RuntimeError(f"{' '.join(map(str, args))} : {r.stderr.decode(errors='replace')[-2000:]}")
    return r.stdout


def scenarios(classement: dict) -> dict[str, list[str]]:
    fichiers = classement["fichiers"]
    sc = {"base": []}
    for lot in range(1, 8):
        sc[f"lot{lot}"] = [f["chemin"] for f in fichiers if f["lot"] == lot and f["decision"] in ("externaliser", "historique_seulement")]
    sc["artefacts_regeneres"] = [f["chemin"] for f in fichiers if f["nature"] == "artefact_regenere"]
    sc["lots_1_a_7"] = [f["chemin"] for f in fichiers if f["lot"] and f["decision"] in ("externaliser", "historique_seulement")]
    return sc


def mesurer(git_dir: Path, ref_main: str) -> dict:
    packs = list((git_dir / "objects" / "pack").glob("*.pack"))
    taille_pack = sum(p.stat().st_size for p in packs)
    objets = int(sh(["git", "count-objects", "-v"], git_dir).decode().split("in-pack: ")[1].split()[0])
    liste = sh(["git", "rev-list", "--objects", "-n", "1", ref_main], git_dir)
    superficiel = len(sh(["git", "pack-objects", "--stdout", "-q"], git_dir, entree=b"\n".join(l.split(b" ")[0] for l in liste.splitlines()) + b"\n"))
    arbre = sum(int(l.split()[3]) for l in sh(["git", "ls-tree", "-r", "-l", ref_main], git_dir).decode().splitlines())
    return {"pack_octets": taille_pack, "packs": len(packs), "objets": objets, "clone_superficiel_main_octets": superficiel,
            "arbre_main_octets": arbre}


def executer(nom: str, chemins: list[str], miroir: Path, refs: dict[str, str], dossier_tmp: Path) -> dict:
    t0 = time.time()
    copie = dossier_tmp / f"{nom}.git"
    shutil.copytree(miroir, copie, symlinks=True)
    try:
        for remote in sh(["git", "remote"], copie).decode().split():
            sh(["git", "remote", "remove", remote], copie)  # aucun push possible depuis la copie
        assert sh(["git", "remote"], copie).strip() == b""
        # Références ramenées au relevé ; toute autre référence est supprimée.
        existantes = sh(["git", "for-each-ref", "--format=%(refname)"], copie).decode().split()
        for r in existantes:
            if r not in refs:
                sh(["git", "update-ref", "-d", r], copie)
        sh(["git", "update-ref", "--stdin"], copie, entree="".join(f"update {r} {s}\n" for r, s in refs.items()).encode())
        if chemins:
            liste = copie / "chemins_retires.txt"
            liste.write_text("".join(f"literal:{p}\n" for p in sorted(set(chemins))), encoding="utf-8")
            sh([sys.executable, "-m", "git_filter_repo", "--force", "--quiet", "--invert-paths", "--paths-from-file", str(liste),
                "--refs", *sorted(refs)], copie)
            liste.unlink()
        sh(["git", "reflog", "expire", "--expire=now", "--all"], copie)
        sh(["git", "gc", "--prune=now", "-q"], copie)
        sh(["git", "repack", "-a", "-d", "-q"], copie)
        res = mesurer(copie, "refs/heads/main")
        res["chemins_retires"] = len(set(chemins))
        res["duree_secondes"] = round(time.time() - t0, 1)
        return res
    finally:
        shutil.rmtree(copie, ignore_errors=True)


def main():
    miroir = Path(os.environ.get("AUDIT_GIT_DIR", "")).resolve()
    if not miroir or not (miroir / "objects").is_dir():
        sys.exit("AUDIT_GIT_DIR doit désigner un clone miroir (bare).")
    if miroir == (c.RACINE / ".git").resolve() or miroir == c.RACINE.resolve():
        sys.exit("Refus : AUDIT_GIT_DIR désigne le dépôt de travail du projet.")
    refs = {}
    for ligne in (c.DOSSIER / "REFERENCES_RELEVEES.tsv").read_text(encoding="utf-8").splitlines():
        if ligne.strip():
            sha, nom = ligne.split("\t")
            refs[nom] = sha
    classement = json.loads((c.DOSSIER / "AUDIT_CLASSEMENT.json").read_text(encoding="utf-8"))
    tous = scenarios(classement)
    choisis = sys.argv[1:] or list(tous)
    sortie = c.DOSSIER / "AUDIT_SIMULATION_ALLEGEMENT.json"
    resultat = json.loads(sortie.read_text(encoding="utf-8")) if sortie.exists() else {"scenarios": {}}
    resultat.update({
        "mission": "Mission 1 — mesure du gain d'une réécriture d'historique sur copies jetables (rien n'est poussé)",
        "reference": c.reference(),
        "methode": __doc__.strip(),
        "outils": {"git": sh(["git", "--version"], c.RACINE).decode().strip(),
                   "git_filter_repo": sh([sys.executable, "-m", "git_filter_repo", "--version"], c.RACINE).decode().strip()},
    })
    with tempfile.TemporaryDirectory(dir=os.environ.get("AUDIT_TMP")) as tmp:
        for nom in choisis:
            print(f"scénario {nom} ({len(set(tous[nom]))} chemins)…", flush=True)
            resultat["scenarios"][nom] = executer(nom, tous[nom], miroir, refs, Path(tmp))
            resultat["genere_le"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
            c.ecrire_json(sortie, resultat)
            print("   ", resultat["scenarios"][nom], flush=True)
    base = resultat["scenarios"].get("base")
    if base:
        for nom, r in resultat["scenarios"].items():
            r["gain_pack_octets"] = base["pack_octets"] - r["pack_octets"]
            r["gain_pack_pourcent"] = round(100 * r["gain_pack_octets"] / base["pack_octets"], 1)
            r["gain_clone_superficiel_octets"] = base["clone_superficiel_main_octets"] - r["clone_superficiel_main_octets"]
            r["gain_arbre_octets"] = base["arbre_main_octets"] - r["arbre_main_octets"]
        c.ecrire_json(sortie, resultat)


if __name__ == "__main__":
    main()
