"""Tests de la publication limitée. Lancer : python -m pytest publication_site -q
Placés hors de tests/ : ils ne font pas partie des tests du pipeline nocturne et ne peuvent pas le bloquer."""
import json
import os
import subprocess
import sys

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPT = os.path.join(RACINE, "publication_site", "construire_site.py")


def construire(tmp_path):
    rapport = tmp_path / "rapport.json"
    sortie = tmp_path / "site"
    r = subprocess.run([sys.executable, SCRIPT, "--depot", RACINE, "--sortie", str(sortie), "--rapport", str(rapport)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    return sortie, json.load(open(rapport, encoding="utf-8"))


def test_toutes_les_pages_et_leurs_ressources(tmp_path):
    sortie, rap = construire(tmp_path)
    pages = sorted(f for f in os.listdir(RACINE) if f.endswith(".html"))
    assert sorted(rap["pages"]) == pages
    for p in pages:
        assert (sortie / p).is_file()
    assert (sortie / "_headers").is_file()
    # données lues par les pages (fetch littéral) : présentes
    for c in ["data/verif_pronostics/page_verif.json", "data/pat_selection/buts/pronostics.json",
              "data/pat_selection/points/pronostics.json", "data/pat_selection/robustes/pronostics.json",
              "journal.json", "etat_systeme.json", "precalcul_leger.json", "data/tickets_note/page.json"]:
        if os.path.exists(os.path.join(RACINE, c)):
            assert (sortie / c).is_file(), c


def test_rien_d_interdit_n_est_publie(tmp_path):
    sortie, rap = construire(tmp_path)
    publies = list(rap["fichiers"])
    assert not [c for c in publies if c.endswith(".py")]
    assert not [c for c in publies if c.startswith((".github/", "data/archive_test/", "historique_pronostics/", "tests/"))]
    assert rap["publies_mais_interdits"] == []


def test_copie_identique_et_chemins_conserves(tmp_path):
    import hashlib
    sortie, rap = construire(tmp_path)
    for c, info in rap["fichiers"].items():
        h = hashlib.sha256((sortie / c).read_bytes()).hexdigest()
        assert h == info["sha256"], c


def test_aucune_reference_statique_non_couverte(tmp_path):
    _, rap = construire(tmp_path)
    assert rap["references_absentes_du_depot"] == {}
