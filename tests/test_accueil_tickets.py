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


def test_cote_5_minimum():
    d = T.construire(T.candidats(_pages()), MAINTENANT)
    assert d["jour"] == "2026-12-08" and d["recommande"]["selection"] == []          # 3 matchs à 1,29-1,40 : cote 2,4, sous 5 : rien
    assert all(t["selection"] == [] for t in d["tickets"])
    cands = [{**c, "cote": 2.0} for c in T.candidats(_pages())]
    d = T.construire(cands, MAINTENANT)
    assert len(d["recommande"]["selection"]) == 3 and d["recommande"]["cote_totale"] == 8.0     # 2 × 2 = 4 < 5 : un troisième, 8
    assert d["recommande"]["cote_min"] == 5.0 and len(d["tickets"][0]["selection"]) == 3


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
    monkeypatch.setattr(T, "COTE_MIN_TICKET", 1.0)              # ici on teste le gel et le bilan, pas la cote 5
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


def _verdict():
    def p(marche, cote, taux, gagne=None):
        q = {"marche": marche, "libelle": "lib " + marche, "cote": cote, "categorie": {"taux_vu": taux}}
        return {**q, "gagne": gagne} if gagne is not None else q
    m = lambda mid, ko, statut, paris: {"match_id": mid, "coup_d_envoi_utc": ko, "statut": statut, "domicile": "D" + mid, "exterieur": "E" + mid,
                                        "competition": "Italie : Série B", "categories": {"paris": paris}}
    return {"matchs": [m("v1", "2026-12-08T18:00:00Z", "a_venir", [p("1N&total_moins_4.5", 1.33, 0.79), p("total_moins_3.5", 1.24, 0.95)]),
                       m("m1", "2026-12-08T19:00:00Z", "a_venir", [p("1N", 1.30, 0.70)]),                 # match déjà pris par Sigma à 90 % : Sigma garde
                       m("v2", "2026-12-08T13:00:00Z", "a_venir", []),                                    # pas dans Catégories : ignoré
                       m("v3", "2026-12-01T18:00:00Z", "termine", [p("1N", 1.30, 0.79, True), p("2", 1.9, 0.6, False)])]}


def test_verdict_seulement_onglet_categories():
    pages = {**_pages(), "verdict": _verdict()}
    V = [c for c in T.candidats(pages) if c["source"] == "verdict"]
    assert [(c["match_id"], c["marche_cle"]) for c in V] == [("v1", "1N&total_moins_4.5"), ("m1", "1N")]      # cote 1,24 et match terminé écartés
    assert V[0]["taux"] == 0.79 and V[0]["moteur"] == "Analyse Verdict" and V[0]["marche"] == "lib 1N&total_moins_4.5"
    L = T.du_jour(T.candidats(pages), "2026-12-08", MAINTENANT)
    assert [(c["match_id"], c["source"]) for c in L] == [("m1", "sigma"), ("v1", "verdict"), ("m5", "sigma_europe"), ("m4", "sigma")]


def test_resultats_verdict_gardes(tmp_path):
    cache = tmp_path / "res.json"
    R = T.resultats_verdict(_verdict(), cache)
    assert R == {("verdict", "v3", "1N"): True, ("verdict", "v3", "2"): False}
    assert T.resultats_verdict({"matchs": []}, cache) == R                 # la page a oublié le match : le résultat reste


def test_pipeline_lit_la_page_verdict(tmp_path, monkeypatch):
    monkeypatch.setattr(T, "COTE_MIN_TICKET", 1.0)
    S = _ecrire(tmp_path, _pages())
    (tmp_path / "verdict").mkdir()
    (tmp_path / "verdict" / "page_verif.json").write_text(json.dumps(_verdict()))
    S["verdict"] = tmp_path / "verdict"
    d = T.pipeline(MAINTENANT, S, tmp_path / "accueil")
    assert "v1" in [c["match_id"] for c in d["tickets"][0]["selection"]]


def _cat(mid, ko, marche, cote, taux, note):
    return {"match_id": mid, "source": "verdict", "moteur": "Analyse Verdict", "marche_cle": marche, "marche": marche, "cote": cote, "taux": taux,
            "note": note, "coup_d_envoi_utc": ko, "domicile": "D" + mid, "exterieur": "E" + mid, "competition": "X"}


def test_ticket_categories_plus15_puis_meilleur_de_chaque_marche():
    ko = "2026-12-08T19:00:00Z"
    C = [_cat("a", ko, "total_moins_3.5", 1.30, 0.76, 0.70), _cat("b", ko, "total_moins_3.5", 1.31, 0.76, 0.90),
         _cat("c", ko, "N2", 1.33, 0.79, 0.60), _cat("d", ko, "N2", 1.40, 0.79, 0.80),
         _cat("e", ko, "total_plus_1.5", 1.27, 0.81, None), _cat("f", ko, "total_plus_1.5", 1.26, 0.81, None),
         _cat("d", ko, "total_moins_3.5", 1.28, 0.76, 0.95),                       # match d déjà pris par N2 : pas deux fois
         _cat("g", ko, "1", 1.50, 0.72, 0.99),                                      # victoire sèche : vraie réussite 52 % sur 33 : écartée
         {**_cat("h", ko, "N2", 1.30, 0.79, 0.99), "source": "sigma"}]              # pas Verdict : hors ticket 2
    T2 = T.ticket_categories(C, "2026-12-08", MAINTENANT, {"1": [17, 33], "N2": [5, 7]})
    assert [(c["match_id"], c["marche_cle"]) for c in T2] == [("e", "total_plus_1.5"), ("f", "total_plus_1.5"), ("d", "N2"), ("b", "total_moins_3.5"),
                                                                ("c", "N2"), ("a", "total_moins_3.5")]
    assert all(c["heure"] == "20:00" for c in T2)
    many = [_cat(f"m{i}", ko, "total_moins_3.5", 1.3, 0.76, i / 100) for i in range(30)]
    assert len(T.ticket_categories(many, "2026-12-08", MAINTENANT)) == 16
