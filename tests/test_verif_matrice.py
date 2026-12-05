"""Matrice de Best sélection (Patrick, 04/12/2026) : critères appris sur les résultats réels de l'onglet Catégories, marché par marché.
L'onglet Catégories reste intact."""
import json
from pathlib import Path

import verif_matrice as VM

ROOT = Path(__file__).resolve().parents[1]
CFG = {"fixes": ["total_plus_1.5"], "exclusions": {"12": {"depuis": "2026-12-04", "reactiver_si_taux_superieur_a": 0.5}}, "lissage_championnat": 5}


def ligne(marche, gagne, date="2026-11-30", comp="A", **crit):
    return {"match_id": f"{marche}{gagne}{date}{comp}{crit}", "date": date, "marche": marche, "competition": comp, "gagne": gagne, "criteres": crit}


def test_config_du_depot_suit_les_decisions_de_patrick():
    c = VM.config()
    assert c["fixes"] == ["total_plus_1.5"]
    assert c["exclusions"]["12"]["reactiver_si_taux_superieur_a"] == 0.5
    assert c["exclusions"]["12"]["depuis"] == "2026-12-04"


def test_le_signe_du_critere_suit_les_resultats_reels():
    L = [ligne("1", True, cote=1.3), ligne("1", True, cote=1.35), ligne("1", False, cote=1.7), ligne("1", False, cote=1.8)]
    M = VM.calculer(L, CFG)["marches"]["1"]
    assert M["criteres"]["cote"]["corr"] < 0
    assert M["criteres"]["cote"]["moyenne_gagnes"] < M["criteres"]["cote"]["moyenne_perdus"]


def test_chaque_marche_a_ses_propres_criteres():
    L = [ligne("1", True, cote=1.3), ligne("1", False, cote=1.8),
         ligne("N2", True, cote=1.8), ligne("N2", False, cote=1.3)]
    m = VM.calculer(L, CFG)["marches"]
    assert m["1"]["criteres"]["cote"]["corr"] < 0 < m["N2"]["criteres"]["cote"]["corr"]


def test_la_note_classe_mieux_le_candidat_qui_ressemble_aux_gagnes():
    L = [ligne("1", True, taux=0.8), ligne("1", True, taux=0.75), ligne("1", False, taux=0.55), ligne("1", False, taux=0.6)]
    mat = VM.calculer(L, CFG)
    bon, mauvais = VM.noter("1", "A", {"taux": 0.8}, mat), VM.noter("1", "A", {"taux": 0.55}, mat)
    assert bon["score"] > mauvais["score"]
    assert 0.01 <= bon["note"] <= 0.99


def test_le_championnat_compte():
    L = [ligne("1", True, comp="Bon", taux=0.7), ligne("1", True, comp="Bon", taux=0.7),
         ligne("1", False, comp="Mauvais", taux=0.7), ligne("1", False, comp="Mauvais", taux=0.7)]
    mat = VM.calculer(L, CFG)
    assert VM.noter("1", "Bon", {"taux": 0.7}, mat)["score"] > VM.noter("1", "Mauvais", {"taux": 0.7}, mat)["score"]


def test_plus_de_1_5_reste_tel_quel():
    mat = VM.calculer([ligne("total_plus_1.5", True, taux=0.8), ligne("total_plus_1.5", False, taux=0.6)], CFG)
    assert mat["marches"]["total_plus_1.5"]["statut"] == "fixe"
    assert VM.noter("total_plus_1.5", "A", {"taux": 0.8}, mat) is None


def test_marche_12_exclu_tant_qu_il_ne_fait_pas_mieux_que_3_sur_6_depuis_l_exclusion():
    avant = [ligne("12", True, date="2026-11-28")] * 7
    assert VM.calculer(avant, CFG)["marches"]["12"]["statut"] == "exclu"            # les résultats d'avant l'exclusion ne comptent pas
    moitie = avant + [ligne("12", True, date="2026-12-05"), ligne("12", False, date="2026-12-06")]
    assert VM.calculer(moitie, CFG)["marches"]["12"]["statut"] == "exclu"           # 50 % : pas mieux que 3 sur 6
    mieux = moitie + [ligne("12", True, date="2026-12-07")]
    assert VM.calculer(mieux, CFG)["marches"]["12"]["statut"] == "actif"


def test_appliquer_ne_retire_rien_de_l_onglet_categories_et_note_les_paris():
    mat = VM.calculer([ligne("1", True, taux=0.8), ligne("1", False, taux=0.5)], CFG)
    p = lambda mk: {"marche": mk, "taux": 0.7, "cote": 1.4, "verdict": "TIENT", "reussite_dom": [3, 4], "reussite_ext": [3, 4], "categorie": {"conditions": []}}
    d = {"matchs": [{"match_id": "x", "competition": "A", "statut": "a_venir", "categories": {"mesures": {}, "paris": [p("1"), p("12"), p("total_plus_1.5")]}}]}
    VM.appliquer(d, mat)
    cat = d["matchs"][0]["categories"]
    assert [q["marche"] for q in cat["paris"]] == ["1", "12", "total_plus_1.5"]          # onglet Catégories intact
    assert "exclus" not in cat
    assert "note" in cat["paris"][0]["matrice"]
    assert cat["paris"][1]["matrice"] == {"exclu": True} and cat["paris"][2]["matrice"] == {"fixe": True}
    assert "matrice_categories" in d


def test_l_onglet_categories_n_affiche_rien_de_la_matrice():
    js = (ROOT / "archetype_verif.js").read_text(encoding="utf-8")
    assert "categories_exclus" not in js and "categories_exclus" not in (ROOT / "verif_pronostic.py").read_text(encoding="utf-8")
    debut = js.index("function phraseCategories(m, p)"); fin = js.index("function resume(m, onglet)")
    assert "phraseMatrice" not in js[debut:fin]                                         # phrase de l'onglet Catégories inchangée
    assert 'ONGLET === "categories" ? noteCategories(d) : ONGLET === "bestSelection" ? noteMatrice(d)' in js
    assert "(p.matrice && p.matrice.exclu)" in js                                         # marché exclu : écarté de Best sélection seulement


def test_enregistrer_n_ecrit_que_les_matchs_a_venir_et_seulement_quand_ca_change(tmp_path):
    ch = tmp_path / "c.jsonl"
    p = {"marche": "1", "taux": 0.7, "cote": 1.4, "verdict": "TIENT", "reussite_dom": [3, 4], "reussite_ext": [3, 4], "categorie": {"conditions": []}}
    d = {"matchs": [{"match_id": "x", "competition": "A", "statut": "a_venir", "coup_d_envoi_utc": "2026-12-10T15:00:00Z", "categories": {"mesures": {"EH": 1.2}, "paris": [p]}},
                    {"match_id": "y", "competition": "A", "statut": "termine", "coup_d_envoi_utc": "2026-12-01T15:00:00Z", "categories": {"mesures": {}, "paris": [p]}}]}
    assert VM.enregistrer(d, "2026-12-04T10:00:00Z", ch) == 1
    assert VM.enregistrer(d, "2026-12-04T11:00:00Z", ch) == 0
    r = json.loads(ch.read_text().splitlines()[0])
    assert r["match_id"] == "x" and r["criteres"]["EH"] == 1.2 and r["criteres"]["verdict"] == 1.0


def test_la_page_utilise_la_note_de_la_matrice_pour_best_selection():
    js = (ROOT / "archetype_verif.js").read_text(encoding="utf-8")
    assert "if (p.matrice && p.matrice.score != null) return p.matrice.score;" in js
    assert "function noteMatrice(d)" in js
    src = (ROOT / "verif_pronostic.py").read_text(encoding="utf-8")
    assert "VM.recalculer(); VM.appliquer(d, VM.matrice_figee()); VM.enregistrer(d, d[\"genere_le\"])" in src      # matrice FIGÉE (05/12/2026)


def test_best_selection_utilise_la_matrice_figee_qui_ne_change_plus_d_elle_meme():
    """Patrick (05/12/2026) : plus aucun recalcul automatique des notes de Best sélection ; matrice figée sur les résultats du 25/11 au 03/12."""
    F = json.loads((ROOT / "config" / "matrice_best_figee.json").read_text(encoding="utf-8"))
    assert F["fige_le"] == "2026-12-05" and F["resultats_jusqu_au"] == "2026-12-03"
    M = VM.matrice_figee()
    assert M == F["matrice"] and M["marches"]["12"]["statut"] == "exclu" and M["marches"]["total_plus_1.5"]["statut"] == "fixe"
    src = (ROOT / "verif_pronostic.py").read_text(encoding="utf-8")
    assert "VM.appliquer(d, VM.recalculer())" not in src
