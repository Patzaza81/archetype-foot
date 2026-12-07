"""Tickets du jour de l'accueil (accueil_tickets.py) : Élites, Sigma, Sigma Europe ; un pari par match, classement, cote 1,26 ou plus,
ticket recommandé à 5 au plus, gel dès le premier match, bilan réel."""
from __future__ import annotations

import json
from datetime import datetime, timezone

import pytest

import accueil_tickets as T

MAINTENANT = datetime(2026, 12, 8, 6, 0, tzinfo=timezone.utc)        # 7 h à Douala


def _f(mid, ko, cote, marche, etude=None, dom="A", ext="B"):
    f = {"match_id": mid, "coup_d_envoi_utc": ko, "cote": cote, "marche": marche, "domicile": dom, "exterieur": ext, "competition": "Test  Ligue"}
    if etude:
        f["etude"], f["libelle"] = etude, f"pari {mid}"
    return f


def _pages():
    elites = {"etude": {"etapes": [{"reussite": 0.82}], "marches_regles": {"double_chance_1x": {"etapes": [{"reussite": 0.80}]}}},
              "etude_plus15": {"avec_cote": {"reussite": 0.816}},
              "a_venir": [_f("m1", "2026-12-08T19:00:00Z", 1.30, "victoire_domicile"), _f("m1", "2026-12-08T19:00:00Z", 1.27, "double_chance_1x"),
                          _f("m2", "2026-12-08T08:30:00Z", 1.28, "plus_1_5"),                     # 9 h 30 à Douala : avant 10 h, écarté
                          _f("m3", "2026-12-08T15:00:00Z", 1.20, "victoire_domicile")]}          # cote sous 1,26 : écarté
    sigma = {"a_venir": [_f("m4", "2026-12-08T12:00:00Z", 1.35, "1x2|1", [77, 100]), _f("m1", "2026-12-08T19:00:00Z", 1.40, "1x2|1", [90, 100])]}
    europe = {"a_venir": [_f("m5", "2026-12-08T20:00:00Z", 1.29, "double_chance|12", [78, 100]), _f("m6", "2026-12-09T20:00:00Z", 1.29, "double_chance|12", [78, 100])]}
    return {"elites": elites, "sigma": sigma, "sigma_europe": europe}


def test_un_pari_par_match_classement_et_filtres():
    L = T.du_jour(T.candidats(_pages()), "2026-12-08", MAINTENANT)
    assert [(c["match_id"], c["source"]) for c in L] == [("m1", "sigma"), ("m5", "sigma_europe"), ("m4", "sigma")]
    assert L[0]["heure"] == "20:00" and L[0]["date"] == "2026-12-08"


def test_libelles_elites():
    C = {c["marche_cle"]: c for c in T.candidats(_pages()) if c["source"] == "elites"}
    assert C["victoire_domicile"]["marche"] == "A gagne" and C["double_chance_1x"]["marche"] == "A ou nul" and C["plus_1_5"]["taux"] == 0.816


def test_recommande_cote_max_5():
    d = T.construire(T.candidats(_pages()), MAINTENANT)
    assert d["jour"] == "2026-12-08" and d["recommande"]["cote_totale"] == pytest.approx(1.40 * 1.29 * 1.35, abs=1e-4)
    cands = [{**c, "cote": 2.0} for c in T.candidats(_pages())]
    assert len(T.construire(cands, MAINTENANT)["recommande"]["selection"]) == 2       # 2 × 2 = 4 ; un troisième ferait 8


def test_jour_suivant_quand_plus_rien_aujourd_hui():
    tard = datetime(2026, 12, 8, 21, 30, tzinfo=timezone.utc)
    assert T.construire(T.candidats(_pages()), tard)["jour"] == "2026-12-09"


def _ecrire(tmp_path, pages):
    S = {}
    for k, v in pages.items():
        (tmp_path / k).mkdir()
        (tmp_path / k / "pronostics.json").write_text(json.dumps(v))
        S[k] = tmp_path / k
    return S


def test_gel_et_bilan(tmp_path, monkeypatch):
    S = _ecrire(tmp_path, _pages())
    d = T.pipeline(MAINTENANT, S, tmp_path / "accueil")
    assert not d["gele"] and len(d["tickets"][0]["selection"]) == 3
    pages = _pages()
    pages["sigma"]["a_venir"] = []                               # plus tard, les pronostics changent...
    (tmp_path / "x").mkdir()
    S2 = _ecrire(tmp_path / "x", pages)
    apres = datetime(2026, 12, 8, 12, 30, tzinfo=timezone.utc)   # ... mais le premier match (12 h UTC) a commencé : ticket gelé
    d2 = T.pipeline(apres, S2, tmp_path / "accueil")
    assert d2["gele"] and [c["match_id"] for c in d2["tickets"][0]["selection"]] == ["m1", "m5", "m4"]
    res = {("sigma", "m1", "1x2|1"): True, ("sigma_europe", "m5", "double_chance|12"): True, ("sigma", "m4", "1x2|1"): False}
    B = T.bilan(tmp_path / "accueil" / "historique", "2026-12-09", res)
    assert B["accueil_1"] == {"tickets": 1, "gagnes": 0, "paris": 3, "paris_gagnes": 2, "rendement_par_ticket": -1.0}
    res[("sigma", "m4", "1x2|1")] = True
    assert T.bilan(tmp_path / "accueil" / "historique", "2026-12-09", res)["accueil_1"]["gagnes"] == 1
    assert T.bilan(tmp_path / "accueil" / "historique", "2026-12-08", res) == {}          # le jour même : pas encore dans le bilan
