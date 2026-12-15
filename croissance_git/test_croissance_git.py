"""Tests de la mission 2 (croissance Git) : helper d'ajout ciblé, réglages, verrous de concurrence.

Rangés hors de tests/ exprès : ils ne peuvent pas bloquer le pipeline de la nuit. Lancer : python -m pytest croissance_git
"""
import fnmatch
import json
import os
import subprocess
import sys

import pytest
import yaml

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HELPER = os.path.join(RACINE, ".github", "scripts", "ajout_cible.py")
CONFIG = os.path.join(RACINE, "config", "publication_git.json")
WF = os.path.join(RACINE, ".github", "workflows")
GROUPE = "pipeline-archetype-foot"


def sh(cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, shell=True, check=True, capture_output=True, text=True).stdout


def charge(nom):
    with open(os.path.join(WF, nom), encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def ecrit(chemin, texte):
    os.makedirs(os.path.dirname(chemin) or ".", exist_ok=True)
    with open(chemin, "w", encoding="utf-8") as fh:
        fh.write(texte)


# ─────────── réglages ───────────

def test_reglages_valides_et_en_observation():
    c = json.load(open(CONFIG, encoding="utf-8"))
    assert set(c["workflows"]) == {"pipeline", "journal"}
    for cle, b in c["workflows"].items():
        assert b["mode"] == "observation", "le passage en mode ciblé est une décision de Patrick"
        assert b["chemins"] and all(isinstance(m, str) and m for m in b["chemins"])
    assert c["workflows"]["pipeline"]["ajout_actuel"] == ["-A"]
    assert c["workflows"]["journal"]["ajout_actuel"] == ["-A", "data", "journal.json", "etat_systeme.json", "controle_saisons.json"]


def test_les_chemins_couvrent_les_fichiers_publies_par_le_site():
    """Tout fichier de données chargé par le site et écrit par pipeline ou journal doit être dans leurs listes."""
    c = json.load(open(CONFIG, encoding="utf-8"))
    motifs = c["workflows"]["pipeline"]["chemins"] + c["workflows"]["journal"]["chemins"]
    for f in ["precalcul_leger.json", "journal.json", "etat_systeme.json", "data/journal_intelligence.json",
              "data/sigma/pronostics.json", "data/pat_selection/robustes/pronostics.json", "data/v3/pronostics_v3.json"]:
        assert any(fnmatch.fnmatchcase(f, m) for m in motifs), f


def test_les_workflows_appellent_le_helper_avec_le_filet_d_origine():
    p = open(os.path.join(WF, "pipeline.yml"), encoding="utf-8").read()
    j = open(os.path.join(WF, "journal.yml"), encoding="utf-8").read()
    assert p.count("python3 .github/scripts/ajout_cible.py pipeline || git add -A") == 1
    assert p.count("python3 .github/scripts/ajout_cible.py pipeline --sans-rapport || git add -A") == 1
    assert "python3 .github/scripts/ajout_cible.py journal || git add -A data journal.json etat_systeme.json controle_saisons.json" in j
    # plus aucun « git add » nu dans ces deux étapes
    assert [l.strip() for l in p.splitlines() if l.strip().startswith("git add")] == []
    assert [l.strip() for l in j.splitlines() if l.strip().startswith("git add")] == []


# ─────────── helper, dans un vrai dépôt jetable ───────────

@pytest.fixture
def depot(tmp_path):
    d = tmp_path / "depot"
    d.mkdir()
    sh("git init -q -b main && git config user.name t && git config user.email t@t", d)
    for f in ["data/a.json", "data/b.json", "archive/2026-12-14.json", "racine.json", "autre/x.txt"]:
        ecrit(str(d / f), "v1\n")
    sh("git add -A && git commit -qm init", d)
    return d


def config(d, mode, chemins, ajout=("-A",)):
    ecrit(str(d / "config" / "publication_git.json"),
          json.dumps({"workflows": {"wf": {"mode": mode, "ajout_actuel": list(ajout), "chemins": chemins}}}))
    sh("git add config && git commit -qm config", d)


def lance(d, *args, resume=None):
    env = dict(os.environ)
    env.pop("GITHUB_STEP_SUMMARY", None)
    if resume:
        env["GITHUB_STEP_SUMMARY"] = str(resume)
    return subprocess.run([sys.executable, HELPER, *args], cwd=d, capture_output=True, text=True, env=env)


def modifie_tout(d):
    for f in ["data/a.json", "archive/2026-12-14.json", "racine.json", "autre/x.txt"]:
        ecrit(str(d / f), "v2\n")
    ecrit(str(d / "archive/2026-12-15.json"), "nouveau\n")
    ecrit(str(d / "data/nouveau.json"), "nouveau\n")
    os.remove(d / "data/b.json")


def index(d):
    return sorted(sh("git diff --cached --name-only", d).split())


def test_observation_indexe_exactement_comme_git_add_A(depot, tmp_path):
    config(depot, "observation", ["data/a.json", "data/b.json", "archive/*.json", "racine.json"])
    modifie_tout(depot)
    # référence : `git add -A` sur une copie identique du dépôt (dossier de travail et index)
    temoin = tmp_path / "temoin"
    sh(f"cp -a {depot} {temoin}", tmp_path)
    sh("git add -A", temoin)
    attendu = index(temoin)
    resume = tmp_path / "resume.md"
    r = lance(depot, "wf", resume=resume)
    assert r.returncode == 0, r.stderr
    assert index(depot) == attendu
    assert "::warning title=Publication Git (wf)::autre/x.txt" in r.stdout
    assert "::warning title=Publication Git (wf)::data/nouveau.json" in r.stdout
    assert "archive/2026-12-15.json" not in r.stdout   # couvert par archive/*.json
    assert "hors liste config/publication_git.json : 2 (publiés comme avant)" in resume.read_text(encoding="utf-8")


def test_ciblee_ne_garde_que_la_liste_et_ne_supprime_rien(depot):
    config(depot, "ciblee", ["data/a.json", "data/b.json", "archive/*.json", "racine.json"])
    modifie_tout(depot)
    r = lance(depot, "wf")
    assert r.returncode == 0, r.stderr
    assert index(depot) == ["archive/2026-12-14.json", "archive/2026-12-15.json", "data/a.json", "data/b.json", "racine.json"]
    # les fichiers hors liste restent sur le disque, modifiés, non indexés
    assert (depot / "autre/x.txt").read_text() == "v2\n" and (depot / "data/nouveau.json").exists()
    assert "non publié (mode ciblée)" in r.stdout


def test_ajout_limite_du_journal(depot):
    config(depot, "observation", ["data/*"], ajout=("-A", "data", "racine.json"))
    modifie_tout(depot)
    assert lance(depot, "wf").returncode == 0
    assert "autre/x.txt" not in index(depot) and "archive/2026-12-14.json" not in index(depot)
    assert {"data/a.json", "data/b.json", "data/nouveau.json", "racine.json"} <= set(index(depot))


@pytest.mark.parametrize("contenu", [None, "{pas du json", json.dumps({"workflows": {}}),
                                     json.dumps({"workflows": {"wf": {"mode": "autre", "ajout_actuel": ["-A"], "chemins": []}}})])
def test_reglages_illisibles_rendent_la_main_au_filet(depot, contenu):
    if contenu is not None:
        ecrit(str(depot / "config" / "publication_git.json"), contenu)
    modifie_tout(depot)
    r = lance(depot, "wf")
    assert r.returncode == 2 and index(depot) == []
    # le filet du workflow fait alors l'ajout d'origine
    sh("python3 -c 'import sys; sys.exit(2)' || git add -A", depot)
    assert "autre/x.txt" in index(depot)


def test_sans_rapport_ne_signale_rien(depot):
    config(depot, "observation", ["data/a.json"])
    modifie_tout(depot)
    r = lance(depot, "wf", "--sans-rapport")
    assert r.returncode == 0 and "::warning" not in r.stdout


def test_deux_publications_concurrentes_avec_le_helper(tmp_path, depot):
    """Deux clones publient en même temps sur un dépôt nu : le second se rebase (comme le pipeline) et rien n'est perdu."""
    config(depot, "observation", ["data/*", "archive/*.json", "racine.json", "autre/*"])
    nu = tmp_path / "nu.git"
    sh(f"git clone -q --bare {depot} {nu}", tmp_path)
    a, b = tmp_path / "a", tmp_path / "b"
    for c in (a, b):
        sh(f"git clone -q {nu} {c} && git -C {c} config user.name bot && git -C {c} config user.email b@b", tmp_path)
    ecrit(str(a / "data/a.json"), "de A\n")
    ecrit(str(b / "archive/2026-12-15.json"), "de B\n")
    for c, msg in ((a, "A"), (b, "B")):
        assert lance(c, "wf").returncode == 0
        sh(f"git commit -qm {msg}", c)
    sh("git push -q origin HEAD:main", a)
    with pytest.raises(subprocess.CalledProcessError):
        sh("git push -q origin HEAD:main", b)
    sh("git fetch -q origin main && git rebase -q -X theirs origin/main && git push -q origin HEAD:main", b)
    final = tmp_path / "final"
    sh(f"git clone -q {nu} {final}", tmp_path)
    assert (final / "data/a.json").read_text() == "de A\n"
    assert (final / "archive/2026-12-15.json").read_text() == "de B\n"


# ─────────── verrous de concurrence ───────────

def ecrivains_main():
    """Workflows qui poussent sur main, avec leur groupe de concurrence (workflow ou job)."""
    res = {}
    for nom in sorted(os.listdir(WF)):
        if not nom.endswith(".yml"):
            continue
        texte = open(os.path.join(WF, nom), encoding="utf-8").read()
        if "git push" not in texte:
            continue
        d = charge(nom)
        groupes = []
        if isinstance(d.get("concurrency"), dict):
            groupes.append(d["concurrency"])
        for job in (d.get("jobs") or {}).values():
            if isinstance(job.get("concurrency"), dict):
                groupes.append(job["concurrency"])
        res[nom] = groupes
    return res


def test_tout_workflow_qui_pousse_a_un_verrou():
    sans = [n for n, g in ecrivains_main().items() if not g]
    # ci-migration et inventaire-fd poussent sur LEUR branche (pas sur main)
    assert set(sans) <= {"ci-migration-v2-6-10.yml"}, sans


def test_groupe_commun_en_file_fifo():
    membres = {n: g[0] for n, g in ecrivains_main().items() if g and g[0].get("group") == GROUPE}
    assert set(membres) == {"pipeline.yml", "journal.yml", "europe.yml", "calibration_parallele.yml", "diagnostic_pages.yml",
                            "football_data_collecte.yml", "football_data_snapshot.yml", "scores_rattrapage.yml"}
    for n, c in membres.items():
        assert c.get("queue") == "max", n
        assert c.get("cancel-in-progress") is False, n   # queue: max + cancel-in-progress: true = erreur de validation GitHub


# Groupes séparés gardés exprès : leur passage est court et pressé (avant-match), attendre un pipeline de 1 à 2 h le rendrait
# inutile. Condition : leurs chemins ne recoupent aucun fichier écrit par le groupe commun (sinon un rebase -X theirs écraserait).
GROUPES_SEPARES = {
    "renseignements_fotmob.yml": ("renseignements-fotmob", ["data/renseignements/fotmob"]),
    "renseignements.yml": ("renseignements-gemini", ["data/renseignements"]),
    "selector.yml": ("archetype-selector", ["data/selector"]),
    "diagnostic_sources.yml": ("diagnostic-sources", ["diagnostic/"]),
}
# Recouvrement de dossier connu, sans fichier commun : le pipeline n'écrit que diagnostic/betpawa_combines.json,
# diagnostic_sources.py n'écrit que diagnostic/resultat_sources.json et diagnostic/sources/*.
EXCEPTIONS = {"diagnostic/betpawa_combines.json"}


def test_groupes_separes_disjoints_du_groupe_commun():
    c = json.load(open(CONFIG, encoding="utf-8"))
    communs = c["workflows"]["pipeline"]["chemins"] + c["workflows"]["journal"]["chemins"]
    for nom, (groupe, prefixes) in GROUPES_SEPARES.items():
        g = ecrivains_main()[nom]
        assert g and g[0]["group"] == groupe and g[0].get("cancel-in-progress") is False, nom
        texte = open(os.path.join(WF, nom), encoding="utf-8").read()
        adds = [l.strip() for l in texte.splitlines() if l.strip().startswith("git add")]
        assert adds and all(any(p.rstrip("/") in a for p in prefixes) for a in adds), (nom, adds)
        recoupe = [m for m in communs if any(m.startswith(p) for p in prefixes) and m not in EXCEPTIONS]
        assert recoupe == [], (nom, recoupe)
