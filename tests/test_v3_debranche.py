"""V3 débranché le 29/12/2026 (Patrick) : plus calculé, plus proposé, hors menus ; l'historique reste."""
import glob
import json
import os

import construit_etat_systeme as ces
import selection_adaptative as sa
from megapower.actifs import actif
from meilleures_selections import donnees

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def test_v3_est_desactive_et_garde_dans_le_pipeline():
    assert not actif("v3") and actif("sigma")
    with open(os.path.join(RACINE, ".github", "workflows", "pipeline.yml"), encoding="utf-8") as f:
        s = f.read()
    assert "if python -m megapower.actifs v3; then python moteur_v3_pipeline.py; fi" in s
    assert "if python -m megapower.actifs v3; then python comparateur_moteurs.py; fi" in s


def test_aucun_menu_ne_mene_a_v3():
    for p in glob.glob(os.path.join(RACINE, "*.html")):
        if os.path.basename(p) != "pronostics_v3.html":
            with open(p, encoding="utf-8") as f:
                assert "pronostics_v3.html" not in f.read(), p


def test_le_dernier_fichier_v3_ne_propose_plus_rien(tmp_path, monkeypatch):
    v3 = tmp_path / "v3.json"
    v3.write_text(json.dumps({"signaux": [{"match_id": "m", "date": "2099-01-01", "moteur_v3": {"selection": {"P1": {
        "marche": "x", "marche_moteur": "1x2_domicile", "cote": 1.5, "probabilite": 0.7}}}}]}), encoding="utf-8")
    monkeypatch.setitem(sa.INPUTS, sa.V3, v3)
    assert sa.v3_du_jour() == {}
    vide = str(tmp_path / "absent.json")
    assert donnees.selections_du_jour("2098-01-01", vide, str(v3)) == []
    monkeypatch.setattr(donnees, "actif", lambda nom: True)          # rebranché : il revient tel quel
    assert len(donnees.selections_du_jour("2098-01-01", vide, str(v3))) == 1
    assert ces.construit_etat()["comparaison_moteurs"] == {}
