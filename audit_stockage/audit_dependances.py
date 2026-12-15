"""Cartographie des lecteurs et écrivains de chaque fichier de données → AUDIT_DEPENDANCES_DONNEES.json.

Lecture seule, au SHA de référence (contenu lu par `git cat-file`, jamais exécuté).

Méthode
1. Python (analyse syntaxique `ast`, aucune exécution) : chaque expression qui construit un chemin est évaluée
   en motif (`*` = partie inconnue) avec propagation des constantes : chaînes, `os.path.join`, `Path(...)`,
   opérateur `/`, `+`, f-strings, `__file__` (`Path(__file__).resolve().parent`, `os.path.dirname(...)`,
   `.with_name`, `.parent`, `.with_suffix`), `os.environ.get(cle, défaut)` (valeur par défaut), constantes
   importées d'un autre module du dépôt (`from x import CHEMIN`, `x.CHEMIN`), valeurs par défaut des paramètres.
   Les chemins relatifs sans `__file__` sont lus depuis la racine (les workflows lancent tout depuis la racine).
2. Action (lecture / écriture / test d'existence / indéterminé) : déduite de l'appel qui reçoit le chemin
   (`open` et son mode, `gzip.open`, `read_text`, `write_text`, `json.dump`, `pd.read_csv`, `to_csv`,
   `glob`, `listdir`, `os.replace`…) et des usages du NOM qui porte le chemin dans tout le module (et dans
   les modules qui l'importent) ; à défaut, d'après le nom de la fonction appelée (lire/charger/load… =
   lecture, ecrire/sauver/write/dump/ajouter/geler… = écriture).
3. JavaScript et HTML : littéraux de chaîne et gabarits (`${...}` → `*`), paramètres de requête retirés ;
   les adresses raw.githubusercontent.com du dépôt sont ramenées à leur chemin. `<script src>` relie page et JS.
4. Workflows : commandes `python fichier.py`, `python -m module`, `pytest chemins`, cibles de `git add`
   (écriture publiée), `git checkout -- chemins`, filtres `paths` des déclencheurs.
5. Dépendances indirectes : graphe des imports Python (absolus depuis la racine, relatifs, voisins du script),
   fermeture transitive depuis chaque point d'entrée de workflow et depuis chaque paquet moteur.

Limites (écrites aussi dans le JSON) : un chemin construit à l'exécution à partir d'une donnée lue (nom de
fichier lu dans un JSON, argument de ligne de commande sans valeur par défaut) ne peut pas être résolu
statiquement ; il apparaît comme motif (`dossier/*`) ou n'apparaît pas. Un motif peut aussi couvrir plus de
fichiers que ceux réellement ouverts (sur-approximation, signalée par `methode: motif`). Les fichiers sans
lecteur détecté sont listés à part : « aucun lecteur détecté » n'est PAS une preuve d'inutilité.

Usage : python audit_stockage/audit_dependances.py
"""
from __future__ import annotations

import ast
import fnmatch
import json
import posixpath
import re
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import commun as c  # noqa: E402

INCONNU = "*"
EXT_DONNEES = (".json", ".jsonl", ".gz", ".csv", ".txt", ".png", ".npz", ".pkl", ".html", ".tsv", ".xlsx", ".parquet")
ADRESSE_DEPOT = re.compile(r"^https?://raw\.githubusercontent\.com/Patzaza81/archetype-foot/([^/]+)/(.+)$")
FAMILLES_CODE = ("logiciel/", "tests/code", "site/pages", "site/styles", "documentation/textes", "audit/")

MOTS_LECTURE = re.compile(r"(^|_)(lire|lit|lis|charge|charger|load|loads|read|ouvre|ouvrir|lecture|recupere|lis_)|^(lire|charge|load|read)", re.I)
MOTS_ECRITURE = re.compile(r"(ecri|écri|sauv|save|write|dump|enregistr|ajout|append|publi|gele|geler|archiv|range|stocke|persist|exporte|export_)", re.I)


# =====================================================================================================
# Évaluation des expressions Python en motifs de chemin
# =====================================================================================================
class Valeur:
    """Motif de chemin : `texte` avec `*` pour l'inconnu ; `ancre` = résolu depuis __file__."""
    __slots__ = ("texte", "ancre")

    def __init__(self, texte: str, ancre: bool = False):
        self.texte = texte
        self.ancre = ancre

    def __repr__(self):
        return f"V({self.texte!r},{self.ancre})"


def joindre(*parts: str) -> str:
    morceaux = [p for p in parts if p not in ("",)]
    if not morceaux:
        return ""
    res = morceaux[0]
    for p in morceaux[1:]:
        if p.startswith("/"):
            res = p
        else:
            res = res.rstrip("/") + "/" + p if res else p
    return res


def normaliser(texte: str) -> str | None:
    t = texte.replace("\\", "/")
    t = re.sub(r"\*+", "*", t)
    t = t.split("?")[0].split("#")[0]
    while t.startswith("./"):
        t = t[2:]
    t = t.lstrip("/")
    if not t:
        return None
    segs = []
    for s in t.split("/"):
        if s in ("", "."):
            continue
        if s == "..":
            if segs and segs[-1] != "*":
                segs.pop()
                continue
            return None  # sort du dépôt
        segs.append(s)
    return "/".join(segs) if segs else None


class Evaluateur:
    def __init__(self, module_rel: str, env_global: dict, imports: dict, env_modules: dict, fonctions: dict | None = None):
        self.fonctions = fonctions or {}  # fonctions du module réduites à « return expression » (ex. dossier(fichier))
        self.dossier = posixpath.dirname(module_rel)
        self.env_global = env_global
        self.imports = imports  # nom local -> ("module", dotted) | ("attr", dotted, nom)
        self.env_modules = env_modules

    def nom(self, n: str, env_local: dict | None):
        if env_local and n in env_local:
            return env_local[n]
        if n in self.env_global:
            return self.env_global[n]
        imp = self.imports.get(n)
        if imp and imp[0] == "attr":
            return self.env_modules.get(imp[1], {}).get(imp[2])
        if n == "__file__":
            return Valeur("__FILE__", True)
        return None

    def ev(self, node, env_local=None, prof=0):
        if prof > 40 or node is None:
            return None
        e = lambda x: self.ev(x, env_local, prof + 1)  # noqa: E731
        if isinstance(node, ast.Constant):
            return Valeur(node.value) if isinstance(node.value, str) else None
        if isinstance(node, ast.JoinedStr):
            res, ancre = "", False
            for v in node.values:
                if isinstance(v, ast.Constant):
                    res += str(v.value)
                else:
                    sous = e(v.value) if isinstance(v, ast.FormattedValue) else None
                    if sous is not None and "__FILE__" not in sous.texte and v.format_spec is None:
                        res += sous.texte
                        ancre = ancre or sous.ancre
                    else:
                        res += INCONNU
            return Valeur(res, ancre)
        if isinstance(node, ast.Name):
            return self.nom(node.id, env_local)
        if isinstance(node, ast.Attribute):
            if isinstance(node.value, ast.Name):
                imp = self.imports.get(node.value.id)
                if imp and imp[0] == "module":
                    return self.env_modules.get(imp[1], {}).get(node.attr)
            base = e(node.value)
            if base is None:
                return None
            if node.attr == "parent":
                return self._parent(base)
            if node.attr in ("stem", "name", "suffix"):
                return None
            return None
        if isinstance(node, ast.BinOp):
            g, d = e(node.left), e(node.right)
            if isinstance(node.op, ast.Div):  # Path / "x"
                if g is None and d is None:
                    return None
                return Valeur(joindre(self._txt(g), self._txt(d)), (g.ancre if g else False))
            if isinstance(node.op, ast.Add):
                if g is None and d is None:
                    return None
                return Valeur(self._txt(g) + self._txt(d), (g.ancre if g else False) or (d.ancre if d else False))
            if isinstance(node.op, ast.Mod):  # "x_%s.json" % y
                if g is None:
                    return None
                return Valeur(re.sub(r"%[-#0 +]*\d*(?:\.\d+)?[sdifr]", INCONNU, g.texte), g.ancre)
            return None
        if isinstance(node, ast.Call):
            return self._appel(node, env_local, prof)
        if isinstance(node, ast.IfExp):
            return e(node.body) or e(node.orelse)
        if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Call):
            f = node.value.func
            if isinstance(f, ast.Attribute) and f.attr == "splitext" and node.value.args \
                    and isinstance(node.slice, ast.Constant) and node.slice.value == 0:
                v = e(node.value.args[0])
                return Valeur(re.sub(r"\.[^./*]*$", "", v.texte), v.ancre) if v is not None else None
        if isinstance(node, ast.BoolOp):
            for v in node.values:
                r = e(v)
                if r is not None:
                    return r
        return None

    @staticmethod
    def _txt(v):
        return v.texte if v is not None else INCONNU

    def _parent(self, base: Valeur):
        t = base.texte
        if t == "__FILE__":
            return Valeur(self.dossier, True)
        if t.startswith("__FILE__"):
            t = t.replace("__FILE__", self.dossier + "/__fichier__", 1)
        return Valeur(posixpath.dirname(t.rstrip("/")) if "/" in t.rstrip("/") else "", base.ancre)

    def _appel(self, node: ast.Call, env_local, prof):
        e = lambda x: self.ev(x, env_local, prof + 1)  # noqa: E731
        f = node.func
        nom_f = f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else None)
        args = node.args
        if nom_f in ("join",) and isinstance(f, ast.Attribute) and self._est_os_path(f.value):
            vals = [e(a) for a in args]
            if all(v is None for v in vals):
                return None
            return Valeur(joindre(*[self._txt(v) for v in vals]), bool(vals and vals[0] and vals[0].ancre))
        if nom_f in ("Path", "PurePath", "PosixPath") and args:
            vals = [e(a) for a in args]
            if all(v is None for v in vals):
                return None
            return Valeur(joindre(*[self._txt(v) for v in vals]), bool(vals[0] and vals[0].ancre))
        if nom_f in ("dirname",) and args:
            v = e(args[0])
            return self._parent(v) if v is not None else None
        if nom_f in ("abspath", "realpath", "normpath", "fspath", "str", "expanduser") and args:
            return e(args[0])
        if isinstance(f, ast.Attribute):
            base = e(f.value)
            if nom_f in ("resolve", "absolute", "expanduser", "as_posix") and base is not None:
                return base
            if nom_f == "joinpath" and base is not None:
                return Valeur(joindre(base.texte, *[self._txt(e(a)) for a in args]), base.ancre)
            if nom_f == "with_name" and base is not None and args:
                arg = e(args[0])
                return Valeur(joindre(self._parent(base).texte, self._txt(arg)), base.ancre)
            if nom_f == "with_suffix" and base is not None and args:
                arg = e(args[0])
                t = re.sub(r"\.[^./]*$", "", base.texte)
                return Valeur(t + self._txt(arg), base.ancre)
            if nom_f == "format" and base is not None:
                return Valeur(re.sub(r"\{[^}]*\}", INCONNU, base.texte), base.ancre)
            if nom_f in ("get", "getenv") and self._est_environ(f.value) and len(args) >= 2:
                return e(args[1])
            if nom_f in ("replace",) and base is not None:
                return Valeur(base.texte, base.ancre)  # remplacement d'extension : motif conservé
        if nom_f == "getenv" and len(args) >= 2:
            return e(args[1])
        if isinstance(f, ast.Name) and f.id in self.fonctions and prof < 30:
            params, defauts, expr = self.fonctions[f.id]
            local = dict(defauts)
            for nom_p, a in zip(params, args):
                v = e(a)
                if v is not None:
                    local[nom_p] = v
                else:
                    local.pop(nom_p, None)
            for k in node.keywords:
                if k.arg in params:
                    v = e(k.value)
                    if v is not None:
                        local[k.arg] = v
            return self.ev(expr, local, prof + 1)
        return None

    @staticmethod
    def _est_os_path(n):
        return (isinstance(n, ast.Attribute) and n.attr == "path") or (isinstance(n, ast.Name) and n.id in ("path", "osp", "op"))

    @staticmethod
    def _est_environ(n):
        return (isinstance(n, ast.Attribute) and n.attr == "environ") or (isinstance(n, ast.Name) and n.id in ("os", "environ"))


def texte_final(v: Valeur, module_rel: str) -> str | None:
    t = v.texte
    if "__FILE__" in t:
        t = t.replace("__FILE__", module_rel)
    return normaliser(t)


# =====================================================================================================
# Analyse d'un module Python
# =====================================================================================================
def resoudre_import(module_rel: str, nom: str, niveau: int, modules: dict) -> str | None:
    """Nom pointé → module du dépôt (clé = nom pointé depuis la racine)."""
    candidats = []
    if niveau:
        base = posixpath.dirname(module_rel)
        for _ in range(niveau - 1):
            base = posixpath.dirname(base)
        pref = base.replace("/", ".")
        candidats.append(f"{pref}.{nom}" if pref and nom else (pref or nom))
    else:
        candidats.append(nom)
        voisin = posixpath.dirname(module_rel).replace("/", ".")
        if voisin:  # script d'un sous-dossier qui importe ses voisins (sys.path = dossier du script)
            candidats.append(f"{voisin}.{nom}")
    for cand in candidats:
        if cand in modules:
            return cand
    return None


def imports_du_module(arbre, module_rel, modules):
    imports = {}
    deps = set()
    for n in ast.walk(arbre):
        if isinstance(n, ast.Import):
            for a in n.names:
                cible = resoudre_import(module_rel, a.name, 0, modules)
                if cible:
                    deps.add(cible)
                    imports[a.asname or a.name.split(".")[0]] = ("module", cible if a.asname else (resoudre_import(module_rel, a.name.split(".")[0], 0, modules) or cible))
                    # import a.b.c : les paquets parents sont aussi importés
                    parts = a.name.split(".")
                    for i in range(1, len(parts)):
                        p = resoudre_import(module_rel, ".".join(parts[:i]), 0, modules)
                        if p:
                            deps.add(p)
        elif isinstance(n, ast.ImportFrom):
            base = resoudre_import(module_rel, n.module or "", n.level, modules) if (n.module or n.level) else None
            if base:
                deps.add(base)
            for a in n.names:
                sous = resoudre_import(module_rel, f"{n.module}.{a.name}" if n.module else a.name, n.level, modules)
                if sous:  # from paquet import module
                    deps.add(sous)
                    imports[a.asname or a.name] = ("module", sous)
                elif base:
                    imports[a.asname or a.name] = ("attr", base, a.name)
        elif isinstance(n, ast.Call):
            f = n.func
            nom = f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else "")
            if nom in ("import_module", "__import__") and n.args and isinstance(n.args[0], ast.Constant) and isinstance(n.args[0].value, str):
                cible = resoudre_import(module_rel, n.args[0].value, 0, modules)
                if cible:
                    deps.add(cible)
    return imports, deps


def parents(arbre):
    par = {}
    for n in ast.walk(arbre):
        for enfant in ast.iter_child_nodes(n):
            par[enfant] = n
    return par


def env_module(arbre, ev: Evaluateur) -> dict:
    """Constantes de niveau module (et de classe), dans l'ordre du source."""
    env = {}
    ev.env_global = env
    for st in arbre.body:
        if isinstance(st, ast.FunctionDef):
            corps = [x for x in st.body if not (isinstance(x, ast.Expr) and isinstance(x.value, ast.Constant))]
            if len(corps) == 1 and isinstance(corps[0], ast.Return) and corps[0].value is not None:
                params = [a.arg for a in st.args.posonlyargs + st.args.args]
                ev.fonctions[st.name] = (params, {}, corps[0].value)

    def visiter(corps):
        for st in corps:
            if isinstance(st, (ast.Assign, ast.AnnAssign)):
                cibles = st.targets if isinstance(st, ast.Assign) else [st.target]
                v = ev.ev(st.value)
                for cible in cibles:
                    if isinstance(cible, ast.Name) and v is not None:
                        env[cible.id] = v
                    elif isinstance(cible, ast.Tuple) and isinstance(st.value, ast.Tuple):
                        for t, val in zip(cible.elts, st.value.elts):
                            vv = ev.ev(val)
                            if isinstance(t, ast.Name) and vv is not None:
                                env[t.id] = vv
            elif isinstance(st, (ast.If, ast.Try)):
                visiter(st.body)
                for h in getattr(st, "handlers", []):
                    visiter(h.body)
                visiter(getattr(st, "orelse", []))
                visiter(getattr(st, "finalbody", []))
            elif isinstance(st, ast.ClassDef):
                visiter(st.body)
    visiter(arbre.body)
    for st in arbre.body:
        if isinstance(st, ast.FunctionDef) and st.name in ev.fonctions:
            params, _, expr = ev.fonctions[st.name]
            pos = st.args.posonlyargs + st.args.args
            defauts = {}
            for arg, d in zip(pos[len(pos) - len(st.args.defaults):], st.args.defaults):
                v = ev.ev(d)
                if v is not None:
                    defauts[arg.arg] = v
            ev.fonctions[st.name] = (params, defauts, expr)
    ev.fonctions_finales = ev.fonctions
    return env


ACTIONS_LECTURE_METHODES = {"read_text", "read_bytes", "open", "glob", "rglob", "iterdir", "stat", "is_file", "is_dir", "exists", "lstat"}
ACTIONS_ECRITURE_METHODES = {"write_text", "write_bytes", "mkdir", "touch", "unlink", "rename", "replace", "rmdir", "symlink_to"}
APPELS_LECTURE = {"read_csv", "read_json", "read_parquet", "read_excel", "load", "loadtxt", "genfromtxt", "listdir", "scandir",
                  "walk", "glob", "iglob", "getsize", "getmtime", "isfile", "isdir", "exists", "lire_archive", "lire",
                  "lire_ou", "lire_json", "charge_json", "load_json", "read_lines", "lire_jsonl"}
APPELS_ECRITURE = {"to_csv", "to_json", "to_parquet", "save", "savez", "savez_compressed", "dump", "makedirs", "mkdir", "remove",
                   "unlink", "rmtree", "ecrire", "ecrire_json", "save_json", "write_json", "ecrire_jsonl", "ajoute_jsonl"}


def action_de_contexte(noeud, par) -> tuple[str, str]:
    """Action déduite de l'appel qui reçoit `noeud` (expression ou nom portant un chemin)."""
    courant = noeud
    for _ in range(6):
        parent = par.get(courant)
        if parent is None:
            break
        if isinstance(parent, ast.Attribute) and parent.value is courant:
            appel = par.get(parent)
            if isinstance(appel, ast.Call) and appel.func is parent:
                m = parent.attr
                if m == "mkdir":
                    return "creation_dossier", ".mkdir()"
                if m in ACTIONS_ECRITURE_METHODES:
                    return "ecriture", f".{m}()"
                if m == "open":
                    return mode_open(appel, 0), ".open()"
                if m in ("exists", "is_file", "is_dir", "stat"):
                    return "test_existence", f".{m}()"
                if m in ACTIONS_LECTURE_METHODES:
                    return "lecture", f".{m}()"
            courant = parent
            continue
        if isinstance(parent, ast.Call) and courant in parent.args + [k.value for k in parent.keywords]:
            f = parent.func
            nom = f.attr if isinstance(f, ast.Attribute) else (f.id if isinstance(f, ast.Name) else "")
            idx = parent.args.index(courant) if courant in parent.args else -1
            if nom in ("open",) or (nom == "open" and isinstance(f, ast.Attribute)):
                return mode_open(parent, 1), f"{nom}()"
            if isinstance(f, ast.Attribute) and nom == "open" and isinstance(f.value, ast.Name) and f.value.id in ("gzip", "io", "bz2", "lzma", "codecs"):
                return mode_open(parent, 1), f"{f.value.id}.open()"
            if nom in ("GzipFile", "BZ2File", "LZMAFile", "ZipFile"):
                return mode_open(parent, 1), f"{nom}()"
            if nom in ("makedirs", "mkdir"):
                return "creation_dossier", f"{nom}()"
            if nom in ("copy", "copy2", "copyfile", "move", "replace", "rename", "copytree"):
                return ("ecriture" if idx == 1 else "lecture"), f"{nom}()"
            if nom in ("exists", "isfile", "isdir"):
                return "test_existence", f"{nom}()"
            if nom in APPELS_ECRITURE:
                return "ecriture", f"{nom}()"
            if nom in APPELS_LECTURE:
                return "lecture", f"{nom}()"
            if nom in ("join", "Path", "dirname", "abspath", "str", "fspath", "normpath", "joinpath", "with_name", "with_suffix"):
                courant = parent  # l'expression continue à construire un chemin
                continue
            if nom and MOTS_ECRITURE.search(nom):
                return "ecriture", f"{nom}() (nom de fonction)"
            if nom and MOTS_LECTURE.search(nom):
                return "lecture", f"{nom}() (nom de fonction)"
            return "indetermine", f"{nom}()"
        if isinstance(parent, ast.BinOp):
            courant = parent
            continue
        if isinstance(parent, (ast.JoinedStr, ast.FormattedValue, ast.BoolOp, ast.IfExp)):
            courant = parent
            continue
        break
    return "indetermine", ""


def mode_open(appel: ast.Call, pos: int) -> str:
    mode = None
    if len(appel.args) > pos and isinstance(appel.args[pos], ast.Constant):
        mode = appel.args[pos].value
    for k in appel.keywords:
        if k.arg == "mode" and isinstance(k.value, ast.Constant):
            mode = k.value.value
    if isinstance(mode, str) and any(ch in mode for ch in "wax+"):
        return "ecriture"
    return "lecture"


def analyser_python(module_rel, source, modules, env_modules, imports_tous):
    arbre = ast.parse(source, filename=module_rel)
    par = parents(arbre)
    ev = Evaluateur(module_rel, env_modules.get(modules_inverse[module_rel], {}), imports_tous[module_rel], env_modules,
                    fonctions_modules.get(module_rel))
    refs = []  # (ligne, motif, noeud, nom_porteur)
    # Environnements locaux des fonctions (affectations simples + valeurs par défaut des paramètres).
    portee = {}

    def env_fonction(fn):
        env = {}
        a = fn.args
        defauts = a.defaults
        pos = a.posonlyargs + a.args
        for arg, d in zip(pos[len(pos) - len(defauts):], defauts):
            v = ev.ev(d)
            if v is not None:
                env[arg.arg] = v
        for arg, d in zip(a.kwonlyargs, a.kw_defaults):
            if d is not None:
                v = ev.ev(d)
                if v is not None:
                    env[arg.arg] = v
        for st in ast.walk(fn):
            if isinstance(st, ast.Assign):
                v = ev.ev(st.value, env)
                for cible in st.targets:
                    if isinstance(cible, ast.Name) and v is not None:
                        env[cible.id] = v
                    elif isinstance(cible, ast.Tuple) and isinstance(st.value, ast.Tuple):
                        for t, val in zip(cible.elts, st.value.elts):
                            vv = ev.ev(val, env)
                            if isinstance(t, ast.Name) and vv is not None:
                                env[t.id] = vv
            elif isinstance(st, ast.For) and isinstance(st.target, ast.Name) and isinstance(st.iter, (ast.Tuple, ast.List)):
                vals = [ev.ev(x, env) for x in st.iter.elts]
                if vals and all(x is not None for x in vals):
                    env[st.target.id] = Valeur(INCONNU) if len({x.texte for x in vals}) > 1 else vals[0]
        return env

    for n in ast.walk(arbre):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            env = env_fonction(n)
            for sous in ast.walk(n):
                portee.setdefault(sous, env)

    vus = set()
    for n in ast.walk(arbre):
        if not isinstance(n, (ast.Constant, ast.JoinedStr, ast.BinOp, ast.Call, ast.Name, ast.Attribute)):
            continue
        if isinstance(n, ast.Constant) and not isinstance(n.value, str):
            continue
        if isinstance(n, ast.Constant) and isinstance(par.get(n), ast.Expr):
            continue  # docstring ou chaîne isolée : pas un accès
        # Une sous-expression d'une expression de chemin plus grande n'est retenue qu'au niveau le plus haut.
        p = par.get(n)
        if isinstance(p, (ast.BinOp, ast.JoinedStr, ast.FormattedValue)):
            continue
        if isinstance(p, ast.Call) and isinstance(p.func, (ast.Attribute, ast.Name)):
            nomp = p.func.attr if isinstance(p.func, ast.Attribute) else p.func.id
            if nomp in ("join", "Path", "PurePath", "dirname", "abspath", "normpath", "realpath", "joinpath", "with_name", "with_suffix", "fspath", "str", "format", "get", "getenv"):
                continue
        if isinstance(p, ast.Attribute) and p.value is n and p.attr in ("parent",):
            continue
        if isinstance(n, ast.Name) and not isinstance(n.ctx, ast.Load):
            continue
        v = ev.ev(n, portee.get(n))
        if v is None:
            continue
        motif = texte_final(v, module_rel)
        if not motif or motif == INCONNU:
            continue
        cle = (getattr(n, "lineno", 0), motif, id(n))
        if cle in vus:
            continue
        vus.add(cle)
        porteur = None
        if isinstance(p, (ast.Assign, ast.AnnAssign)):
            cibles = p.targets if isinstance(p, ast.Assign) else [p.target]
            if cibles and isinstance(cibles[0], ast.Name):
                porteur = cibles[0].id
        refs.append((getattr(n, "lineno", 0), motif, n, porteur, isinstance(n, (ast.Name, ast.Attribute))))
    return arbre, par, refs


# =====================================================================================================
# Correspondance motif → fichiers
# =====================================================================================================
class Index:
    def __init__(self, fichiers: list[str]):
        self.fichiers = fichiers
        self.ensemble = set(fichiers)
        self.dossiers = defaultdict(list)
        self.par_nom = defaultdict(list)
        for f in fichiers:
            self.par_nom[posixpath.basename(f)].append(f)
            parts = f.split("/")
            for i in range(1, len(parts)):
                self.dossiers["/".join(parts[:i])].append(f)

    def correspond(self, motif: str):
        """→ (liste de fichiers, méthode) ; méthode ∈ exact, dossier, motif, nom_seul."""
        if motif in self.ensemble:
            return [motif], "exact"
        if motif in self.dossiers:
            return list(self.dossiers[motif]), "dossier"
        if "*" in motif:
            fixe = motif.replace("*", "")
            if len(fixe.strip("/.")) < 4 or ("/" not in motif.replace("*", "") and not re.search(r"\.[a-z0-9]{2,6}$", motif)):
                return [], "trop_vague"
            # « * » = un segment de chemin (une partie inconnue d'os.path.join ou d'une f-string) ;
            # il ne franchit un « / » que si le préfixe fixe désigne déjà un dossier précis (2 niveaux ou plus).
            prefixe = motif.split("*")[0]
            precis = prefixe.count("/") >= 2
            rx = re.compile("^" + re.escape(motif).replace(r"\*", "[^/]*") + "$")
            res = [f for f in self.fichiers if rx.match(f)]
            if not res and precis:
                rx = re.compile("^" + re.escape(motif).replace(r"\*", ".*") + "(/.*)?$")
                res = [f for f in self.fichiers if rx.match(f)]
            if prefixe.count("/") <= 1 and motif.endswith("*") and not precis:
                return [], "trop_vague"  # « data/* » : nom de fichier inconnu dans un dossier de premier niveau
            if motif.startswith("*/") or motif.startswith("*"):
                # inconnu en tête (dossier variable) : ne retenir que si la partie fixe est assez précise
                if "/" not in motif.lstrip("*/") and len(res) > 5:
                    return [], "trop_vague"
            return res, "motif"
        if "/" not in motif and re.search(r"\.[A-Za-z0-9]{2,8}(\.gz)?$", motif):
            res = self.par_nom.get(motif, [])
            return res, "nom_seul"
        return [], "aucun"


# =====================================================================================================
# Workflows
# =====================================================================================================
RX_PYTHON = re.compile(r"(?:^|[\s;&|(])(?:OMP_NUM_THREADS=\S+\s+|[A-Z_]+=\S+\s+)*python3?\s+(-m\s+)?([\w./-]+)([^\n;&|]*)")
RX_GIT_ADD = re.compile(r"git add\s+([^\n;&|]+)")
RX_GIT_CHECKOUT = re.compile(r"git checkout(?:\s+\"?\$?[\w{}.]+\"?)?\s+--\s+([^\n;&|]+)")


def analyser_workflow(chemin, texte, modules, index: Index):
    d = yaml.safe_load(texte)
    on = d.get(True, d.get("on")) or {}
    declencheurs = list(on) if isinstance(on, dict) else ([on] if isinstance(on, str) else list(on))
    filtres = []
    if isinstance(on, dict):
        for k in ("push", "pull_request"):
            v = on.get(k) or {}
            if isinstance(v, dict):
                for cle in ("paths", "paths-ignore", "branches"):
                    if v.get(cle):
                        filtres.append({"evenement": k, "filtre": cle, "valeurs": v[cle]})
    planif = [s["cron"] for s in (on.get("schedule") or [])] if isinstance(on, dict) else []
    workflow_run = on.get("workflow_run") if isinstance(on, dict) else None
    entrees, git_add, git_checkout, profondeurs, pytest_cibles = [], [], [], [], []
    for job_nom, job in (d.get("jobs") or {}).items():
        for st in job.get("steps") or []:
            if "uses" in st and str(st["uses"]).startswith("actions/checkout"):
                profondeurs.append({"job": job_nom, "fetch-depth": (st.get("with") or {}).get("fetch-depth", 1), "ref": (st.get("with") or {}).get("ref")})
            run = st.get("run")
            if not run:
                continue
            run = re.sub(r"\$\{\{[^}]*\}\}", "*", run)  # expressions GitHub (${{ ... }}) : valeur inconnue
            for m in RX_PYTHON.finditer(run):
                est_m, cible, reste = m.group(1), m.group(2), m.group(3)
                if est_m:
                    if cible == "pytest":
                        pytest_cibles += [t for t in reste.split() if t.startswith("tests")]
                        entrees.append({"type": "pytest", "cible": reste.strip()[:200], "etape": st.get("name")})
                        continue
                    mod = cible if cible in modules else (cible + ".__main__" if cible + ".__main__" in modules else None)
                    entrees.append({"type": "module", "cible": cible, "module": mod, "args": reste.strip()[:200], "etape": st.get("name")})
                else:
                    if cible.endswith(".py"):
                        mod = cible[:-3].replace("/", ".")
                        entrees.append({"type": "script", "cible": cible, "module": mod if mod in modules else None, "args": reste.strip()[:200], "etape": st.get("name")})
            for m in RX_GIT_ADD.finditer(run):
                git_add += [t.strip('"') for t in m.group(1).split() if t not in ("&&", "||")]
            for m in RX_GIT_CHECKOUT.finditer(run):
                git_checkout += [t.strip('"') for t in m.group(1).split() if not t.startswith("2>") and t not in ("&&", "||", "2>/dev/null", "true")]
    # Fichiers publiés par git add (au SHA de référence ; un fichier créé par le run n'existe pas encore ici).
    publies = set()
    chemins_add = [g for g in git_add if not g.startswith("-")]
    tout = "." in chemins_add or (any(g in ("-A", "--all") for g in git_add) and not chemins_add)
    for cible in chemins_add:
        if cible == ".":
            continue
        cible = cible.replace("${{ steps.season.outputs.value }}", "*").rstrip("/")
        trouves, _ = index.correspond(normaliser(cible) or cible)
        publies.update(trouves)
    if tout:
        publies = set(index.fichiers)
    return {
        "fichier": chemin,
        "nom": d.get("name"),
        "declencheurs": [str(x) for x in declencheurs],
        "planification_cron": planif,
        "apres_workflow": (workflow_run or {}).get("workflows") if isinstance(workflow_run, dict) else None,
        "filtres": filtres,
        "concurrence": d.get("concurrency"),
        "checkout": profondeurs,
        "points_entree": entrees,
        "pytest": pytest_cibles,
        "git_add": git_add,
        "git_add_tout_le_depot": tout,
        "git_checkout_restauration": git_checkout,
        "fichiers_publies_existants": sorted(publies),
    }


# =====================================================================================================
# JavaScript / HTML
# =====================================================================================================
RX_CHAINE = re.compile(r"""(?P<q>["'`])(?P<s>(?:\\.|(?!(?P=q)).){1,300}?)(?P=q)""", re.S)
RX_SCRIPT = re.compile(r"""<script[^>]+src=["']([^"']+)["']""", re.I)
RX_LIEN = re.compile(r"""<link[^>]+href=["']([^"']+)["']""", re.I)


def chaines_js(texte: str):
    for i, ligne in enumerate(texte.splitlines(), 1):
        if ligne.lstrip().startswith("//"):
            continue
        for m in RX_CHAINE.finditer(ligne):
            s = re.sub(r"\$\{[^}]*\}", INCONNU, m.group("s"))
            yield i, s


# =====================================================================================================
# Programme principal
# =====================================================================================================
modules_inverse: dict[str, str] = {}
fonctions_modules: dict[str, dict] = {}


def main() -> None:
    t0 = time.time()
    ref = c.reference()
    sha = ref["sha_reference"]
    arbre = c.ls_tree(sha)
    tous = [f["chemin"] for f in arbre]
    tailles = {f["chemin"]: f["taille"] for f in arbre}
    contenus = {}
    blobs = {f["chemin"]: f["blob"] for f in arbre}
    a_lire = [f for f in tous if f.endswith((".py", ".js", ".mjs", ".html", ".htm", ".yml", ".yaml", ".toml", ".jsonc", ".sh")) or f.startswith("config/")]
    for (chemin, blob), (_, contenu) in zip(((p, blobs[p]) for p in a_lire), c.lire_blobs([blobs[p] for p in a_lire])):
        contenus[chemin] = contenu.decode("utf-8", errors="replace")

    # Cibles = fichiers qui ne sont pas du code : les scripts d'études (.py) et les textes (.md) en sont exclus ;
    # les pages HTML capturées (diagnostic, fixtures de tests) restent des données.
    cibles = [f for f in tous if not c.famille(f).startswith(FAMILLES_CODE)
              and not f.endswith((".py", ".js", ".mjs", ".css", ".md"))]
    index = Index(tous)  # tout fichier peut être désigné (on filtre ensuite sur les cibles)
    est_cible = set(cibles)

    # ---- modules Python ------------------------------------------------------------------------------
    modules = {}
    for f in tous:
        if f.endswith(".py"):
            nom = f[:-3].replace("/", ".")
            if nom.endswith(".__init__"):
                nom = nom[: -len(".__init__")]
            modules[nom] = f
            modules_inverse[f] = nom
    arbres, erreurs_syntaxe = {}, {}
    for nom, f in modules.items():
        try:
            arbres[nom] = ast.parse(contenus[f], filename=f)
        except SyntaxError as e:
            erreurs_syntaxe[f] = str(e)
    imports_tous, graphe = {}, {}
    for nom, a in arbres.items():
        imp, deps = imports_du_module(a, modules[nom], modules)
        imports_tous[modules[nom]] = imp
        graphe[nom] = sorted(deps - {nom})
    # Constantes de module : trois passes pour propager les constantes importées.
    env_modules = {}
    for _ in range(3):
        for nom, a in arbres.items():
            ev = Evaluateur(modules[nom], {}, imports_tous[modules[nom]], env_modules)
            env_modules[nom] = env_module(a, ev)
            fonctions_modules[modules[nom]] = ev.fonctions

    relations = defaultdict(list)  # fichier -> [relation]
    refs_par_module = {}
    non_resolus = defaultdict(list)
    for nom, a in arbres.items():
        f = modules[nom]
        try:
            _, par, refs = analyser_python(f, contenus[f], modules, env_modules, imports_tous)
        except RecursionError:
            erreurs_syntaxe[f] = "récursion"
            continue
        refs_par_module[nom] = refs
        # Usages des noms porteurs (dans le module), pour déduire l'action.
        usages = defaultdict(list)
        for n in ast.walk(a):
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
                usages[n.id].append(n)
        for ligne, motif, noeud, porteur, est_nom in refs:
            trouves, methode = index.correspond(motif)
            if not trouves:
                if methode in ("aucun", "nom_seul") and re.search(r"(^data/|\.(json|jsonl|gz|csv)$)", motif):
                    non_resolus[motif].append(f"{f}:{ligne}")
                continue
            if est_nom:
                action, indice = action_de_contexte(noeud, par)
            else:
                action, indice = action_de_contexte(noeud, par)
                if action == "indetermine" and porteur:
                    acts = {action_de_contexte(u, par) for u in usages.get(porteur, [])}
                    acts_connues = {x for x in acts if x[0] != "indetermine"}
                    if acts_connues:
                        noms = sorted({x[0] for x in acts_connues})
                        action = "+".join(noms)
                        indice = f"usages de {porteur} : " + ", ".join(sorted({x[1] for x in acts_connues}))[:160]
                    else:
                        action, indice = "definition", f"constante {porteur}"
            if action == "creation_dossier" or "creation_dossier" in action:
                continue  # créer un dossier n'est ni lire ni écrire ses fichiers
            if methode == "dossier" and "nom de fonction" in indice:
                action, indice = "indetermine", "dossier transmis à " + indice.replace(" (nom de fonction)", "")
            if methode == "dossier" and "/" not in motif and action in ("indetermine", "definition"):
                continue  # constante de dossier racine (« data », « docs ») : ses usages précis sont relevés ailleurs
            for cible in trouves:
                if cible not in est_cible:
                    continue
                relations[cible].append({
                    "source": f, "ligne": ligne, "motif": motif, "methode": methode,
                    "confiance": {"exact": "haute", "dossier": "moyenne", "motif": "moyenne", "nom_seul": "faible"}[methode]
                    if not (methode == "nom_seul" and len(trouves) == 1) else "moyenne",
                    "action": action, "indice": indice, "langage": "python",
                })

    # Constantes importées depuis un autre module : l'action se lit chez l'importateur.
    for nom, a in arbres.items():
        f = modules[nom]
        par = parents(a)
        for n in ast.walk(a):
            motif = None
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
                imp = imports_tous[f].get(n.id)
                if imp and imp[0] == "attr":
                    v = env_modules.get(imp[1], {}).get(imp[2])
                    if v is not None:
                        motif = texte_final(v, modules.get(imp[1], ""))
            elif isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name):
                imp = imports_tous[f].get(n.value.id)
                if imp and imp[0] == "module":
                    v = env_modules.get(imp[1], {}).get(n.attr)
                    if v is not None:
                        motif = texte_final(v, modules.get(imp[1], ""))
            if not motif:
                continue
            trouves, methode = index.correspond(motif)
            if not trouves or methode == "trop_vague":
                continue
            action, indice = action_de_contexte(n, par)
            if action == "creation_dossier" or (methode == "dossier" and "/" not in motif and action == "indetermine"):
                continue
            for cible in trouves:
                if cible in est_cible:
                    relations[cible].append({"source": f, "ligne": n.lineno, "motif": motif, "methode": methode,
                                             "confiance": "haute" if methode == "exact" else "moyenne",
                                             "action": action, "indice": ("constante importée ; " + indice).strip(" ;"),
                                             "langage": "python"})

    # ---- JavaScript / HTML ------------------------------------------------------------------------------
    pages = {}
    externes = []
    for f in tous:
        if not f.endswith((".js", ".mjs", ".html", ".htm")):
            continue
        texte = contenus[f]
        for ligne, s in chaines_js(texte):
            m = ADRESSE_DEPOT.match(s)
            source_externe = None
            if m:
                source_externe = f"raw.githubusercontent.com (branche {m.group(1)})"
                s = m.group(2)
                externes.append({"source": f, "ligne": ligne, "adresse": m.group(0), "chemin": s})
            elif s.startswith(("http://", "https://", "//")):
                continue
            motif = normaliser(s)
            if not motif or not (("/" in motif) or motif.endswith(EXT_DONNEES)):
                continue
            if f.startswith("netlify/") or posixpath.dirname(f) == "":
                base = motif
            else:
                base = motif  # le site sert depuis la racine : chemins relatifs à la page = racine (pages à la racine)
            trouves, methode = index.correspond(base)
            if methode == "trop_vague":
                continue
            for cible in trouves:
                if cible in est_cible:
                    relations[cible].append({"source": f, "ligne": ligne, "motif": base, "methode": methode,
                                             "confiance": "haute" if methode == "exact" else "moyenne",
                                             "action": "lecture", "indice": ("lecture directe " + source_externe) if source_externe else "chaîne JS/HTML (fetch ou constante d'adresse)",
                                             "langage": "javascript" if f.endswith((".js", ".mjs")) else "html"})
        if f.endswith((".html", ".htm")):
            scripts = [normaliser(s) for s in RX_SCRIPT.findall(texte)]
            liens = [normaliser(s) for s in RX_LIEN.findall(texte)]
            pages[f] = {"scripts": [s for s in scripts if s and s in index.ensemble],
                        "scripts_externes": [s for s in RX_SCRIPT.findall(texte) if s.startswith("http")],
                        "feuilles": [s for s in liens if s and s in index.ensemble]}

    # ---- Workflows -------------------------------------------------------------------------------------
    workflows = {}
    for f in tous:
        if f.startswith(".github/workflows/") and f.endswith((".yml", ".yaml")):
            workflows[f] = analyser_workflow(f, contenus[f], modules, index)
            for p in workflows[f]["fichiers_publies_existants"]:
                if p in est_cible:
                    relations[p].append({"source": f, "ligne": None, "motif": " ".join(workflows[f]["git_add"])[:200],
                                         "methode": "git add", "confiance": "haute", "action": "publication_git",
                                         "indice": "fichier commité et poussé par le workflow", "langage": "workflow"})
            for filtre in workflows[f]["filtres"]:
                if filtre["filtre"] == "paths":
                    for motif in filtre["valeurs"]:
                        for p in index.correspond(normaliser(motif.replace("**", "*")) or motif)[0]:
                            if p in est_cible:
                                relations[p].append({"source": f, "ligne": None, "motif": motif, "methode": "paths", "confiance": "haute",
                                                     "action": "declencheur", "indice": f"filtre paths de {filtre['evenement']}", "langage": "workflow"})

    # ---- Fermetures d'imports ---------------------------------------------------------------------------
    def fermeture(depart: list[str]) -> set[str]:
        vus, pile = set(), [m for m in depart if m in graphe]
        while pile:
            m = pile.pop()
            if m in vus:
                continue
            vus.add(m)
            pile.extend(graphe.get(m, []))
        return vus

    for wf in workflows.values():
        depart = [e["module"] for e in wf["points_entree"] if e.get("module")]
        # pytest : modules de tests visés (fichiers ou dossier tests entier)
        for t in wf["pytest"]:
            t = t.split("::")[0]
            if t.endswith(".py"):
                depart.append(t[:-3].replace("/", "."))
            elif t.rstrip("/") == "tests":
                depart += [m for m in modules if m.startswith("tests.")]
        fe = fermeture(depart)
        wf["modules_atteints"] = sorted(modules[m] for m in fe)

    # ---- Agrégation par fichier ------------------------------------------------------------------------
    module_vers_workflows = defaultdict(set)
    for wf_chemin, wf in workflows.items():
        for m in wf["modules_atteints"]:
            module_vers_workflows[m].add(wf_chemin)
    page_vers_scripts = {p: set(v["scripts"]) | {p} for p, v in pages.items()}

    # Paquets « moteurs » et modules clés.
    paquets = sorted({m.split(".")[0] for m in modules if "." in m and not m.startswith("tests.")})
    moteurs = {}
    for paquet in paquets:
        mods = [m for m in modules if m == paquet or m.startswith(paquet + ".")]
        fe = fermeture(mods)
        moteurs[paquet] = {"modules_du_paquet": len(mods), "modules_atteints": len(fe), "_ferme": {modules[x] for x in fe}}
    for cle in ("contrat_moteur", "calculs", "run_pipeline", "scraper_details", "precalcul", "verif_pronostic",
                "verif_categories", "verif_matrice", "historique_mensuel", "archive_donnees_test", "assemblage_equipes",
                "tickets_note", "accueil_tickets", "journal_rentabilite", "enregistre_scores_historique",
                "collecte_football_data", "archive_football_data"):
        if cle in modules:
            fe = fermeture([cle])
            moteurs[cle + ".py"] = {"modules_du_paquet": 1, "modules_atteints": len(fe), "_ferme": {modules[x] for x in fe}}

    importateurs = defaultdict(set)  # module -> modules (hors tests) qui l'importent directement
    for m, deps in graphe.items():
        if not m.startswith("tests."):
            for dmod in deps:
                importateurs[modules[dmod]].add(modules[m])
    fichiers_sortie = {}
    sans_lecteur = []
    for cible in sorted(cibles):
        rels = relations.get(cible, [])
        # dédoublonnage
        uniq, vus = [], set()
        for r in rels:
            k = (r["source"], r["ligne"], r["action"], r["methode"])
            if k not in vus:
                vus.add(k)
                uniq.append(r)
        sources_code = {r["source"] for r in uniq if r["langage"] == "python"}
        lecteurs = sorted({r["source"] for r in uniq if "lecture" in r["action"] or r["action"] in ("test_existence",)})
        ecrivains = sorted({r["source"] for r in uniq if "ecriture" in r["action"]})
        indetermines = sorted({r["source"] for r in uniq if r["action"] in ("indetermine", "definition")})
        wf_publient = sorted({r["source"] for r in uniq if r["action"] == "publication_git"})
        wf_indirects = set()
        for s in sources_code:
            wf_indirects |= module_vers_workflows.get(s, set())
        pages_qui_lisent = sorted({p for p, scripts in page_vers_scripts.items()
                                   if any(r["source"] in scripts for r in uniq if r["langage"] in ("javascript", "html"))})
        moteurs_qui_touchent = sorted(m for m, v in moteurs.items() if sources_code & v["_ferme"])
        lu_par_tests_seulement = bool(sources_code) and all(s.startswith("tests/") for s in sources_code)
        accesseurs = {s for s in sources_code if not s.startswith("tests/")}
        via_passerelle = set()
        for s in accesseurs:
            via_passerelle |= importateurs.get(s, set())
        via_passerelle -= accesseurs
        entree = {
            "famille": c.famille(cible),
            "taille_octets": tailles[cible],
            "lecteurs": lecteurs,
            "ecrivains": ecrivains,
            "references_action_indeterminee": indetermines,
            "workflows_qui_publient": wf_publient,
            "workflows_qui_l_atteignent_par_le_code": sorted(wf_indirects),
            "pages_du_site": pages_qui_lisent,
            "modules_qui_importent_un_accesseur": {"nombre": len(via_passerelle), "liste": sorted(via_passerelle)[:40]},
            "moteurs_et_modules_cles": moteurs_qui_touchent,
            "lu_par_les_tests_seulement": lu_par_tests_seulement,
            "lecture_directe_raw_github": any("raw.githubusercontent" in r["indice"] for r in uniq),
            "references": sorted(uniq, key=lambda r: (r["source"], r["ligne"] or 0)),
        }
        fichiers_sortie[cible] = entree
        if not any(r["langage"] in ("python", "javascript", "html") for r in uniq):
            sans_lecteur.append(cible)  # aucune référence dans le code (la publication par git add ne compte pas)

    for m in moteurs.values():
        ferme = m.pop("_ferme")
        m["fichiers_lus"] = sorted(f for f, e in fichiers_sortie.items() if any(r["source"] in ferme and ("lecture" in r["action"] or r["action"] == "test_existence") for r in e["references"]))
        m["fichiers_ecrits"] = sorted(f for f, e in fichiers_sortie.items() if any(r["source"] in ferme and "ecriture" in r["action"] for r in e["references"]))
        m["octets_lus"] = sum(tailles[f] for f in m["fichiers_lus"])
    for p, v in pages.items():
        v["donnees_lues"] = sorted(f for f, e in fichiers_sortie.items() if p in e["pages_du_site"])
        v["octets_donnees_lues"] = sum(tailles[f] for f in v["donnees_lues"])

    resultat = {
        "mission": "Mission 1 — cartographie des dépendances (lecture seule, analyse statique)",
        "genere_le": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "reference": ref,
        "methode": __doc__.strip(),
        "totaux": {
            "fichiers_cibles": len(cibles),
            "octets_cibles": sum(tailles[f] for f in cibles),
            "fichiers_references_par_le_code": len(cibles) - len(sans_lecteur),
            "fichiers_sans_reference_de_code_detectee": len(sans_lecteur),
            "octets_sans_reference_de_code_detectee": sum(tailles[f] for f in sans_lecteur),
            "modules_python": len(modules),
            "modules_python_illisibles": erreurs_syntaxe,
            "relations": sum(len(e["references"]) for e in fichiers_sortie.values()),
            "workflows": len(workflows),
            "pages_html": len(pages),
        },
        "lectures_directes_github_raw": externes,
        "workflows": workflows,
        "pages": pages,
        "moteurs_et_modules_cles": moteurs,
        "fichiers_sans_reference_de_code_detectee": sans_lecteur,
        "motifs_de_donnees_non_resolus": {k: v[:5] for k, v in sorted(non_resolus.items())},
        "graphe_imports": {modules[m]: [modules[d] for d in deps] for m, deps in sorted(graphe.items())},
        "fichiers": fichiers_sortie,
        "duree_secondes": round(time.time() - t0, 1),
    }
    c.ecrire_json(c.DOSSIER / "AUDIT_DEPENDANCES_DONNEES.json", resultat)
    t = resultat["totaux"]
    print(f"{t['fichiers_cibles']} fichiers cibles, {t['relations']} relations, {t['fichiers_sans_reference_de_code_detectee']} sans référence de code ; durée {resultat['duree_secondes']} s")


if __name__ == "__main__":
    main()
