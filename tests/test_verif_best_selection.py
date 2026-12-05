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


def test_best_selection_est_limitee_a_cinq_par_marche_et_par_jour_sans_doublons():
    js = (ROOT / "archetype_verif.js").read_text(encoding="utf-8")
    assert "dejaPris = new Set()" in js
    assert "dejaPris.has(x.m.match_id)" in js
    assert "const jour = horaire(x.m.coup_d_envoi_utc).date;" in js            # 5 par jour de Douala et par marché (Patrick, 05/12/2026)
    assert "if ((parJour[jour] || 0) >= 5 || dejaPris.has(x.m.match_id)) continue;" in js
    assert "rang >= 5) break" not in js                                           # plus de plafond de 5 sur toute la période ; rien n'est forcé
    assert 'm.statut === "a_venir"' in js
    assert 'm.statut === "a_venir" && horaire(m.coup_d_envoi_utc).date' in js     # jour inconnu (pas d'heure) : hors Best sélection
    assert 'p.verdict === "NE TIENT PAS"' in js
    assert "Number(C.taux_vu) >= Number(C.seuil)" in js and "!marche.test(p) || !candidatBest(p)" in js


def test_onglet_reutilise_les_cartes_et_compteurs_analyse_verdict():
    js = (ROOT / "archetype_verif.js").read_text(encoding="utf-8")
    assert 'onglet === "bestSelection" ? (BEST_SELECTION.has(m.match_id)' in js
    assert 'o === "bestSelection" ? BEST_SELECTION.size' in js
    assert 'if (ONGLET === "bestSelection") L.sort' not in js          # ordre chronologique, comme l'onglet Catégories (04/12/2026)


def test_version_du_script_est_invalidee_pour_le_deploiement():
    html = (ROOT / "pronostics_verif.html").read_text(encoding="utf-8")
    assert "archetype_verif.js?v=20261205b" in html and "af-verif.css?v=20261205b" in html


def test_cinq_par_jour_jamais_forces_sur_des_donnees(tmp_path):
    """Patrick (05/12/2026) : 5 meilleurs par marché ET par jour ; un jour sans assez de candidats en garde moins."""
    import json, shutil, subprocess
    if not shutil.which("node"):
        import pytest
        pytest.skip("node absent")
    js = (ROOT / "archetype_verif.js").read_text(encoding="utf-8")
    pick = lambda a, b: js[js.index(a):js.index(b, js.index(a))]
    code = "\n".join([pick("function jourFr", "function horaire"), pick("function horaire", "const ONGLETS_PAGE"), pick("const MARCHES_BEST", "const pariTotalEtude")])
    pari = lambda taux: {"marche": "total_moins_3.5", "taux": taux, "verdict": "TIENT", "cote": 1.4, "categorie": {"taux_vu": 0.8, "seuil": 0.75}}
    matchs = [{"match_id": f"a{i}", "statut": "a_venir", "coup_d_envoi_utc": "2026-12-05T15:00:00Z", "categories": {"paris": [pari(0.9 - i / 100)]}} for i in range(7)]
    matchs += [{"match_id": f"b{i}", "statut": "a_venir", "coup_d_envoi_utc": "2026-12-06T23:30:00Z", "categories": {"paris": [pari(0.5)]}} for i in range(2)]   # 00:30 le 07 à Douala
    matchs += [{"match_id": "sans_heure", "statut": "a_venir", "coup_d_envoi_utc": None, "categories": {"paris": [pari(0.99)]}}]
    f = tmp_path / "t.js"
    f.write_text(code + "\nconst R = calculerBestSelection(" + json.dumps({"matchs": matchs}) + ");\nconsole.log(JSON.stringify([...R].map(([id, B]) => [id, B.jour, B.rang])));", encoding="utf-8")
    R = json.loads(subprocess.run(["node", str(f)], capture_output=True, text=True, check=True).stdout)
    jours = {}
    for _, j, _r in R:
        jours[j] = jours.get(j, 0) + 1
    assert sorted(jours.values()) == [2, 5]                    # 5 le samedi (sur 7 candidats), 2 le lundi (rien de forcé)
    assert [x[0] for x in R if x[2] <= 5 and x[0].startswith("a")] == ["a0", "a1", "a2", "a3", "a4"]   # les 5 meilleurs du jour
    assert "sans_heure" not in [x[0] for x in R]


def _executer(tmp_path, matchs, sortie):
    import json, shutil, subprocess
    if not shutil.which("node"):
        import pytest
        pytest.skip("node absent")
    js = (ROOT / "archetype_verif.js").read_text(encoding="utf-8")
    pick = lambda a, b: js[js.index(a):js.index(b, js.index(a))]
    code = "\n".join([pick("function jourFr", "function horaire"), pick("function horaire", "const ONGLETS_PAGE"), pick("const MARCHES_BEST", "const pariTotalEtude")])
    f = tmp_path / "t.js"
    f.write_text(code + "\nconst R = calculerBestSelection(" + json.dumps({"matchs": matchs}) + ");\nconsole.log(JSON.stringify(" + sortie + "));", encoding="utf-8")
    return json.loads(subprocess.run(["node", str(f)], capture_output=True, text=True, check=True).stdout)


def test_autre_tendance_forte_du_match_seulement_si_mieux_notee_que_le_principal(tmp_path):
    """Patrick (05/12/2026) : marché principal affiché ; un autre marché du match mieux noté est montré plaque dépliée (un seul, le meilleur)."""
    p = lambda mk, note, verdict="TIENT": {"marche": mk, "taux": 0.8, "verdict": verdict, "cote": 1.4, "matrice": {"note": note, "score": note}, "categorie": {"taux_vu": 0.8, "seuil": 0.75}}
    ko = "2026-12-05T06:00:00Z"
    matchs = [
        {"match_id": "vvaren", "statut": "a_venir", "coup_d_envoi_utc": ko, "categories": {"paris": [p("1N&total_moins_4.5", 0.92), p("total_moins_3.5", 0.97), p("dom_plus_0.5", 0.95)]}},
        {"match_id": "moins_bien", "statut": "a_venir", "coup_d_envoi_utc": ko, "categories": {"paris": [p("1N&total_moins_4.5", 0.93), p("total_moins_3.5", 0.90)]}},
        {"match_id": "ntp", "statut": "a_venir", "coup_d_envoi_utc": ko, "categories": {"paris": [p("1N&total_moins_4.5", 0.91), p("total_moins_3.5", 0.99, "NE TIENT PAS"), p("12", 0.99)]}},
    ]
    R = dict(_executer(tmp_path, matchs, "[...R].map(([id, B]) => [id, [B.pari.marche, B.tendance && B.tendance.marche]])"))
    assert R["vvaren"] == ["dom_plus_0.5", "total_moins_3.5"]          # principal selon l'ordre des marchés ; tendance = la mieux notée des autres
    assert R["moins_bien"] == ["1N&total_moins_4.5", None]             # aucune autre mieux notée : rien de plus
    assert R["ntp"] == ["1N&total_moins_4.5", None]                    # « ne tient pas » et marché hors Best sélection : jamais
    js = (ROOT / "archetype_verif.js").read_text(encoding="utf-8")
    assert "vf-tendance" in js and ".ax-carte.ax-replie .vf-tendance{display:none}" in (ROOT / "af-verif.css").read_text(encoding="utf-8")   # visible seulement plaque dépliée
