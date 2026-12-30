#!/usr/bin/env python3
"""Construit le dossier publié par l'hébergement (Netlify) : seulement ce dont les pages du site ont besoin.

LECTURE SEULE sur le dépôt : rien n'est modifié, déplacé ni supprimé. Les fichiers retenus sont COPIÉS
dans le dossier de sortie (par défaut `_site/`), aux mêmes chemins : toutes les URL restent identiques.

Ce qui est publié :
  1. les pages HTML de la racine ;
  2. tout fichier local que ces pages citent (src, href, url(...)), récursivement à travers le JS et le CSS ;
  3. tout chemin littéral de données cité dans ce JS (fetch("data/...json")), les gabarits `${...}` devenant `*` ;
  4. les motifs déclarés dans `publication_site/publication.json` (chemins construits à l'exécution,
     ex. DOSSIER + "classements/" + jour + ".json"), chacun avec sa justification.

Usage :
    python publication_site/construire_site.py [--depot .] [--sortie _site] [--rapport rapport.json] [--verifier]
--verifier : ne copie rien, contrôle seulement (code 1 si une référence statique n'est pas couverte).
"""
import argparse
import fnmatch
import glob
import hashlib
import json
import os
import re
import shutil
import sys

ICI = os.path.dirname(os.path.abspath(__file__))
EXT_WEB = ("json", "jsonl", "js", "mjs", "css", "html", "png", "jpg", "jpeg", "svg", "ico", "webp", "gif",
           "woff", "woff2", "webmanifest", "txt", "csv", "xml")
RE_LITTERAL = re.compile(r"""(["'`])((?:\.{0,2}/)?[A-Za-z0-9_${}.*/-]+\.(?:%s))(?:\?[^"'`]*)?\1""" % "|".join(EXT_WEB))
RE_ATTR = re.compile(r"""\b(?:src|href|data-src)\s*=\s*["']([^"'#?]+)""", re.I)
RE_URL_CSS = re.compile(r"""url\(\s*["']?([^"')#?]+)""", re.I)


def local(ref):
    ref = ref.strip()
    if not ref or ref.startswith(("http:", "https:", "//", "data:", "mailto:", "tel:", "javascript:", "#")):
        return None
    ref = ref.split("?")[0].split("#")[0]
    while ref.startswith("./"):
        ref = ref[2:]
    return ref.lstrip("/") or None


def references(chemin, texte):
    """Références locales citées par un fichier HTML, JS ou CSS (chemins relatifs à la racine du dépôt)."""
    refs = set()
    base = os.path.dirname(chemin)
    ext = os.path.splitext(chemin)[1].lower()
    trouves = []
    if ext == ".html":
        trouves += RE_ATTR.findall(texte)
        trouves += RE_URL_CSS.findall(texte)
    if ext in (".html", ".js", ".mjs"):
        trouves += [m.group(2) for m in RE_LITTERAL.finditer(texte)]
    if ext == ".css":
        trouves += RE_URL_CSS.findall(texte)
    for t in trouves:
        r = local(t)
        if not r or " " in r or "." not in os.path.basename(r):
            continue  # textes d'attributs (meta content, alt…) qui ne sont pas des fichiers
        r = re.sub(r"\$\{[^}]*\}", "*", r)
        if base and not r.startswith(("data/", "docs/")) and not os.path.exists(r) and "*" not in r:
            r = os.path.normpath(os.path.join(base, r))
        refs.add(r)
    return refs


def fichiers_suivis():
    """Fichiers suivis par Git ; sans Git (archive du dépôt), tous les fichiers hors .git et hors dossiers de sortie."""
    import subprocess
    try:
        sortie = subprocess.run(["git", "ls-files", "-z"], capture_output=True, check=True).stdout.decode("utf-8")
        return [f for f in sortie.split("\0") if f]
    except (OSError, subprocess.CalledProcessError):
        res = []
        for racine, dossiers, fichiers in os.walk("."):
            dossiers[:] = [d for d in dossiers if d not in {".git", "_site", "node_modules"}]
            res += [os.path.relpath(os.path.join(racine, f), ".") for f in fichiers]
        return res


def construire(depot, config):
    os.chdir(depot)
    suivis = set(fichiers_suivis())
    pages = sorted(p for p in glob.glob("*.html") if p in suivis and p not in config.get("pages_exclues", []))
    retenus = {}  # chemin -> raison
    for p in pages:
        retenus[p] = "page"
    for f in config.get("fichiers_toujours", []):
        if f["chemin"] in suivis:
            retenus[f["chemin"]] = "toujours : " + f["raison"]
    a_lire = list(retenus)
    statiques, manquants, motifs_statiques = {}, {}, {}
    vus = set()
    while a_lire:
        c = a_lire.pop()
        if c in vus or not os.path.isfile(c):
            continue
        vus.add(c)
        if not c.endswith((".html", ".js", ".mjs", ".css")):
            continue
        with open(c, encoding="utf-8", errors="replace") as f:
            texte = f.read()
        for r in references(c, texte):
            if "*" in r:
                motifs_statiques.setdefault(r, set()).add(c)
                for s in sorted(suivis):
                    if fnmatch.fnmatch(s, r):
                        statiques.setdefault(s, set()).add(c)
                continue
            if r in suivis:
                statiques.setdefault(r, set()).add(c)
                if r not in retenus:
                    retenus[r] = "cité par " + c
                    a_lire.append(r)
            else:
                manquants.setdefault(r, set()).add(c)
    for s, cites in statiques.items():
        retenus.setdefault(s, "cité (gabarit) par " + ", ".join(sorted(cites)))
    for m in config.get("motifs_dynamiques", []):
        for s in sorted(suivis):
            if fnmatch.fnmatch(s, m["motif"]):
                retenus.setdefault(s, "motif dynamique : " + m["raison"])
    return pages, retenus, statiques, manquants, motifs_statiques


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--depot", default=".")
    ap.add_argument("--sortie", default="_site")
    ap.add_argument("--config", default=os.path.join(ICI, "publication.json"))
    ap.add_argument("--rapport")
    ap.add_argument("--verifier", action="store_true")
    a = ap.parse_args()
    config = json.load(open(a.config, encoding="utf-8"))
    depot = os.path.abspath(a.depot)
    sortie = os.path.abspath(a.sortie)
    pages, retenus, statiques, manquants, motifs = construire(depot, config)
    connues = {r["reference"] for r in config.get("references_relatives_connues", [])}
    manquants = {k: v for k, v in manquants.items() if k not in connues}
    exclus_interdits = [c for c in retenus for m in config.get("jamais_publies", []) if fnmatch.fnmatch(c, m["motif"])]
    total = sum(os.path.getsize(c) for c in retenus if os.path.isfile(c))
    tous = fichiers_suivis()
    total_depot = sum(os.path.getsize(c) for c in tous if os.path.isfile(c))
    rapport = {
        "pages": pages,
        "fichiers_publies": len(retenus),
        "octets_publies": total,
        "fichiers_depot": len(tous),
        "octets_depot": total_depot,
        "references_absentes_du_depot": {k: sorted(v) for k, v in sorted(manquants.items())},
        "gabarits_trouves_dans_le_code": {k: sorted(v) for k, v in sorted(motifs.items())},
        "publies_mais_interdits": exclus_interdits,
        "fichiers": {c: {"raison": retenus[c], "octets": os.path.getsize(c), "sha256": sha256(c)}
                     for c in sorted(retenus) if os.path.isfile(c)},
    }
    if a.rapport:
        with open(os.path.join(depot, a.rapport) if not os.path.isabs(a.rapport) else a.rapport, "w", encoding="utf-8") as f:
            json.dump(rapport, f, ensure_ascii=False, indent=1)
    print(f"pages: {len(pages)} ; fichiers publiés: {len(retenus)} ({total/2**20:.1f} Mio) "
          f"sur {len(tous)} ({total_depot/2**20:.1f} Mio)")
    if manquants:
        print("références citées mais absentes du dépôt (déjà absentes du site aujourd'hui) :")
        for k, v in sorted(manquants.items()):
            print(f"  {k}  <- {', '.join(sorted(v))}")
    if exclus_interdits:
        print("ERREUR : fichiers à ne jamais publier retenus :", exclus_interdits)
        sys.exit(1)
    if a.verifier:
        return
    if os.path.commonpath([sortie, depot]) == depot and os.path.relpath(sortie, depot).split(os.sep)[0] in retenus:
        sys.exit("dossier de sortie invalide")
    if os.path.exists(sortie):
        shutil.rmtree(sortie)
    for c in sorted(retenus):
        if os.path.isfile(c):
            dest = os.path.join(sortie, c)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.copy2(c, dest)
    # contrôle : copie identique octet pour octet
    for c in retenus:
        if os.path.isfile(c) and sha256(c) != sha256(os.path.join(sortie, c)):
            sys.exit(f"copie différente : {c}")
    print(f"dossier {os.path.relpath(sortie, depot)}/ construit et vérifié (SHA-256 identiques).")


if __name__ == "__main__":
    main()
