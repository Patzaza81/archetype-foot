"""Tests de Sigma Europe (onglet du moteur Europe) : coupes d'Europe seulement, règle 1 « 12 », règle 2 « moteur Europe » ; mécanique des règles à conditions, journal gelé, bilan, page."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pytest

from moteur_sigma_europe import regle, suivi

P = regle.charger_parametres()
COUPE = "Europe : Ligue Europa Phase de Ligue"
# Mécanique des règles à conditions (non utilisée en production) : deux règles du portefeuille de Sigma.
P1 = {**P, "regles": [
    {"marche": "over_under_exterieur_1.5", "issue": "moins", "famille": "buts_equipe", "cote_min": 1.26, "cote_max": 1.30,
     "conditions": [["aCS", ">=", 0.167], ["TOT", ">=", 2.458]], "etude": {"n": [628], "gagnes": [484]}, "archive": {"n": 44, "gagnes": 33}},
    {"marche": "1x2", "issue": "1", "famille": "resultat", "cote_min": 1.26, "cote_max": 1.35,
     "conditions": [["hN", "<=", 0.333], ["aD", "<=", 0.8]], "etude": {"n": [518], "gagnes": [399]}, "archive": {"n": 49, "gagnes": 41}}]}
JOUR = "2026-12-06"


def _serie(scores, domicile, debut="2026-09-01"):
    d0 = datetime.fromisoformat(debut)
    return [{"date": (d0 + timedelta(days=7 * i)).strftime("%Y-%m-%d"), "domicile": domicile, "buts_marques": m, "buts_encaisses": e,
             "adversaire": f"Adv {i}"} for i, (m, e) in enumerate(scores)]


DOM = _serie([(3, 0)] * 8, True)                          # hM 3, hC 0, hN 0
EXT = _serie([(1, 0)] * 2 + [(1, 2)] * 6, False)          # aM 1, aC 1,5, aCS 0,25, aD 0,75


def _cotes(ext15=1.28, c1=1.30, c12=1.30):
    return {"1x2": {"1": c1, "N": 5.0, "2": 9.0}, "over_under_2.5": {"plus": 1.7, "moins": 2.1},
            "over_under_exterieur_1.5": {"plus": 3.2, "moins": ext15}, "double_chance": {"1N": 1.1, "N2": 2.5, "12": c12}}


def test_parametres_v2():
    assert [regle.cle(r) for r in P["regles"]] == ["double_chance|12", "moteur_europe|meilleur"]
    r = P["regles"][0]
    assert r["cote_min"] == 1.26 and r["cote_max"] == 1.35 and r["conditions"] == []
    r2 = P["regles"][1]
    assert (r2["proba_min"], r2["cote_min"], r2["cote_max"], r2["exclus"]) == (0.80, 1.26, 1.60, ["double_chance|12"])
    assert r2["archive"] == {"n": 43, "gagnes": 34}


@pytest.mark.parametrize("v3,sigma,score", [
    ("under_4_5", "over_under_4.5|moins", (2, 2)), ("home_under_3_5", "over_under_domicile_3.5|moins", (3, 0)),
    ("away_over_0_5", "over_under_exterieur_0.5|plus", (0, 1)), ("dc_1X", "double_chance|1N", (1, 1)),
    ("handicap_-1.5_1", "handicap_1.5|domicile", (0, 1)), ("handicap_0.5_2", "handicap_-0.5|exterieur", (1, 1)),
    ("handicap_-2_1", "handicap_3issues_2|1", (0, 1)), ("handicap_1_X", "handicap_3issues_-1|X", (2, 1)),
    ("clean_away_no", "cages_inviolees_exterieur|non", (1, 0)), ("1x2_X", "1x2|N", (0, 0))])
def test_marches_du_moteur_europe_en_cles_sigma(v3, sigma, score):
    """Même pari des deux côtés : le score qui fait gagner le marché du moteur Europe fait gagner la clé Sigma, et l'inverse."""
    from moteur_europe.socle.markets import gagne as gagne_v3
    assert regle.depuis_moteur_europe(v3) == sigma
    k, i = sigma.split("|", 1)
    for h in range(6):
        for a in range(6):
            assert regle.gagne(k, i, h, a) == gagne_v3(v3, h, a)
    assert regle.gagne(k, i, *score)
    assert regle.depuis_moteur_europe("btts_yes") is None and regle.depuis_moteur_europe("handicap_0.5_X") is None


def _cotes2(c12=1.40, u45=1.35, c1=1.10):
    return {**_cotes(c12=c12, c1=c1), "over_under_4.5": {"plus": 3.0, "moins": u45}}


@pytest.mark.parametrize("c12,u45,proba,attendu", [
    (1.40, 1.35, 0.85, ("retenu", 1, "over_under_4.5|moins")),   # « 12 » hors fenêtre : règle 2
    (1.30, 1.35, 0.85, ("retenu", 0, "double_chance|12")),        # règle 1 d'abord
    (1.40, 1.35, 0.79, ("ecarte", None, None)),                   # sous 80 %
    (1.40, 1.61, 0.85, ("ecarte", None, None)),                   # cote au-dessus de 1,60
    (1.40, 1.25, 0.85, ("ecarte", None, None))])                  # cote sous 1,26
def test_regle_2_moteur_europe(c12, u45, proba, attendu):
    probas = {"over_under_4.5|moins": proba, "double_chance|12": 0.95, "1x2|1": 0.92, "over_under_2.5|moins": 0.10}
    e = regle.evaluer(DOM[:2], EXT[:1], JOUR, _cotes2(c12, u45), P, probas)
    assert (e["statut"], e.get("regle"), e.get("marche")) == attendu       # « 12 » exclu, « 1 » à 1,10 hors fenêtre
    if attendu[1] == 1:
        assert e["proba"] == proba and e["cote"] == u45
    assert regle.evaluer(DOM[:2], EXT[:1], JOUR, _cotes2(c12, u45), P)["statut"] == ("retenu" if c12 <= 1.35 else "ecarte")   # sans moteur Europe


def _entree():
    eu_d = _serie([(1, 0)] * 6, True, "2025-09-01")
    eu_e = _serie([(0, 1)] * 6, False, "2025-09-01")
    return {"europe_dom": eu_d, "europe_ext": eu_e, "ligue_dom": _serie([(1, 0)] * 6, True), "ligue_ext": _serie([(0, 1)] * 6, False),
            "handicap_lines": [-1.5, 0.5]}


def test_probas_moteur_europe():
    pr = regle.probas_moteur_europe(_entree())
    assert pr["over_under_4.5|moins"] > 0.9 and pr["double_chance|1N"] > pr["1x2|1"] and "handicap_1.5|domicile" in pr
    assert abs(pr["over_under_2.5|plus"] + pr["over_under_2.5|moins"] - 1) < 1e-9
    assert regle.probas_moteur_europe(None) == {}
    assert regle.probas_moteur_europe({**_entree(), "europe_ext": _entree()["europe_ext"][:2]}) == {}   # moins de 3 matchs : pas évaluable
    assert set(P["competitions"]) == set(P["familles"]) == {"ldc", "el", "ecl"}


@pytest.mark.parametrize("nom,cle", [("Europe : Ligue des Champions Phase de Ligue", "ldc"), ("Europe : Ligue Europa  Phase de Ligue", "el"),
                                     ("Europe : Ligue Conférence Phase de Ligue", "ecl"), ("Angleterre : Premier League", None),
                                     ("Etats-Unis : MLS MLS Cup - Demi-finales de Conférence", None), (None, None)])
def test_competition(nom, cle):
    assert regle.competition(nom, P) == cle


@pytest.mark.parametrize("c12,statut", [(1.26, "retenu"), (1.35, "retenu"), (1.25, "ecarte"), (1.36, "ecarte"), (None, "ecarte")])
def test_regle_12(c12, statut):
    e = regle.evaluer(DOM[:2], EXT[:1], JOUR, _cotes(c12=c12), P)       # pas de mesure demandée : peu d'historique suffit
    assert e["statut"] == statut and (statut != "retenu" or (e["marche"] == "double_chance|12" and e["cote"] == c12))
    assert regle.gagne("double_chance", "12", 1, 0) and not regle.gagne("double_chance", "12", 2, 2)


def test_mesures():
    m = regle.mesures(DOM, EXT, JOUR, _cotes(), P)
    assert m["hM"] == 3 and m["hC"] == 0 and m["hN"] == 0 and m["aCS"] == pytest.approx(0.25) and m["aD"] == pytest.approx(0.75)
    assert m["TOT"] == pytest.approx(2.75) and m["dC"] == pytest.approx(-1.5)
    s = 1 / 1.3 + 1 / 5 + 1 / 9
    assert m["p1"] == pytest.approx((1 / 1.3) / s) and m["pN"] == pytest.approx(0.2 / s)


def test_anti_fuite():
    futur = _serie([(0, 5)] * 3, True, debut=JOUR)          # matchs du jour et après : ignorés
    assert regle.mesures(DOM + futur, EXT, JOUR, _cotes(), P)["hC"] == 0


def test_premiere_regle_remplie():
    e = regle.evaluer(DOM, EXT, JOUR, _cotes(), P1)
    assert e["statut"] == "retenu" and e["regle"] == 0 and e["marche"] == "over_under_exterieur_1.5|moins" and e["cote"] == 1.28


def test_cote_hors_fenetre_regle_suivante():
    e = regle.evaluer(DOM, EXT, JOUR, _cotes(ext15=1.45), P1)    # règle 1 : cote au-dessus de 1,30 -> règle 2 (victoire à domicile)
    assert e["statut"] == "retenu" and e["marche"] == "1x2|1" and e["cote"] == 1.30


def test_cote_sous_126_ecarte():
    e = regle.evaluer(DOM, EXT, JOUR, _cotes(ext15=1.20, c1=1.20), P1)
    assert e["statut"] == "ecarte" and e["cote"] is None


def test_donnees_insuffisantes():
    assert regle.evaluer(DOM[:4], EXT, JOUR, _cotes(), P1)["statut"] == "donnees_insuffisantes"
    sans = _cotes()
    del sans["over_under_2.5"]
    assert regle.evaluer(DOM, EXT, JOUR, sans, P1)["statut"] == "donnees_insuffisantes"


@pytest.mark.parametrize("marche,issue,h,a,attendu", [
    ("over_under_exterieur_1.5", "moins", 3, 1, True), ("over_under_exterieur_1.5", "moins", 0, 2, False),
    ("cages_inviolees_exterieur", "non", 1, 0, True), ("cages_inviolees_exterieur", "non", 0, 0, False),
    ("handicap_3issues_-2", "2", 2, 0, False), ("handicap_3issues_-2", "2", 1, 0, True),
    ("handicap_-1.5", "exterieur", 1, 0, True), ("handicap_-1.5", "exterieur", 2, 0, False),
    ("dc_total_4.5", "1N|moins", 2, 2, True), ("dc_total_4.5", "1N|moins", 3, 2, False), ("double_chance", "N2", 1, 1, True),
    ("handicap_3issues_1", "1", 0, 0, True), ("handicap_3issues_1", "1", 0, 1, False), ("handicap_1.5", "domicile", 0, 1, True),
])
def test_gagne(marche, issue, h, a, attendu):
    assert regle.gagne(marche, issue, h, a) is attendu


def test_libelles():
    assert regle.libelle("handicap_-1.5", "exterieur", "A", "B") == "B handicap +1,5"
    assert regle.libelle("over_under_domicile_1.5", "moins", "A", "B") == "A : moins de 1,5 buts"
    assert regle.libelle("cages_inviolees_exterieur", "non", "A", "B") == "A marque au moins un but"
    assert regle.libelle("dc_total_4.5", "N2|moins", "A", "B") == "B ou nul et moins de 4,5 buts"
    assert regle.libelle("double_chance", "12", "A", "B") == "Pas de match nul (A ou B)"


MAINTENANT = datetime(2026, 12, 6, 12, tzinfo=timezone.utc)


def _match(ko, cotes=None, h=None, a=None, mid="m1", competition=COUPE):
    return {"match_id": mid, "jour": ko[:10], "coup_d_envoi_utc": ko, "competition": competition, "domicile": "A", "exterieur": "B",
            "dom_matchs": DOM, "ext_matchs": EXT, "cotes": cotes or _cotes(), "h": h, "a": a}


def test_journal_gel_resultat_page(tmp_path):
    j = tmp_path / "journal.jsonl"
    m = _match("2026-12-06T19:00:00Z")
    hors = _match("2026-12-06T19:00:00Z", mid="m2", competition="Angleterre : Premier League")
    assert suivi.geler(MAINTENANT, j, [m, hors], P, cartes={}) == 1                  # championnat : jamais retenu
    assert suivi.geler(MAINTENANT, j, [m], P, cartes={}) == 0                        # même décision : rien de plus
    assert suivi.geler(MAINTENANT, j, [_match("2026-12-06T19:00:00Z", _cotes(c12=1.33))], P, cartes={}) == 1   # cote qui bouge
    assert suivi.geler(MAINTENANT + timedelta(hours=8), j, [m], P, cartes={}) == 0  # coup d'envoi passé : plus rien n'est gelé
    lignes = [json.loads(l) for l in j.read_text().splitlines()]
    assert [l["fiche"]["cote"] for l in lignes] == [1.30, 1.33] and lignes[-1]["fiche"]["famille"] == "el"
    assert suivi.resultats(j, [_match("2026-12-06T19:00:00Z", h=2, a=1)]) == 1
    assert suivi.resultats(j, [_match("2026-12-06T19:00:00Z", h=2, a=1)]) == 0
    pg = suivi.page(MAINTENANT + timedelta(days=1), j, tmp_path / "page.json", tmp_path / "etude.json")
    assert len(pg["reglees"]) == 1 and pg["reglees"][0]["resultat"] == "WIN" and pg["reglees"][0]["libelle"] == "Pas de match nul (A ou B)"
    b = pg["bilan"]
    assert b["tout"]["matchs"] == 1 and b["el"]["gagnes"] == 1 and b["tout"]["rendement"] == pytest.approx(0.33)
    assert [o["cle"] for o in pg["onglets"]] == ["tout", "ldc", "el", "ecl"]


def test_nul_perdu_et_ecarte(tmp_path):
    j = tmp_path / "journal.jsonl"
    suivi.geler(MAINTENANT, j, [_match("2026-12-06T19:00:00Z")], P, cartes={})
    suivi.resultats(j, [_match("2026-12-06T19:00:00Z", h=1, a=1)])
    assert suivi.page(MAINTENANT + timedelta(days=1), j, tmp_path / "p.json", tmp_path / "e.json")["bilan"]["tout"]["gagnes"] == 0
    j2 = tmp_path / "j2.jsonl"
    suivi.geler(MAINTENANT, j2, [_match("2026-12-06T19:00:00Z")], P, cartes={})
    assert suivi.geler(MAINTENANT, j2, [_match("2026-12-06T19:00:00Z", _cotes(c12=1.40))], P, cartes={}) == 1
    assert suivi.resultats(j2, [_match("2026-12-06T19:00:00Z", h=0, a=3)]) == 0      # écarté avant le match : aucun pari réglé


def test_regle_2_gelee_reglee_et_comptee_a_part(tmp_path):
    j = tmp_path / "journal.jsonl"
    m = _match("2026-12-06T19:00:00Z", _cotes2(u45=1.30))
    assert suivi.geler(MAINTENANT, j, [m], P, cartes={}, entrees={"m1": _entree()}) == 1
    f = suivi._lire(j)[-1]["fiche"]
    assert (f["marche"], f["regle"], f["source"], f["proba_min"], f["cote"]) == ("over_under_4.5|moins", 1, "moteur_europe", 0.80, 1.30)
    assert f["libelle"] == "Moins de 4,5 buts" and f["proba"] > 0.9 and f["archive"] == [34, 43]
    assert suivi.geler(MAINTENANT, j, [m], P, cartes={}, entrees={}) == 1          # moteur Europe absent : match écarté (ligne ajoutée)
    j2 = tmp_path / "j2.jsonl"
    suivi.geler(MAINTENANT, j2, [m], P, cartes={}, entrees={"m1": _entree()})
    assert suivi.resultats(j2, [_match("2026-12-06T19:00:00Z", h=2, a=2)]) == 1
    b = suivi.page(MAINTENANT + timedelta(days=1), j2, tmp_path / "p.json", tmp_path / "e.json")["bilan"]
    assert b["tout"]["gagnes"] == 1 and b["par_marche"]["moteur_europe|meilleur"]["matchs"] == 1 and b["par_marche"]["double_chance|12"]["matchs"] == 0


def test_lignes_hors_coupes_ignorees(tmp_path):
    j = tmp_path / "journal.jsonl"
    v1 = {"type": "pronostic", "match_id": "x", "gele_le": "2026-12-06T10:00:00+00:00", "fiche": {"competition": "Italie : Serie A",
          "statut": "retenu", "coup_d_envoi_utc": "2026-12-06T19:00:00Z", "marche": "1x2|1", "cote": 1.3}}
    j.write_text(json.dumps(v1) + "\n" + json.dumps({"type": "resultat", "match_id": "x", "marche": "1x2|1", "gagne": True, "cote": 1.3}) + "\n")
    assert suivi._lire(j) == []
