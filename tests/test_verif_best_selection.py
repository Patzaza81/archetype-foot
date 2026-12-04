"""Tests de contrat de l'onglet « Best sélection » d'Analyse Verdict."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_best_selection_est_place_a_cote_de_categories():
    js = (ROOT / "archetype_verif.js").read_text(encoding="utf-8")
    assert '["categories", "Catégories"], ["bestSelection", "Best sélection"]' in js


def test_catalogue_best_selection_reprend_exactement_les_neuf_types_demandes():
    js = (ROOT / "archetype_verif.js").read_text(encoding="utf-8")
    for marche in (
        'p.marche === "total_plus_1.5"', 'p.marche === "1"', 'p.marche === "2"',
        'p.marche === "1N"', 'p.marche === "N2"', 'p.marche === "dom_plus_0.5"',
        '"1N&total_plus_1.5"', '"N2&total_plus_1.5"',
        '"1N&total_moins_4.5"', '"N2&total_moins_4.5"',
        'p.marche === "total_moins_3.5"',
    ):
        assert marche in js


def test_best_selection_est_limitee_a_cinq_par_marche_et_sans_doublons():
    js = (ROOT / "archetype_verif.js").read_text(encoding="utf-8")
    assert "dejaPris = new Set()" in js
    assert "dejaPris.has(x.m.match_id)" in js
    assert "rang >= 5" in js
    assert 'm.statut === "a_venir"' in js
    assert 'p.verdict === "NE TIENT PAS"' in js
    assert "Number(C.taux_vu) < Number(C.seuil)" in js


def test_onglet_reutilise_les_cartes_et_compteurs_analyse_verdict():
    js = (ROOT / "archetype_verif.js").read_text(encoding="utf-8")
    assert 'onglet === "bestSelection" ? (BEST_SELECTION.has(m.match_id)' in js
    assert 'o === "bestSelection" ? BEST_SELECTION.size' in js
    assert 'if (ONGLET === "bestSelection") L.sort' not in js          # ordre chronologique, comme l'onglet Catégories (04/12/2026)


def test_version_du_script_est_invalidee_pour_le_deploiement():
    html = (ROOT / "pronostics_verif.html").read_text(encoding="utf-8")
    assert "archetype_verif.js?v=20261204d" in html
