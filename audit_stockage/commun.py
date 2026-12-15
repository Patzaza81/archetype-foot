"""Outils communs de l'audit de stockage (Mission 1, lecture seule).

Aucun script de ce dossier n'écrit ailleurs que dans `audit_stockage/` : ils lisent l'arbre et les objets Git
au SHA de référence (`git ls-tree`, `git cat-file`), jamais la copie de travail, pour que le résultat ne dépende
ni d'une modification locale ni du moment où le dépôt a été cloné.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

DOSSIER = Path(__file__).resolve().parent
RACINE = DOSSIER.parent
REFERENCE_JSON = DOSSIER / "REFERENCE.json"


def reference() -> dict:
    """SHA de référence (état figé de main au début de l'audit)."""
    return json.loads(REFERENCE_JSON.read_text(encoding="utf-8"))


def git(*args: str, entree: bytes | None = None, cwd: Path | None = None) -> bytes:
    res = subprocess.run(
        ["git", "-c", "core.quotepath=off", *args],
        cwd=str(cwd or RACINE), input=entree, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    if res.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} : {res.stderr.decode(errors='replace')}")
    return res.stdout


def ls_tree(ref: str) -> list[dict]:
    """Fichiers de l'arbre `ref` : mode, blob, taille (octets), chemin."""
    sortie = git("ls-tree", "-r", "-l", "-z", "--full-tree", ref)
    fichiers = []
    for ligne in sortie.split(b"\0"):
        if not ligne:
            continue
        meta, chemin = ligne.split(b"\t", 1)
        mode, typ, blob, taille = meta.split()
        if typ != b"blob":  # sous-modules : aucun dans ce dépôt (vérifié par git-sizer)
            raise RuntimeError(f"objet inattendu {typ!r} pour {chemin!r}")
        fichiers.append({"mode": mode.decode(), "blob": blob.decode(), "taille": int(taille), "chemin": chemin.decode()})
    return fichiers


def lire_blobs(blobs: list[str]):
    """Itère (blob, contenu) avec un seul processus `git cat-file --batch`."""
    proc = subprocess.Popen(["git", "cat-file", "--batch"], cwd=str(RACINE), stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    try:
        for b in blobs:
            proc.stdin.write(b.encode() + b"\n")
            proc.stdin.flush()
            entete = proc.stdout.readline().split()
            if len(entete) != 3:
                raise RuntimeError(f"cat-file : réponse inattendue pour {b} : {entete!r}")
            taille = int(entete[2])
            contenu = proc.stdout.read(taille)
            proc.stdout.read(1)  # saut de ligne final
            yield b, contenu
    finally:
        proc.stdin.close()
        proc.wait()


def sha256(octets: bytes) -> str:
    return hashlib.sha256(octets).hexdigest()


# --------------------------------------------------------------------------------------------------
# Familles : description du rôle d'un fichier d'après son chemin (règles ordonnées, la première gagne).
# La famille ne décide pas du classement (externaliser / conserver / ne jamais toucher) : ce classement
# croise la famille avec l'activité Git, les lecteurs et les écrivains (voir classement.py).
# --------------------------------------------------------------------------------------------------
REGLES_FAMILLE: list[tuple[str, str]] = [
    (r"^\.github/workflows/", "logiciel/workflows"),
    (r"\.(npz|npy|pkl|pickle|parquet|feather)$", "recherche/artefacts-binaires"),
    (r"^(experiences_[^/]+|etude_[^/]+)/", "recherche/etudes"),
    (r"^data/.*\.(png|jpg|jpeg)$", "diagnostic/captures-ecran"),
    (r"^IMG_[^/]*\.(png|jpg|jpeg)$", "diagnostic/captures-ecran"),
    (r"^cache_[^/]+\.json$", "caches/racine"),
    (r"^[^/]+\.jsonl$", "journaux/moteurs"),
    (r"\.ya?ml$", "logiciel/workflows"),
    (r"^\.github/", "logiciel/github"),
    (r"^audit_stockage/", "audit/stockage"),
    (r"^tests/fixtures/", "tests/fixtures"),
    (r"^tests/", "tests/code"),
    (r"^docs/apercus/", "documentation/apercus"),
    (r"^docs/.*\.(json|jsonl|csv|gz|txt)$", "documentation/resultats-etudes"),
    (r"^docs/", "documentation/textes"),
    (r"^ci_rapport/", "diagnostic/ci"),
    (r"^diagnostic/", "diagnostic/captures"),
    (r"^config/", "configuration/projet"),
    (r"^etudes/", "recherche/etudes"),
    (r"^evaluation/", "recherche/evaluation"),
    (r"^archive/", "archives/archetype-model"),
    (r"^historique_pronostics/", "archives/historique-pronostics"),
    (r"^data/football_data/snapshots/", "football-data/snapshots"),
    (r"^data/football_data/raw/", "football-data/raw-saison-en-cours"),
    (r"^data/football_data/normalized/", "football-data/normalized-saison-en-cours"),
    (r"^data/football_data/", "football-data/autres"),
    (r"^data/inventaire/", "football-data/inventaire"),
    (r"^data/bloc_saisons/", "modeles/bloc-saisons"),
    (r"^data/pat_selection/base_historique", "pat-selection/historique"),
    (r"^data/archive_test/", "archives/archive-test"),
    (r"^data/indices/", "archives/indices"),
    (r"^data/controles/archive_dedoublonnage", "archives/archive-test-versions-retirees"),
    (r"^data/historique_europe/", "recherche/historique-europe"),
    (r"^data/historique_permanent/", "archives/historique-permanent"),
    (r"^data/(calibration_p1|historique_med)/", "modeles/calibrations"),
    (r"^data/renseignements/", "journaux/renseignements"),
    (r"^data/v3/journal/", "journaux/moteurs"),
    (r"^data/v/historique/", "journaux/moteurs"),
    (r"^data/.*(journal|registre)[^/]*\.(jsonl|jsonl\.gz)$", "journaux/moteurs"),
    (r"^data/[^/]+/.*(journal|registre)[^/]*\.json$", "journaux/moteurs"),
    (r"^data/accueil/historique/", "journaux/moteurs"),
    (r"^data/", "donnees/production"),
    (r"^netlify/", "logiciel/netlify-functions"),
    (r"\.py$", "logiciel/python"),
    (r"\.js$", "logiciel/javascript"),
    (r"\.(html|htm)$", "site/pages"),
    (r"\.css$", "site/styles"),
    (r"\.(png|jpg|jpeg|gif|svg|ico|webp|woff2?)$", "site/medias"),
    (r"^(netlify\.toml|_headers|_redirects|wrangler\.jsonc|\.assetsignore|\.gitignore|requirements\.txt|CLAUDE\.md|pytest\.ini)$", "configuration/projet"),
    (r"\.md$", "documentation/textes"),
    (r"^[^/]+/[^/]+\.json$", "configuration/parametres-modules"),  # ex. moteur_sigma/parametres.json
    (r"^[^/]+/.*\.json$", "configuration/parametres-modules"),
    (r"^[^/]+\.(json|txt)$", "donnees/racine"),
]
_REGLES = [(re.compile(m), f) for m, f in REGLES_FAMILLE]

EXTENSIONS_CODE = {".py", ".js", ".mjs", ".html", ".htm", ".css", ".yml", ".yaml", ".sh", ".toml", ".jsonc"}


def famille(chemin: str) -> str:
    for motif, fam in _REGLES:
        if motif.search(chemin):
            return fam
    return "autre"


def extension(chemin: str) -> str:
    nom = os.path.basename(chemin).lower()
    for double in (".jsonl.gz", ".json.gz", ".csv.gz", ".tar.gz"):
        if nom.endswith(double):
            return double
    return os.path.splitext(nom)[1]


def format_reel(contenu: bytes, ext: str) -> str:
    """Format d'après les premiers octets (les extensions peuvent mentir)."""
    tete = contenu[:8]
    if tete.startswith(b"\x1f\x8b"):
        return "gzip"
    if tete.startswith(b"\x89PNG"):
        return "png"
    if tete[:3] == b"\xff\xd8\xff":
        return "jpeg"
    if tete.startswith(b"PK\x03\x04"):
        return "zip"
    if tete.startswith(b"%PDF"):
        return "pdf"
    if b"\0" in contenu[:4096]:
        return "binaire"
    return "texte"


def ecrire_json(chemin: Path, donnees, indent: int | None = 1) -> None:
    chemin.write_text(json.dumps(donnees, ensure_ascii=False, indent=indent, sort_keys=False) + "\n", encoding="utf-8")
