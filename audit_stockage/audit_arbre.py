"""Inventaire physique de l'arbre au SHA de référence → AUDIT_STOCKAGE_INITIAL.json.

Pour chaque fichier : chemin, taille exacte (octets), SHA-256, blob Git, extension, format réel (premiers octets),
taille décompressée et SHA-256 du contenu décompressé pour les .gz, validité JSON/JSONL, dates Git (création,
dernière modification), nombre de commits de main qui l'ont touché (total, 7 et 30 derniers jours), famille,
publication Netlify et Cloudflare (règles .assetsignore, limite de 25 Mio par fichier de Cloudflare).

La date de modification du système de fichiers n'est PAS utilisée : dans un clone elle vaut l'heure du clonage.
La « date de modification » est celle du dernier commit de l'historique de main qui a changé le fichier.

Usage : python audit_stockage/audit_arbre.py
"""
from __future__ import annotations

import gzip
import io
import json
import subprocess
import sys
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone

sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import commun as c  # noqa: E402

LIMITE_CLOUDFLARE = 25 * 1024 * 1024  # 25 Mio par fichier (Workers Static Assets)
AVERTISSEMENT_GITHUB = 50 * 1024 * 1024  # avertissement GitHub au push
REFUS_GITHUB = 100 * 1024 * 1024  # refus GitHub au push


def activite_main(ref: str, ts_ref: int) -> dict:
    """Par chemin : premier et dernier commit de l'historique de `ref`, nombre de commits (total, 7 j, 30 j)."""
    sortie = c.git("log", ref, "--no-renames", "--format=@@%H %ct", "--name-only").decode("utf-8")
    act: dict[str, dict] = {}
    commit = ts = None
    for ligne in sortie.splitlines():
        if ligne.startswith("@@"):
            commit, ts = ligne[2:].split()
            ts = int(ts)
            continue
        if not ligne:
            continue
        a = act.setdefault(ligne, {"n": 0, "n7": 0, "n30": 0, "dernier": None, "premier": None})
        a["n"] += 1
        if ts_ref - ts <= 7 * 86400:
            a["n7"] += 1
        if ts_ref - ts <= 30 * 86400:
            a["n30"] += 1
        if a["dernier"] is None:  # git log va du plus récent au plus ancien
            a["dernier"] = (commit, ts)
        a["premier"] = (commit, ts)
    return act


def ignores_cloudflare(chemins: list[str]) -> dict[str, str]:
    """Chemins exclus par .assetsignore, calculés DEUX fois (git check-ignore et pathspec) puis comparés."""
    regles = (c.RACINE / ".assetsignore").read_text(encoding="utf-8")
    fichier_regles = str(c.RACINE / ".assetsignore")
    # 1) git check-ignore --no-index, avec .assetsignore comme fichier d'exclusion global.
    res = subprocess.run(
        ["git", "-c", f"core.excludesFile={fichier_regles}", "check-ignore", "--no-index", "-v", "-z", "--stdin"],
        cwd=str(c.RACINE), input="\0".join(chemins).encode() + b"\0", stdout=subprocess.PIPE, check=False,
    )
    morceaux = res.stdout.split(b"\0")
    par_git = {}
    for i in range(0, len(morceaux) - 3, 4):
        source, ligne, motif, chemin = (x.decode() for x in morceaux[i:i + 4])
        if source.endswith(".assetsignore"):
            par_git[chemin] = f".assetsignore:{ligne}:{motif}"
    # 2) pathspec (implémentation indépendante de la syntaxe gitignore).
    try:
        import pathspec
        spec = pathspec.PathSpec.from_lines("gitwildmatch", regles.splitlines())
        par_pathspec = {p for p in chemins if spec.match_file(p)}
    except ImportError:  # pragma: no cover
        par_pathspec = None
    return {"par_git": par_git, "par_pathspec": par_pathspec}


def analyse_contenu(contenu: bytes, ext: str) -> dict:
    info: dict = {"format_reel": c.format_reel(contenu, ext)}
    donnees = contenu
    if info["format_reel"] == "gzip":
        try:
            donnees = gzip.decompress(contenu)
            info["taille_decompressee"] = len(donnees)
            info["sha256_decompresse"] = c.sha256(donnees)
            info["gzip_valide"] = True
        except Exception as e:  # archive corrompue : signalée, jamais ignorée
            info["gzip_valide"] = False
            info["erreur"] = f"gzip illisible : {e}"
            return info
    base = ext.replace(".gz", "") if ext.endswith(".gz") else ext
    if base == ".json":
        try:
            obj = json.loads(donnees)
            info["json_valide"] = True
            info["json_racine"] = type(obj).__name__
            info["json_elements_racine"] = len(obj) if isinstance(obj, (list, dict)) else None
        except Exception as e:
            info["json_valide"] = False
            info["erreur"] = f"JSON illisible : {str(e)[:120]}"
    elif base == ".jsonl":
        lignes = [l for l in donnees.split(b"\n") if l.strip()]
        invalides = 0
        for l in lignes:
            try:
                json.loads(l)
            except Exception:
                invalides += 1
        info["jsonl_lignes"] = len(lignes)
        info["jsonl_lignes_invalides"] = invalides
    elif base in (".csv", ".txt"):
        info["lignes"] = donnees.count(b"\n")
    return info


def main() -> None:
    t0 = time.time()
    ref = c.reference()
    sha = ref["sha_reference"]
    ts_ref = int(c.git("show", "-s", "--format=%ct", sha).decode().strip())
    fichiers = c.ls_tree(sha)
    chemins = [f["chemin"] for f in fichiers]
    act = activite_main(sha, ts_ref)
    cf = ignores_cloudflare(chemins)
    blobs = {f["blob"] for f in fichiers}

    contenus = {}
    for blob, contenu in c.lire_blobs(sorted(blobs)):
        contenus[blob] = {"sha256": c.sha256(contenu), "taille_lue": len(contenu)}
        contenus[blob]["_analyse"] = None
        contenus[blob]["_contenu"] = contenu

    sortie = []
    for f in sorted(fichiers, key=lambda x: x["chemin"]):
        ch = f["chemin"]
        ext = c.extension(ch)
        cont = contenus[f["blob"]]
        if cont["taille_lue"] != f["taille"]:
            raise RuntimeError(f"taille incohérente pour {ch} : ls-tree {f['taille']} / lu {cont['taille_lue']}")
        if cont["_analyse"] is None:
            cont["_analyse"] = analyse_contenu(cont["_contenu"], ext)
        a = act.get(ch)
        exclu_git = cf["par_git"].get(ch)
        exclu_ps = (ch in cf["par_pathspec"]) if cf["par_pathspec"] is not None else None
        entree = {
            "chemin": ch,
            "taille_octets": f["taille"],
            "sha256": cont["sha256"],
            "blob_git": f["blob"],
            "mode": f["mode"],
            "extension": ext,
            **cont["_analyse"],
            "famille": c.famille(ch),
            "suivi_par_git": True,
            "date_creation": datetime.fromtimestamp(a["premier"][1], timezone.utc).isoformat() if a else None,
            "commit_creation": a["premier"][0] if a else None,
            "date_derniere_modification": datetime.fromtimestamp(a["dernier"][1], timezone.utc).isoformat() if a else None,
            "commit_derniere_modification": a["dernier"][0] if a else None,
            "jours_depuis_modification": round((ts_ref - a["dernier"][1]) / 86400, 2) if a else None,
            "commits_main_total": a["n"] if a else 0,
            "commits_main_30j": a["n30"] if a else 0,
            "commits_main_7j": a["n7"] if a else 0,
            "publie_netlify": True,  # netlify.toml : publish = "." sans exclusion ni étape de build
            "publie_cloudflare": exclu_git is None,
            "regle_assetsignore": exclu_git,
            "cloudflare_controle_pathspec_identique": (exclu_ps == (exclu_git is not None)) if exclu_ps is not None else None,
            "depasse_limite_cloudflare_25mio": f["taille"] > LIMITE_CLOUDFLARE,
            "bloque_cloudflare": (exclu_git is None) and f["taille"] > LIMITE_CLOUDFLARE,
            "depasse_avertissement_github_50mio": f["taille"] > AVERTISSEMENT_GITHUB,
        }
        sortie.append(entree)

    # Totaux et agrégats (vérifiés par verifier_audit.py).
    par_famille = defaultdict(lambda: {"fichiers": 0, "octets": 0})
    par_dossier1 = defaultdict(lambda: {"fichiers": 0, "octets": 0})
    par_dossier2 = defaultdict(lambda: {"fichiers": 0, "octets": 0})
    for e in sortie:
        parts = e["chemin"].split("/")
        for d, cle in ((par_famille, e["famille"]),
                       (par_dossier1, parts[0] if len(parts) > 1 else "(racine)"),
                       (par_dossier2, "/".join(parts[:2]) if len(parts) > 2 else (parts[0] if len(parts) > 1 else "(racine)"))):
            d[cle]["fichiers"] += 1
            d[cle]["octets"] += e["taille_octets"]
    tri = lambda d: dict(sorted(d.items(), key=lambda kv: -kv[1]["octets"]))  # noqa: E731
    doublons = defaultdict(list)
    for e in sortie:
        doublons[e["sha256"]].append(e["chemin"])
    doublons_decomp = defaultdict(list)  # même contenu une fois décompressé (ex. x.jsonl et x.jsonl.gz)
    for e in sortie:
        doublons_decomp[e.get("sha256_decompresse") or e["sha256"]].append(e["chemin"])
    total = sum(e["taille_octets"] for e in sortie)
    resultat = {
        "mission": "Mission 1 — audit physique (lecture seule)",
        "genere_le": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "reference": ref,
        "methode": {
            "source": "git ls-tree -r -l et git cat-file --batch au SHA de référence (pas la copie de travail)",
            "date_modification": "date (committer) du dernier commit de l'historique de main qui a changé le fichier ; la date du système de fichiers d'un clone n'a pas de sens",
            "netlify": "netlify.toml : publish = '.', commande de build sans effet : tout fichier suivi est publié (à confirmer sur la liste de fichiers d'un déploiement Netlify, non accessible depuis cette session)",
            "cloudflare": "wrangler.jsonc : assets.directory = '.' ; exclusions = .assetsignore (syntaxe gitignore), calculées par git check-ignore et recontrôlées par la bibliothèque pathspec",
        },
        "totaux": {
            "fichiers": len(sortie),
            "octets": total,
            "mio": round(total / 1048576, 2),
            "fichiers_non_suivis_dans_le_checkout": "voir journal des commandes (0 au moment de l'audit)",
            "octets_publies_netlify": sum(e["taille_octets"] for e in sortie if e["publie_netlify"]),
            "octets_publies_cloudflare": sum(e["taille_octets"] for e in sortie if e["publie_cloudflare"]),
            "fichiers_publies_cloudflare": sum(1 for e in sortie if e["publie_cloudflare"]),
            "fichiers_bloquants_cloudflare": [e["chemin"] for e in sortie if e["bloque_cloudflare"]],
            "fichiers_plus_25mio": [e["chemin"] for e in sortie if e["depasse_limite_cloudflare_25mio"]],
            "fichiers_plus_50mio": [e["chemin"] for e in sortie if e["depasse_avertissement_github_50mio"]],
            "desaccords_pathspec_git_check_ignore": [e["chemin"] for e in sortie if e["cloudflare_controle_pathspec_identique"] is False],
            "fichiers_illisibles": [e["chemin"] for e in sortie if "erreur" in e],
        },
        "par_famille": tri(par_famille),
        "par_dossier_niveau1": tri(par_dossier1),
        "par_dossier_niveau2": tri(par_dossier2),
        "par_extension": dict(Counter(e["extension"] for e in sortie).most_common()),
        "doublons_contenu_identique": [v for v in doublons.values() if len(v) > 1],
        "doublons_apres_decompression": [v for v in doublons_decomp.values() if len(v) > 1 and any(p.endswith(".gz") for p in v)],
        "fichiers": sortie,
        "duree_secondes": round(time.time() - t0, 1),
    }
    c.ecrire_json(c.DOSSIER / "AUDIT_STOCKAGE_INITIAL.json", resultat)
    print(f"{len(sortie)} fichiers, {total} octets ({total/1048576:.2f} Mio) ; durée {resultat['duree_secondes']} s")


if __name__ == "__main__":
    main()
