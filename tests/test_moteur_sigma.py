"""Tests du moteur Sigma : mesures, paris gagnants, ordre des règles et fenêtre de cote, journal gelé avant le coup d'envoi, bilan réel, page."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pytest

from moteur_sigma import regle, suivi

P = regle.charger_parametres()
JOUR = "2026-12-06"


def _serie(scores, domicile, debut="2026-09-01"):
    d0 = datetime.fromisoformat(debut)
    return [{"date": (d0 + timedelta(days=7 * i)).strftime("%Y-%m-%d"), "domicile": domicile, "buts_marques": m, "buts_encaisses": e,
             "adversaire": f"Adv {i}"} for i, (m, e) in enumerate(scores)]


DOM = _serie([(3, 0)] * 8, True)                          # hM 3, hC 0, hN 0
EXT = _serie([(1, 0)] * 2 + [(1, 2)] * 6, False)          # aM 1, aC 1,5, aCS 0,25, aD 0,75


def _cotes(ext15=1.28, c1=1.30):
    return {"1x2": {"1": c1, "N": 5.0, "2": 9.0}, "over_under_2.5": {"plus": 1.7, "moins": 2.1},
            "over_under_exterieur_1.5": {"plus": 3.2, "moins": ext15}}


def test_parametres_ordre_et_cotes():
    assert len(P["regles"]) == 20
    taux = [regle.taux_etude(r) for r in P["regles"]]
    assert taux == sorted(taux, reverse=True)
    assert all(r["cote_min"] == 1.26 and r["cote_max"] >= 1.26 and r["famille"] in P["familles"] for r in P["regles"])
    for r in P["regles"]:                                  # chaque pari a un gagnant défini et un libellé lisible
        regle.gagne(r["marche"], r["issue"], 1, 0)
        assert "|" not in regle.libelle(r["marche"], r["issue"], "A", "B")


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
    e = regle.evaluer(DOM, EXT, JOUR, _cotes(), P)
    assert e["statut"] == "retenu" and e["regle"] == 0 and e["marche"] == "over_under_exterieur_1.5|moins" and e["cote"] == 1.28


def test_cote_hors_fenetre_regle_suivante():
    e = regle.evaluer(DOM, EXT, JOUR, _cotes(ext15=1.45), P)     # règle 1 : cote au-dessus de 1,30 -> règle 2 (victoire à domicile)
    assert e["statut"] == "retenu" and e["marche"] == "1x2|1" and e["cote"] == 1.30


def test_cote_sous_126_ecarte():
    e = regle.evaluer(DOM, EXT, JOUR, _cotes(ext15=1.20, c1=1.20), P)
    assert e["statut"] == "ecarte" and e["cote"] is None


def test_donnees_insuffisantes():
    assert regle.evaluer(DOM[:4], EXT, JOUR, _cotes(), P)["statut"] == "donnees_insuffisantes"
    sans = _cotes()
    del sans["over_under_2.5"]
    assert regle.evaluer(DOM, EXT, JOUR, sans, P)["statut"] == "donnees_insuffisantes"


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


MAINTENANT = datetime(2026, 12, 6, 12, tzinfo=timezone.utc)


def _match(ko, cotes=None, h=None, a=None, mid="m1"):
    return {"match_id": mid, "jour": ko[:10], "coup_d_envoi_utc": ko, "competition": "Test", "domicile": "A", "exterieur": "B",
            "dom_matchs": DOM, "ext_matchs": EXT, "cotes": cotes or _cotes(), "h": h, "a": a}


def test_journal_gel_resultat_page(tmp_path):
    j = tmp_path / "journal.jsonl"
    m = _match("2026-12-06T19:00:00Z")
    assert suivi.geler(MAINTENANT, j, [m], P, cartes={}) == 1
    assert suivi.geler(MAINTENANT, j, [m], P, cartes={}) == 0                        # même décision : rien de plus
    assert suivi.geler(MAINTENANT, j, [_match("2026-12-06T19:00:00Z", _cotes(ext15=1.45))], P, cartes={}) == 1   # autre pari : une ligne de plus
    assert suivi.geler(MAINTENANT + timedelta(hours=8), j, [m], P, cartes={}) == 0  # coup d'envoi passé : plus rien n'est gelé
    lignes = [json.loads(l) for l in j.read_text().splitlines()]
    assert [l["fiche"]["marche"] for l in lignes] == ["over_under_exterieur_1.5|moins", "1x2|1"]
    assert suivi.resultats(j, [_match("2026-12-06T19:00:00Z", h=2, a=1)]) == 1       # la dernière ligne compte : victoire à domicile gagnée
    assert suivi.resultats(j, [_match("2026-12-06T19:00:00Z", h=2, a=1)]) == 0
    pg = suivi.page(MAINTENANT + timedelta(days=1), j, tmp_path / "page.json", tmp_path / "etude.json")
    assert len(pg["reglees"]) == 1 and pg["reglees"][0]["resultat"] == "WIN" and pg["reglees"][0]["libelle"] == "A gagne"
    b = pg["bilan"]
    assert b["tout"]["matchs"] == 1 and b["resultat"]["gagnes"] == 1 and b["par_marche"]["1x2|1"]["matchs"] == 1
    assert b["tout"]["rendement"] == pytest.approx(0.30)
    assert [o["cle"] for o in pg["onglets"]] == ["tout", *P["familles"]]


def test_ecarte_apres_retenu(tmp_path):
    j = tmp_path / "journal.jsonl"
    suivi.geler(MAINTENANT, j, [_match("2026-12-06T19:00:00Z")], P, cartes={})
    assert suivi.geler(MAINTENANT, j, [_match("2026-12-06T19:00:00Z", _cotes(ext15=1.2, c1=1.2))], P, cartes={}) == 1
    assert suivi.resultats(j, [_match("2026-12-06T19:00:00Z", h=0, a=3)]) == 0       # écarté avant le match : aucun pari réglé
    pg = suivi.page(MAINTENANT, j, tmp_path / "page.json", tmp_path / "etude.json")
    assert pg["a_venir"] == [] and pg["bilan"]["tout"]["matchs"] == 0
