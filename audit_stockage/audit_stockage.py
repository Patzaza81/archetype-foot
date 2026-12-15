#!/usr/bin/env python3
"""Mission 1 — audit physique du stockage et cartographie des dépendances (LECTURE SEULE).

Ce script ne modifie, ne déplace, ne compresse ni ne supprime aucun fichier du dépôt.
Il lit l'arbre de travail et l'historique Git (toutes les références locales, y compris
refs/remotes/origin/*) et écrit ses résultats UNIQUEMENT dans le dossier de sortie.

Usage (depuis un clone COMPLET, non superficiel, avec toutes les branches distantes) :

    python audit_stockage/audit_stockage.py --depot . --sortie audit_stockage \
        [--filter-repo-analysis CHEMIN/filter-repo/analysis] [--git-sizer-json git_sizer.json] \
        [--poids-branches refs_weight.txt]

Sorties :
    AUDIT_STOCKAGE_INITIAL.json     inventaire de chaque fichier suivi (taille, SHA-256, format, dates, usages, classement)
    AUDIT_DEPENDANCES_DONNEES.json  lecteurs / écrivains de chaque groupe de données, avec références de code
    AUDIT_OBJETS_GIT.json           objets Git, poids historique par chemin / dossier / extension, doublons, branches
    PLAN_MIGRATION_LOTS.json        classement externaliser / conserver / ne jamais toucher + lots de migration
"""
import argparse
import ast
import collections
import datetime as dt
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import sys

# --------------------------------------------------------------------------------------
# Outils
# --------------------------------------------------------------------------------------

def git(depot, *args):
    return subprocess.run(["git", "-C", depot, *args], check=True, capture_output=True,
                          text=True, errors="replace").stdout


def sha256_fichier(chemin):
    h = hashlib.sha256()
    with open(chemin, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def jour(ts):
    return dt.datetime.fromtimestamp(int(ts), dt.timezone.utc).strftime("%Y-%m-%d")


def iso(ts):
    return dt.datetime.fromtimestamp(int(ts), dt.timezone.utc).isoformat()


EXT_CODE = {".py", ".js", ".mjs", ".cjs", ".html", ".yml", ".yaml", ".toml", ".jsonc", ".sh"}
EXT_ASSET = {".css", ".png", ".jpg", ".jpeg", ".svg", ".ico", ".webp", ".gif", ".woff", ".woff2"}


def format_fichier(chemin):
    nom = os.path.basename(chemin).lower()
    for double in (".json.gz", ".jsonl.gz", ".csv.gz", ".tar.gz"):
        if nom.endswith(double):
            return double[1:]
    ext = os.path.splitext(nom)[1]
    return ext[1:] if ext else "(sans extension)"


RE_DATE = re.compile(r"(?<!\d)(19|20)\d{2}-\d{2}-\d{2}(?!\d)")
RE_DATE8 = re.compile(r"(?<!\d)(19|20)\d{6}(?!\d)")
RE_MOIS = re.compile(r"(?<!\d)(19|20)\d{2}-\d{2}(?![\d-])")


def motif_groupe(chemin):
    """Regroupe les fichiers datés d'un même dossier (archive_test/2026-10-01.json.gz -> archive_test/{date}.json.gz)."""
    d, n = os.path.split(chemin)
    n2 = RE_DATE.sub("{date}", n)
    n2 = RE_DATE8.sub("{date}", n2)
    n2 = RE_MOIS.sub("{mois}", n2)
    # sous-dossiers de saisons / dates : data/football_data/snapshots/2425/E0.csv -> .../{saison}/E0.csv
    parties = d.split("/") if d else []
    parties2 = []
    for p in parties:
        if re.fullmatch(r"\d{4}", p) or re.fullmatch(r"\d{4}[-_]\d{2,4}", p):
            parties2.append("{saison}")
        elif RE_DATE.fullmatch(p) or RE_MOIS.fullmatch(p):
            parties2.append("{date}")
        else:
            parties2.append(p)
    return "/".join(parties2 + [n2]) if parties2 else n2


# --------------------------------------------------------------------------------------
# Classement des fichiers
# --------------------------------------------------------------------------------------

PROTEGES = {  # Feuille de route, section 4 : ne jamais toucher pendant la migration
    "calculs.py": "Pas de modification fonctionnelle",
    "run_pipeline.py": "Pas de modification des calculs",
    "scraper_details.py": "Pas de modification de la collecte métier",
    "contrat_moteur.py": "Passerelle unique des données d'équipes",
}
DOSSIERS_MOTEURS = ("moteur_", "megapower/", "alpha_serie/", "matrice_scenarios/", "pat_selection/",
                    "archetype_model/", "moteur_v2_6_9.py", "meilleures_selections/", "archetype_selector/",
                    "journal/", "renseignements/", "sources_calendrier/", "export_moteur/")


CAPTURES = ("diagnostic/", "tests/fixtures/", "docs/apercus/")


def nature(chemin):
    ext = os.path.splitext(chemin)[1].lower()
    if chemin.startswith(".github/workflows/"):
        return "workflow"
    if chemin.startswith("tests/"):
        return "test"
    if chemin.startswith(CAPTURES):
        return "donnee"  # pages tierces capturées : données de diagnostic, pas du code
    if chemin.endswith(".md") or (chemin.startswith("docs/") and ext not in {".json", ".jsonl", ".gz", ".csv", ".py",
                                                                           ".js", ".html", ".npz"}):
        return "documentation"
    if chemin.startswith("config/") or chemin in {"netlify.toml", "wrangler.jsonc", ".assetsignore", "_headers",
                                                  ".gitignore", "requirements.txt"} or chemin.endswith("parametres.json"):
        return "configuration"
    if ext in EXT_CODE:
        return "code"
    if ext in EXT_ASSET:
        return "asset_site"
    return "donnee"


def est_moteur(chemin):
    return chemin.startswith(DOSSIERS_MOTEURS) or os.path.basename(chemin).startswith("moteur_")


def famille(chemin):
    """Famille logique (alignée sur l'arborescence R2 proposée dans la feuille de route)."""
    c = chemin
    if c.startswith("data/football_data/"):
        return "football-data"
    if c.startswith("data/bloc_saisons/") or c.startswith("data/calibration_p1/") or c.startswith("data/historique_med/"):
        return "models"
    if c.startswith("data/pat_selection/base_historique"):
        return "pat-selection/historical"
    if c.startswith("data/pat_selection/"):
        return "pat-selection/journaux"
    if c.startswith(("data/archive_test/", "data/indices/", "archive/", "data/historique_permanent/",
                     "data/corners_cartons_archive", "data/controles/")):
        return "archetype-test"
    if c.startswith("historique_pronostics"):
        return "archetype-test/historique-pronostics"
    if c.startswith(("data/historique_europe/", "data/europe/", "data/europe_gamma/", "data/selections/",
                     "data/sigma_europe/")):
        return "research/europe-international"
    if c.startswith(("etudes/", "evaluation/", "data/inventaire/", "fixture_rejeu", "diagnostic/", "ci_rapport/",
                     "docs/")) and nature(c) == "donnee":
        return "research/etudes"
    if c.endswith((".jsonl", ".jsonl.gz")) or "/journal" in c or c.startswith(("journal", "data/journal")) \
            or "/carnet" in c or c.startswith("data/v/historique/"):
        return "journals"
    if os.path.basename(c).startswith("cache_") or c in {"precalcul.json", "precalcul_leger.json", "data.json",
                                                          "etat_systeme.json", "controle_saisons.json"} \
            or os.path.basename(c).startswith("matchs_"):
        return "production/etat-pipeline"
    return "data/divers"


# --------------------------------------------------------------------------------------
# Programme principal
# --------------------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--depot", default=".")
    ap.add_argument("--sortie", default="audit_stockage")
    ap.add_argument("--filter-repo-analysis")
    ap.add_argument("--git-sizer-json")
    ap.add_argument("--poids-branches")
    ap.add_argument("--branche-principale", default="refs/remotes/origin/main")
    a = ap.parse_args()
    depot = os.path.abspath(a.depot)
    os.makedirs(a.sortie, exist_ok=True)
    journal_cmd = []

    def g(*args):
        journal_cmd.append("git " + " ".join(args))
        return git(depot, *args)

    maintenant = dt.datetime.now(dt.timezone.utc)
    sha_main = g("rev-parse", a.branche_principale).strip()
    sha_head = g("rev-parse", "HEAD").strip()
    if g("rev-parse", "--is-shallow-repository").strip() != "false":
        sys.exit("Clone superficiel : l'audit de l'historique exige un clone complet.")

    # ---------------- Arbre courant ----------------
    arbre = {}
    for ligne in g("ls-tree", "-r", "-l", "--full-tree", sha_main).splitlines():
        meta, chemin = ligne.split("\t", 1)
        mode, typ, sha, taille = meta.split()
        if typ != "blob":
            continue
        arbre[chemin] = {"blob": sha, "taille": int(taille), "mode": mode}
    noms_base = collections.Counter(os.path.basename(c) for c in arbre)

    # ---------------- Historique : log brut ----------------
    commits_main = set(g("rev-list", a.branche_principale).split())
    log = g("log", "--all", "--no-renames", "--raw", "--no-abbrev", "--format=C %H %ct %P")
    hist = collections.defaultdict(lambda: {"commits_main": 0, "commits_toutes_refs": 0, "jours": set(),
                                            "jours_main": set(), "premier": None, "dernier": None,
                                            "dernier_main": None, "blobs": set(), "commits_30j_main": 0})
    blob_premier_ts = {}
    blob_chemins = collections.defaultdict(set)
    commits_par_jour_main = collections.Counter()
    commit, ts = None, None
    limite_30j = maintenant.timestamp() - 30 * 86400
    for ligne in log.splitlines():
        if ligne.startswith("C "):
            p = ligne.split()
            commit, ts = p[1], int(p[2])
            if commit in commits_main:
                commits_par_jour_main[jour(ts)] += 1
            continue
        if not ligne.startswith(":"):
            continue
        meta, chemin = ligne.split("\t", 1)
        m = meta.split()
        nouveau, statut = m[3], m[4]
        h = hist[chemin]
        h["commits_toutes_refs"] += 1
        h["jours"].add(jour(ts))
        h["premier"] = ts if h["premier"] is None else min(h["premier"], ts)
        h["dernier"] = ts if h["dernier"] is None else max(h["dernier"], ts)
        if commit in commits_main:
            h["commits_main"] += 1
            h["jours_main"].add(jour(ts))
            h["dernier_main"] = ts if h["dernier_main"] is None else max(h["dernier_main"], ts)
            if ts >= limite_30j:
                h["commits_30j_main"] += 1
        if statut != "D" and set(nouveau) != {"0"}:
            h["blobs"].add(nouveau)
            blob_chemins[nouveau].add(chemin)
            blob_premier_ts[nouveau] = min(blob_premier_ts.get(nouveau, ts), ts)
    for chemin, info in arbre.items():
        blob_chemins[info["blob"]].add(chemin)
    for ligne in g("rev-list", "--objects", "--all").splitlines():
        p = ligne.split(" ", 1)
        if len(p) == 2 and p[0] not in blob_chemins:
            blob_chemins[p[0]].add(p[1])

    # ---------------- Objets Git ----------------
    objets = {}
    for ligne in g("cat-file", "--batch-all-objects",
                   "--batch-check=%(objectname) %(objecttype) %(objectsize) %(objectsize:disk) %(deltabase)").splitlines():
        sha, typ, taille, disque, base = ligne.split()
        objets[sha] = (typ, int(taille), int(disque), base)
    count_objects = dict(l.split(": ", 1) for l in g("count-objects", "-v").splitlines())
    total_disque = sum(o[2] for o in objets.values())
    par_type = collections.defaultdict(lambda: [0, 0, 0])
    for typ, taille, disque, _ in objets.values():
        par_type[typ][0] += 1
        par_type[typ][1] += taille
        par_type[typ][2] += disque

    # poids historique par chemin (taille non compressée et taille sur disque dans le pack)
    poids_chemin = collections.defaultdict(lambda: [0, 0, 0])  # versions, octets bruts, octets disque
    for sha, chemins in blob_chemins.items():
        if sha not in objets or objets[sha][0] != "blob":
            continue
        _, taille, disque, _ = objets[sha]
        part = disque / len(chemins)
        for c in chemins:
            poids_chemin[c][0] += 1
            poids_chemin[c][1] += taille
            poids_chemin[c][2] += part

    # filter-repo --analyze (outil de référence, sert de contrôle croisé)
    fr = {}
    if a.filter_repo_analysis:
        with open(os.path.join(a.filter_repo_analysis, "path-all-sizes.txt"), encoding="utf-8", errors="replace") as f:
            for ligne in f:
                m = re.match(r"\s*(\d+)\s+(\d+)\s+(<present>|\d{4}-\d{2}-\d{2})\s+(.*)$", ligne)
                if m:
                    fr[m.group(4)] = {"brut": int(m.group(1)), "pack": int(m.group(2)),
                                      "supprime_le": None if m.group(3) == "<present>" else m.group(3)}

    # ---------------- Code : index des références ----------------
    fichiers_code = [c for c in arbre if os.path.splitext(c)[1].lower() in EXT_CODE and not c.startswith(CAPTURES)]
    lignes_code = {}
    index = collections.defaultdict(list)
    RE_TOK = re.compile(r"[A-Za-z0-9_.\-]+")
    for c in fichiers_code:
        try:
            with open(os.path.join(depot, c), encoding="utf-8", errors="replace") as f:
                lignes = f.read().splitlines()
        except OSError:
            continue
        lignes_code[c] = lignes
        for i, l in enumerate(lignes):
            for t in set(RE_TOK.findall(l)):
                index[t].append((c, i))

    # graphe d'import Python (analyse statique, rien n'est exécuté)
    modules = {}
    for c in fichiers_code:
        if c.endswith(".py"):
            mod = c[:-3].replace("/", ".")
            if mod.endswith(".__init__"):
                mod = mod[: -len(".__init__")]
            modules[mod] = c
    importe_par = collections.defaultdict(set)
    for c in fichiers_code:
        if not c.endswith(".py"):
            continue
        try:
            arbre_ast = ast.parse("\n".join(lignes_code[c]))
        except SyntaxError:
            continue
        pkg = c[:-3].replace("/", ".").rsplit(".", 1)[0] if "/" in c else ""
        for n in ast.walk(arbre_ast):
            noms = []
            if isinstance(n, ast.Import):
                noms = [x.name for x in n.names]
            elif isinstance(n, ast.ImportFrom):
                base = n.module or ""
                if n.level:
                    parts = pkg.split(".") if pkg else []
                    parts = parts[: len(parts) - (n.level - 1)] if n.level > 1 else parts
                    base = ".".join(p for p in parts + ([base] if base else []) if p)
                noms = [base] + [f"{base}.{x.name}" for x in n.names]
            for nom in noms:
                while nom:
                    if nom in modules and modules[nom] != c:
                        importe_par[modules[nom]].add(c)
                        break
                    nom = nom.rsplit(".", 1)[0] if "." in nom else ""

    # workflows : scripts exécutés, chemins publiés par commit, planification
    workflows = {}
    RE_PY = re.compile(r"python3?\s+(?:-u\s+)?(?:-m\s+([\w.]+)|([\w./-]+\.py))")
    for c in fichiers_code:
        if not c.startswith(".github/workflows/"):
            continue
        texte = "\n".join(lignes_code[c])
        scripts = set()
        for m in RE_PY.finditer(texte):
            if m.group(1):
                mod = m.group(1)
                scripts.add(modules.get(mod) or modules.get(mod + ".__main__") or mod)
                if mod + ".__main__" in modules:
                    scripts.add(modules[mod])
            else:
                scripts.add(m.group(2).lstrip("./"))
        ajouts = []
        for l in lignes_code[c]:
            m = re.search(r"git add (.*)$", re.sub(r"\$\{\{[^}]*\}\}", "*", l))
            if m:
                chemins = [x.strip("\"'") for x in m.group(1).split() if not x.startswith("-") and not x.startswith("#")]
                ajouts += chemins or ["."]  # « git add -A » sans chemin = tout le dépôt
        workflows[c] = {
            "crons": re.findall(r"cron:\s*[\"']([^\"']+)[\"']", texte),
            "declenchement_manuel": "workflow_dispatch" in texte,
            "concurrence": re.findall(r"group:\s*([\w.-]+)", texte),
            "fetch_depth": re.findall(r"fetch-depth:\s*(\d+)", texte),
            "scripts_executes": sorted(scripts),
            "chemins_commites": sorted(set(ajouts)),
            "git_add_A": bool(re.search(r"git add -A", texte)),
            "pousse_sur_main": bool(re.search(r"git push( origin HEAD:main)?\s*($|\|\||&&|;)", texte, re.M)
                                     or "HEAD:main" in texte),
        }

    def workflows_executant(fichier):
        return sorted(w for w, i in workflows.items() if fichier in i["scripts_executes"])

    def publie_par(chemin):
        res = []
        for w, i in workflows.items():
            for motif in i["chemins_commites"]:
                m = motif.rstrip("/")
                if motif == "." or chemin == m or chemin.startswith(m + "/") or fnmatch.fnmatch(chemin, m):
                    res.append(w)
                    break
        return sorted(res)

    # pages : quels JS chaque page HTML charge
    pages_de_js = collections.defaultdict(set)
    for c in fichiers_code:
        if c.endswith(".html"):
            for l in lignes_code[c]:
                for src in re.findall(r"<script[^>]+src=[\"']([^\"'?#]+)", l):
                    pages_de_js[src.lstrip("./")].add(c)

    # ---------------- Données : groupes et références ----------------
    groupes = collections.defaultdict(list)
    candidats = [c for c in arbre if nature(c) in {"donnee", "asset_site"} or (nature(c) == "test" and not c.endswith(".py"))]
    freres = collections.defaultdict(list)
    for c in candidats:
        m = motif_groupe(c)
        freres[(os.path.dirname(m), format_fichier(c))].append(c)

    def groupe_dossier(c):
        """Dossiers de fichiers homogènes lus par chemin construit (ex. un CSV par championnat) -> dossier/*.ext."""
        m = motif_groupe(c)
        d = os.path.dirname(m)
        sib = freres[(d, format_fichier(c))]
        if len(sib) < 6:
            return m
        noms = [os.path.basename(x).split(".")[0] for x in sib]
        codes = all(len(n) <= 5 and n.upper() == n for n in noms)
        if "{" in d or codes or c.startswith(("tests/fixtures/", "diagnostic/", "docs/apercus/")):
            return f"{d}/*.{format_fichier(c)}"
        return m

    for c in candidats:
        groupes[groupe_dossier(c)].append(c)

    RE_ECRIT = re.compile(r"""(open\([^)]*['"](w|a|wb|ab|wt|at|x)['"]|\.dump\(|\.write|ecri|écri|to_csv|savefig|"""
                          r"""ajoute_ligne|append_|gzip\.open\([^)]*['"](wt|wb|at|ab)['"]|>>|git add)""", re.I)
    RE_LIT = re.compile(r"""(open\(|\.load\(|read_csv|\.read|lire|charge|fetch\(|loads\()""", re.I)

    def references(groupe, fichiers):
        exemple = fichiers[0]
        d, n = os.path.split(groupe)
        composantes_dir = [p for p in d.split("/") if p and not p.startswith("{") and p != "data"]
        GENERIQUES = {"raw", "normalized", "sources", "journal", "sorties"}
        if n.startswith("*."):
            utiles = [p for p in composantes_dir if p not in GENERIQUES] or composantes_dir
            cles = [utiles[-1]] if utiles else []
            exige = []
            composantes_dir = utiles
        elif "{" in n:
            prefixe = n.split("{")[0].rstrip("_-.") or None
            leaf = composantes_dir[-1] if composantes_dir else None
            cles = [leaf] if leaf else ([prefixe] if prefixe else [])
            exige = [t for t in [prefixe] if t]
        else:
            cles = [n]
            exige = []
        trouve = {}
        for cle in cles:
            for (cf, i) in index.get(cle, []):
                if cf == exemple:
                    continue
                lignes = lignes_code[cf]
                fen = " ".join(lignes[max(0, i - 4): i + 5])
                if exige and not all(t in fen for t in exige):
                    continue
                if "{" in n or n.startswith("*."):
                    # le dossier doit apparaître comme un chemin (entre guillemets ou entre /), pas comme un mot
                    comme_chemin = all(re.search(r"[\"'/]" + re.escape(p) + r"[\"'/]", fen) for p in composantes_dir)
                    feuille = composantes_dir[-1] if composantes_dir else None
                    feuille_ok = feuille and re.search(r"[\"'/]" + re.escape(feuille) + r"[\"'/]", fen)
                    conf = "dossier" if composantes_dir and comme_chemin else ("dossier_partiel" if feuille_ok else "ambigu")
                else:
                    chemin_ex = exemple if "{" not in groupe else None
                    if chemin_ex and chemin_ex in fen:
                        conf = "chemin_complet"
                    elif composantes_dir and all(p in fen for p in composantes_dir):
                        conf = "composantes_du_chemin"
                    elif noms_base[n] == 1:
                        conf = "nom_unique"
                    else:
                        conf = "ambigu"
                ligne = lignes[i].strip()
                mode = "ecriture" if RE_ECRIT.search(fen if cf.endswith((".yml", ".yaml")) else ligne) \
                    else ("lecture" if RE_LIT.search(fen) else "reference")
                cle_ref = (cf, i)
                if cle_ref not in trouve:
                    trouve[cle_ref] = {"fichier": cf, "ligne": i + 1, "extrait": ligne[:200],
                                       "confiance": conf, "mode": mode}
        return sorted(trouve.values(), key=lambda r: (r["fichier"], r["ligne"]))

    # Lecteurs dont le chemin est construit à partir d'une autre variable (invisibles à la recherche statique),
    # vérifiés en lisant le code. Marqués « verifie_manuellement ».
    LECTEURS_VERIFIES = {
        "historique_pronostics/{mois}.json": [
            ("historique_mensuel.py", "FICHIER = \"historique_pronostics.json\" ; dossier = os.path.splitext(FICHIER)[0] "
             "(seul lecteur/écrivain autorisé, docs/CLAUDE_DATA.md)", "lecture_ecriture"),
        ],
    }

    def type_lecteur(cf):
        if cf.startswith(".github/workflows/"):
            return "workflow"
        if cf.startswith("tests/"):
            return "test"
        if cf.endswith((".html", ".js")) and not cf.startswith("netlify/"):
            return "page_application"
        if cf.startswith("netlify/"):
            return "fonction_netlify"
        if os.path.basename(cf) in PROTEGES:
            return "protege"
        if est_moteur(cf):
            return "moteur"
        if cf.startswith(("etudes/", "evaluation/", "diagnostic/", "docs/")):
            return "etude"
        return "pipeline_ou_outil"

    dependances = {}
    for grp, fichiers in sorted(groupes.items()):
        refs = references(grp, fichiers)
        for cf, extrait, mode in LECTEURS_VERIFIES.get(grp, []):
            refs.insert(0, {"fichier": cf, "ligne": None, "extrait": extrait, "confiance": "verifie_manuellement",
                            "mode": mode})
        fiables = [r for r in refs if r["confiance"] != "ambigu"]
        lecteurs = sorted({r["fichier"] for r in fiables})
        indirect = set()
        front = [x for x in lecteurs if x.endswith(".py")]
        for _ in range(2):  # deux niveaux d'import
            nxt = []
            for x in front:
                for y in importe_par.get(x, ()):
                    if y not in indirect and y not in lecteurs:
                        indirect.add(y)
                        nxt.append(y)
            front = nxt
        wf = set()
        for x in set(lecteurs) | indirect:
            wf.update(workflows_executant(x))
        for x in lecteurs:
            if x.startswith(".github/workflows/"):
                wf.add(x)
        pages = set()
        for x in lecteurs:
            if x.endswith(".html"):
                pages.add(x)
            elif x.endswith(".js"):
                pages.update(pages_de_js.get(x, ()))
        taille = sum(arbre[f]["taille"] for f in fichiers)
        dependances[grp] = {
            "fichiers": len(fichiers),
            "taille_octets": taille,
            "famille": famille(fichiers[0]),
            "lecteurs_directs": [{"fichier": x, "type": type_lecteur(x),
                                  "modes": sorted({r["mode"] for r in fiables if r["fichier"] == x})} for x in lecteurs],
            "lecteurs_indirects_par_import": sorted(indirect),
            "workflows": sorted(wf),
            "pages_application": sorted(pages),
            "moteurs": sorted({x for x in set(lecteurs) | indirect if type_lecteur(x) == "moteur"}),
            "proteges_concernes": sorted({x for x in set(lecteurs) | indirect if os.path.basename(x) in PROTEGES}),
            "publie_par_workflows": sorted({w for f in fichiers for w in publie_par(f)}),
            "references": refs[:60],
            "references_total": len(refs),
            "references_ambigues": len(refs) - len(fiables),
            "orphelin_probable": not fiables,
        }

    # ---------------- Inventaire fichier par fichier ----------------
    assetsignore = []
    p_ai = os.path.join(depot, ".assetsignore")
    if os.path.exists(p_ai):
        assetsignore = [l.strip() for l in open(p_ai, encoding="utf-8") if l.strip() and not l.startswith("#")]

    def ignore_cloudflare(c):
        for m in assetsignore:
            m2 = m.rstrip("/")
            if fnmatch.fnmatch(c, m2) or c.startswith(m2 + "/") or fnmatch.fnmatch(os.path.basename(c), m2):
                return True
        return False

    gitignore = []
    p_gi = os.path.join(depot, ".gitignore")
    if os.path.exists(p_gi):
        gitignore = [l.strip() for l in open(p_gi, encoding="utf-8") if l.strip() and not l.startswith("#")]

    fichiers_inv = []
    groupe_de = {f: grp for grp, fs in groupes.items() for f in fs}
    debut = maintenant.timestamp()
    for c in sorted(arbre):
        info = arbre[c]
        chemin_abs = os.path.join(depot, c)
        present = os.path.isfile(chemin_abs)
        taille_disque = os.path.getsize(chemin_abs) if present else None
        mtime = iso(os.path.getmtime(chemin_abs)) if present else None
        h = hist.get(c)
        nat = nature(c)
        grp = groupe_de.get(c)
        dep = dependances.get(grp) if grp else None
        jours_main = len(h["jours_main"]) if h else 0
        age_jours = (debut - h["dernier_main"]) / 86400 if h and h["dernier_main"] else None
        if h and h["dernier_main"] and h["premier"]:
            duree = max(1.0, (h["dernier_main"] - h["premier"]) / 86400)
            ratio_jours = jours_main / duree
        else:
            ratio_jours = 0
        regenere_quotidien = bool(h and h["commits_30j_main"] >= 20)
        if nat != "donnee":
            statut = "logiciel"
        elif os.path.basename(c).startswith("cache_") or c.startswith(("diagnostic/", "ci_rapport/")):
            statut = "temporaire_reconstructible"
        elif c.endswith((".jsonl", ".jsonl.gz")) or (grp and "journal" in grp):
            statut = "journal_ajout_seul" if c.endswith((".jsonl", ".jsonl.gz")) else "journal_ou_historique_genere"
        elif age_jours is not None and age_jours > 7 and not regenere_quotidien:
            statut = "historique_fige_de_fait"
        elif regenere_quotidien:
            statut = "production_regeneree"
        else:
            statut = "production_ou_recente"
        fichiers_inv.append({
            "chemin": c,
            "taille_octets": info["taille"],
            "taille_disque_octets": taille_disque,
            "sha256": sha256_fichier(chemin_abs) if present else None,
            "blob_git_sha1": info["blob"],
            "format": format_fichier(c),
            "nature": nat,
            "famille": famille(c) if nat == "donnee" else None,
            "groupe": grp,
            "date_modification_fichier": mtime,
            "premier_commit": iso(h["premier"]) if h and h["premier"] else None,
            "dernier_commit_main": iso(h["dernier_main"]) if h and h["dernier_main"] else None,
            "commits_main": h["commits_main"] if h else 0,
            "commits_main_30j": h["commits_30j_main"] if h else 0,
            "jours_distincts_modifies_main": jours_main,
            "ratio_jours_modifies": round(ratio_jours, 3),
            "versions_historiques": len(h["blobs"]) if h else 1,
            "poids_historique_brut_octets": int(poids_chemin[c][1]),
            "poids_historique_pack_octets": int(poids_chemin[c][2]),
            "poids_historique_pack_filter_repo_octets": fr.get(c, {}).get("pack"),
            "dans_git": True,
            "statut": statut,
            "regenere_quotidiennement": regenere_quotidien,
            "servi_par_netlify": True,  # netlify.toml : publish = "." (tout le dépôt est publié)
            "servi_par_cloudflare": (not ignore_cloudflare(c)) and info["taille"] <= 25 * 1024 * 1024,
            "ignore_cloudflare": ignore_cloudflare(c),
            "utilise_par_application": bool(dep and dep["pages_application"]) or (nat in {"code", "asset_site"} and c.endswith((".html", ".js", ".css"))),
            "utilise_par_moteur": bool(dep and dep["moteurs"]) or est_moteur(c),
            "utilise_par_workflow": bool(dep and dep["workflows"]),
            "publie_par_workflows": publie_par(c),
            "protege": c in PROTEGES or c.startswith(".github/workflows/") or est_moteur(c) and nat == "code",
        })

    # ---------------- Doublons ----------------
    par_blob = collections.defaultdict(list)
    for c, info in arbre.items():
        par_blob[info["blob"]].append(c)
    doublons_arbre = sorted(([{"blob": b, "taille_octets": arbre[cs[0]]["taille"], "chemins": sorted(cs),
                               "octets_redondants": arbre[cs[0]]["taille"] * (len(cs) - 1)}
                              for b, cs in par_blob.items() if len(cs) > 1]), key=lambda d: -d["octets_redondants"])
    doublons_hist = sorted(([{"blob": b, "taille_octets": objets[b][1], "chemins": sorted(cs)[:20], "nb_chemins": len(cs)}
                             for b, cs in blob_chemins.items() if len(cs) > 1 and b in objets and objets[b][0] == "blob"
                             and objets[b][1] > 1_000_000]), key=lambda d: -d["taille_octets"])

    # ---------------- Croissance de l'historique ----------------
    croissance_jour = collections.Counter()
    croissance_chemin_30j = collections.Counter()
    for b, ts in blob_premier_ts.items():
        if b in objets:
            croissance_jour[jour(ts)] += objets[b][2]
            if ts >= limite_30j:
                for c in blob_chemins[b]:
                    croissance_chemin_30j[c] += objets[b][2] / len(blob_chemins[b])
    jours_30 = [(maintenant - dt.timedelta(days=i)).strftime("%Y-%m-%d") for i in range(30)]
    croissance_30j = sum(croissance_jour[j] for j in jours_30)

    # ---------------- Agrégats par dossier / extension ----------------
    def agrege(cle_fn):
        agg = collections.defaultdict(lambda: {"fichiers_arbre": 0, "octets_arbre": 0, "chemins_historiques": 0,
                                               "octets_bruts_historique": 0, "octets_pack_historique": 0,
                                               "octets_pack_chemins_supprimes": 0})
        for c, (v, brut, disque) in poids_chemin.items():
            k = cle_fn(c)
            agg[k]["chemins_historiques"] += 1
            agg[k]["octets_bruts_historique"] += brut
            agg[k]["octets_pack_historique"] += disque
            if c not in arbre:
                agg[k]["octets_pack_chemins_supprimes"] += disque
        for c, info in arbre.items():
            k = cle_fn(c)
            agg[k]["fichiers_arbre"] += 1
            agg[k]["octets_arbre"] += info["taille"]
        return {k: {kk: int(vv) for kk, vv in v.items()} for k, v in
                sorted(agg.items(), key=lambda kv: -kv[1]["octets_pack_historique"])}

    def dossier2(c):
        p = c.split("/")
        return "/".join(p[:2]) if len(p) > 2 else (p[0] + "/" if len(p) == 2 else "(racine)")

    par_dossier = agrege(dossier2)
    par_extension = agrege(format_fichier)
    par_famille = agrege(lambda c: famille(c) if nature(c) == "donnee" else "logiciel:" + nature(c))

    # ---------------- Poids par référence ----------------
    poids_refs = []
    if a.poids_branches and os.path.exists(a.poids_branches):
        for l in open(a.poids_branches, encoding="utf-8"):
            p = l.split()
            if p and p[0].startswith("refs/"):
                poids_refs.append({"ref": p[0], "octets_uniques_hors_main": int(p[1]), "commits_en_avance": int(p[2]),
                                   "commits_en_retard": int(p[3]), "dernier_commit": p[4]})
    poids_refs.sort(key=lambda r: -r["octets_uniques_hors_main"])
    disque_all = int(g("rev-list", "--objects", "--all", "--disk-usage").strip())
    disque_main = int(g("rev-list", "--objects", "--disk-usage", a.branche_principale).strip())
    disque_arbre_main = int(g("rev-list", "--objects", "--disk-usage", "--no-walk", a.branche_principale).strip()) \
        if False else None

    # ---------------- Écriture des livrables ----------------
    meta = {
        "genere_le": maintenant.isoformat(),
        "depot": "Patzaza81/archetype-foot",
        "ref_auditee": a.branche_principale,
        "sha_main": sha_main,
        "sha_head_checkout": sha_head,
        "outil": "audit_stockage/audit_stockage.py (lecture seule)",
        "git_version": git(depot, "--version").strip(),
    }
    nb_bytes_arbre = sum(i["taille"] for i in arbre.values())
    inventaire = {
        "meta": meta,
        "resume": {
            "fichiers_suivis": len(arbre),
            "octets_arbre_courant": nb_bytes_arbre,
            "octets_par_nature": {k: sum(f["taille_octets"] for f in fichiers_inv if f["nature"] == k)
                                  for k in sorted({f["nature"] for f in fichiers_inv})},
            "fichiers_par_nature": dict(collections.Counter(f["nature"] for f in fichiers_inv)),
            "octets_par_statut_donnees": {k: sum(f["taille_octets"] for f in fichiers_inv if f["statut"] == k)
                                          for k in sorted({f["statut"] for f in fichiers_inv})},
            "octets_par_famille": {k: sum(f["taille_octets"] for f in fichiers_inv if f["famille"] == k)
                                   for k in sorted({f["famille"] for f in fichiers_inv if f["famille"]})},
            "fichiers_sans_sha256": sum(1 for f in fichiers_inv if not f["sha256"]),
            "fichiers_plus_de_25_Mo": [f["chemin"] for f in fichiers_inv if f["taille_octets"] > 25 * 1024 * 1024],
            "fichiers_plus_de_50_Mo": [f["chemin"] for f in fichiers_inv if f["taille_octets"] > 50 * 1024 * 1024],
            "regles_gitignore": gitignore,
            "regles_assetsignore": assetsignore,
        },
        "par_dossier": par_dossier,
        "fichiers": fichiers_inv,
    }
    objets_git = {
        "meta": meta,
        "resume": {
            "count_objects": count_objects,
            "objets_par_type": {k: {"nombre": v[0], "octets_bruts": v[1], "octets_disque": v[2]} for k, v in par_type.items()},
            "octets_disque_tous_objets": total_disque,
            "octets_disque_atteignables_toutes_refs": disque_all,
            "octets_disque_atteignables_main": disque_main,
            "octets_disque_uniquement_autres_branches": disque_all - disque_main,
            "commits": len(set(g("rev-list", "--all").split())),
            "commits_main": len(commits_main),
            "references": len(poids_refs) + 1,
            "croissance_pack_30_derniers_jours_octets": int(croissance_30j),
            "croissance_pack_moyenne_par_jour_30j_octets": int(croissance_30j / 30),
            "commits_main_par_jour_30j": round(sum(commits_par_jour_main[j] for j in jours_30) / 30, 1),
            "chemins_historiques": len(poids_chemin),
            "chemins_supprimes_de_l_arbre": sum(1 for c in poids_chemin if c not in arbre),
            "octets_pack_chemins_supprimes": int(sum(v[2] for c, v in poids_chemin.items() if c not in arbre)),
            "note_methode": ("octets_disque = taille de l'objet dans le pack local (delta compris). Un blob partagé par "
                             "plusieurs chemins est réparti à parts égales. Les refs/pull/* du serveur GitHub ne sont "
                             "pas clonées : le poids serveur peut être légèrement supérieur."),
        },
        "git_sizer": json.load(open(a.git_sizer_json)) if a.git_sizer_json and os.path.exists(a.git_sizer_json) else None,
        "plus_gros_blobs": [
            {"blob": b, "octets_bruts": objets[b][1], "octets_disque": objets[b][2],
             "chemins": sorted(blob_chemins.get(b, []))[:5], "dans_arbre_main": any(c in arbre and arbre[c]["blob"] == b for c in blob_chemins.get(b, []))}
            for b in sorted((b for b, o in objets.items() if o[0] == "blob"), key=lambda b: -objets[b][1])[:150]],
        "chemins_par_poids_pack": [
            {"chemin": c, "versions": v[0], "octets_bruts": int(v[1]), "octets_pack": int(v[2]),
             "octets_pack_filter_repo": fr.get(c, {}).get("pack"), "present_dans_main": c in arbre,
             "supprime_le": fr.get(c, {}).get("supprime_le"),
             "commits_main": hist[c]["commits_main"] if c in hist else 0,
             "jours_modifies_main": len(hist[c]["jours_main"]) if c in hist else 0}
            for c, v in sorted(poids_chemin.items(), key=lambda kv: -kv[1][2])[:400]],
        "chemins_supprimes_par_poids": [
            {"chemin": c, "versions": v[0], "octets_bruts": int(v[1]), "octets_pack": int(v[2]),
             "supprime_le": fr.get(c, {}).get("supprime_le")}
            for c, v in sorted(((c, v) for c, v in poids_chemin.items() if c not in arbre), key=lambda kv: -kv[1][2])[:150]],
        "croissance_30j_par_chemin": [{"chemin": c, "octets_pack_ajoutes": int(o)} for c, o in croissance_chemin_30j.most_common(60)],
        "croissance_par_jour": {j: int(croissance_jour[j]) for j in sorted(croissance_jour)},
        "commits_main_par_jour": {j: commits_par_jour_main[j] for j in sorted(commits_par_jour_main)},
        "par_dossier": par_dossier,
        "par_extension": par_extension,
        "par_famille": par_famille,
        "doublons_arbre_courant": doublons_arbre,
        "doublons_historiques_plus_1Mo": doublons_hist[:100],
        "poids_par_branche": poids_refs,
    }
    deps = {
        "meta": meta,
        "methode": {
            "recherche": ("Index des jetons de tous les fichiers .py/.js/.html/.yml/.toml/.jsonc/.sh suivis. Un groupe de "
                          "données (fichiers datés regroupés) est relié à chaque ligne qui cite son nom de fichier (ou, pour "
                          "un groupe daté, son dossier). Confiance : chemin_complet > composantes_du_chemin > nom_unique > "
                          "dossier > dossier_partiel (seul le dernier dossier est cité comme chemin) > ambigu. Les références ambiguës sont listées mais ne comptent pas comme lecteur."),
            "indirect": "Graphe d'import Python (ast, aucune exécution), deux niveaux.",
            "workflows": "Un workflow dépend d'une donnée s'il exécute un lecteur direct ou indirect, ou s'il la cite.",
            "pages": "Une page dépend d'une donnée si elle la cite ou charge (<script src>) un JS qui la cite.",
            "mode": "lecture / ecriture / reference : heuristique sur la ligne (open 'w', dump, write, git add…).",
            "limites": ("Chemins construits dynamiquement sans nom littéral (ex. f\"data/{moteur}/journal.jsonl\") : "
                        "relevés comme ambigus ou non détectés ; à confirmer par exécution instrumentée en phase 3."),
        },
        "workflows": workflows,
        "imports_inverses": {k: sorted(v) for k, v in sorted(importe_par.items())},
        "groupes": dependances,
    }
    with open(os.path.join(a.sortie, "AUDIT_STOCKAGE_INITIAL.json"), "w", encoding="utf-8") as f:
        json.dump(inventaire, f, ensure_ascii=False, indent=1)
    with open(os.path.join(a.sortie, "AUDIT_OBJETS_GIT.json"), "w", encoding="utf-8") as f:
        json.dump(objets_git, f, ensure_ascii=False, indent=1)
    with open(os.path.join(a.sortie, "AUDIT_DEPENDANCES_DONNEES.json"), "w", encoding="utf-8") as f:
        json.dump(deps, f, ensure_ascii=False, indent=1)
    with open(os.path.join(a.sortie, "commandes_git_executees.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(journal_cmd) + "\n")

    # ---------------- Plan : externaliser / conserver / ne jamais toucher ----------------
    LOTS = {
        1: ("Études historiques terminées", "faible"),
        2: ("Archives européennes et internationales", "faible à moyen"),
        3: ("Snapshots bruts Football-Data", "moyen"),
        4: ("Blocs de saisons, modèles et bases historiques", "élevé"),
        5: ("Archives de test et données pré-match", "élevé"),
        6: ("Journaux et résultats générés", "moyen à élevé"),
        7: ("Données consommées par l'application", "élevé"),
    }
    groupe_info = dependances

    def decision(f):
        c = f["chemin"]
        if f["nature"] != "donnee":
            if f["protege"] or f["nature"] in {"workflow", "configuration"}:
                return "ne_jamais_toucher", None, "logiciel protégé (feuille de route §4) ou configuration de production"
            return "conserver_git", None, "logiciel, page, test ou documentation"
        dep = groupe_info.get(f["groupe"]) or {}
        if c.startswith("tests/fixtures/"):
            return "conserver_git", None, "fixture de test (petite, lue par les tests)"
        if dep.get("pages_application") or c in {"journal.json", "etat_systeme.json", "precalcul_leger.json",
                                                   "controle_saisons.json", "data.json"}:
            return "externaliser", 7, "lu par une page du site : migrer seulement avec une route Worker/fonction équivalente"
        fam = f["famille"] or ""
        if fam == "production/etat-pipeline" or (f["statut"] == "production_regeneree" and fam == "data/divers"):
            return "externaliser", 7, ("artefact régénéré à chaque passage : cesser de le commiter (phase 5) plutôt que "
                                       "l'archiver ; garder la dernière version servie")
        if fam.startswith("research/etudes") or c.startswith(("diagnostic/", "ci_rapport/", "docs/")):
            return "externaliser", 1, "étude ou diagnostic terminé"
        if fam.startswith("research/europe"):
            if c.endswith((".jsonl", ".jsonl.gz")):
                return "externaliser", 6, "journal gelé (Europe) : ajout seul, contenu jamais modifié"
            return "externaliser", 2, "archive européenne / internationale"
        if fam == "football-data":
            if "/snapshots/" in c:
                return "externaliser", 3, "saison terminée, immuable (archive_football_data.py)"
            return "externaliser", 3, "saison en cours : mutable, à versionner par date de collecte"
        if fam in {"models", "pat-selection/historical"}:
            return "externaliser", 4, "bloc de saisons / base historique figée"
        if fam.startswith("archetype-test"):
            return "externaliser", 5, "archive pré-match / historique (anti-fuite : contenu figé au coup d'envoi)"
        if fam in {"journals", "pat-selection/journaux"} or c.endswith((".jsonl", ".jsonl.gz")):
            return "externaliser", 6, "journal gelé ou historique généré"
        if f["statut"] == "historique_fige_de_fait":
            return "externaliser", 5, "donnée non modifiée depuis plus de 7 jours"
        return "conserver_git", None, "donnée de production courante, petite ou à statuer en phase 3"

    plan_fichiers = []
    for f in fichiers_inv:
        d, lot, raison = decision(f)
        dep = dependances.get(f["groupe"]) or {}
        plan_fichiers.append({"chemin": f["chemin"], "decision": d, "lot": lot, "raison": raison,
                              "taille_octets": f["taille_octets"], "poids_historique_pack_octets": f["poids_historique_pack_octets"],
                              "statut": f["statut"], "sha256": f["sha256"],
                              "moteurs": len(dep.get("moteurs", [])), "pages": dep.get("pages_application", []),
                              "workflows": dep.get("workflows", [])})
    croissance_par_chemin = {}
    for b_, ts in blob_premier_ts.items():
        if b_ in objets and ts >= limite_30j:
            for c in blob_chemins[b_]:
                croissance_par_chemin[c] = croissance_par_chemin.get(c, 0) + objets[b_][2] / len(blob_chemins[b_])
    lots = {}
    for n, (nom, risque) in LOTS.items():
        fs = [p for p in plan_fichiers if p["lot"] == n]
        grps = sorted({next(f["groupe"] for f in fichiers_inv if f["chemin"] == p["chemin"]) for p in fs} - {None})
        lecteurs_moteurs = sorted({m for g_ in grps for m in dependances.get(g_, {}).get("moteurs", [])})
        wfs = sorted({w for g_ in grps for w in dependances.get(g_, {}).get("workflows", [])})
        pub = sorted({w for g_ in grps for w in dependances.get(g_, {}).get("publie_par_workflows", [])})
        pages = sorted({w for g_ in grps for w in dependances.get(g_, {}).get("pages_application", [])})
        prot = sorted({w for g_ in grps for w in dependances.get(g_, {}).get("proteges_concernes", [])})
        lots[n] = {
            "nom": nom, "risque_feuille_de_route": risque, "fichiers": len(fs), "groupes": grps,
            "octets_arbre": sum(p["taille_octets"] for p in fs),
            "octets_pack_historique": int(sum(p["poids_historique_pack_octets"] for p in fs)),
            "octets_pack_ajoutes_30j": int(sum(croissance_par_chemin.get(p["chemin"], 0) for p in fs)),
            "moteurs_lecteurs": lecteurs_moteurs, "workflows_concernes": wfs, "workflows_qui_commitent": pub,
            "pages_concernees": pages, "fichiers_proteges_concernes": prot,
        }
    plan = {
        "meta": meta,
        "regles": ["Aucune donnée supprimée ni modifiée par cet audit.",
                   "Lot 7 seulement après une route de lecture équivalente (Worker ou fonction Netlify) et la phase 6.",
                   "Journaux gelés : copiés à l'identique (SHA-256), jamais réécrits ; publication par versions.",
                   "Retrait de Git (phase 7) seulement après validation parallèle (phase 6)."],
        "totaux": {d: {"fichiers": sum(1 for p in plan_fichiers if p["decision"] == d),
                       "octets_arbre": sum(p["taille_octets"] for p in plan_fichiers if p["decision"] == d),
                       "octets_pack_historique": int(sum(p["poids_historique_pack_octets"] for p in plan_fichiers if p["decision"] == d))}
                   for d in ("externaliser", "conserver_git", "ne_jamais_toucher")},
        "lots": lots,
        "fichiers": plan_fichiers,
    }
    with open(os.path.join(a.sortie, "PLAN_MIGRATION_LOTS.json"), "w", encoding="utf-8") as f:
        json.dump(plan, f, ensure_ascii=False, indent=1)

    # ---------------- Contrôles de cohérence ----------------
    ctrl = {
        "somme_tailles_inventaire_egale_arbre": sum(f["taille_octets"] for f in fichiers_inv) == nb_bytes_arbre,
        "taille_git_egale_taille_disque": all(f["taille_disque_octets"] == f["taille_octets"] for f in fichiers_inv),
        "tous_les_fichiers_ont_chemin_et_sha256": all(f["chemin"] and f["sha256"] for f in fichiers_inv),
        "somme_disque_objets_vs_pack": [total_disque, int(count_objects.get("size-pack", 0)) * 1024],
        "groupes_avec_lecteur_sans_reference": [k for k, v in dependances.items()
                                                if v["lecteurs_directs"] and not v["references"]],
    }
    print(json.dumps(ctrl, ensure_ascii=False, indent=1))
    with open(os.path.join(a.sortie, "controles_coherence.json"), "w", encoding="utf-8") as f:
        json.dump(ctrl, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
