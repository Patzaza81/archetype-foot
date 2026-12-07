"""Tests de Sigma Europe (onglet du moteur Europe) : coupes d'Europe seulement, pari « 12 » ; mécanique des règles à conditions, journal gelé, bilan, page."""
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
    assert [regle.cle(r) for r in P["regles"]] == ["double_chance|12"]
    r = P["regles"][0]
    assert r["cote_min"] == 1.26 and r["cote_max"] == 1.35 and r["conditions"] == []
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


def test_lignes_hors_coupes_ignorees(tmp_path):
    j = tmp_path / "journal.jsonl"
    v1 = {"type": "pronostic", "match_id": "x", "gele_le": "2026-12-06T10:00:00+00:00", "fiche": {"competition": "Italie : Serie A",
          "statut": "retenu", "coup_d_envoi_utc": "2026-12-06T19:00:00Z", "marche": "1x2|1", "cote": 1.3}}
    j.write_text(json.dumps(v1) + "\n" + json.dumps({"type": "resultat", "match_id": "x", "marche": "1x2|1", "gagne": True, "cote": 1.3}) + "\n")
    assert suivi._lire(j) == []
