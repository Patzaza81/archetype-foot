import json

import pytest

pytest.importorskip("playwright")
from renseignements import gemini_audit as A  # noqa: E402
from renseignements import gemini_pronostics as P  # noqa: E402
from tests.test_gemini_contexte import DETAIL, ENQUETE, LISTE  # noqa: E402

MATCH = {"match_id": "1", "domicile": "Burton Albion", "exterieur": "Barnet", "buts_attendus": [1.3, 1.4], "equipes": {"dom": {"n": 20, "buts_marques": 1.4}},
         "derniers_matchs": {"dom": [{"date": "2026-12-12", "adversaire": "Barnet FC", "marques": 2, "encaisses": 1}, {"date": "2026-12-01", "adversaire": "Wigan", "marques": 0, "encaisses": 0}],
                             "ext": [{"date": "2026-12-12", "adversaire": "Burton", "marques": 1, "encaisses": 2}]}}
PARI = {"marche": "12", "libelle": "Pas de match nul", "cote": 1.25}


def test_dossier_uniquement_des_chiffres_reels():
    d = A.dossier(MATCH, PARI, {"dom": [15, 24, 20]}, {"dom": [1, 2], "ext": [1, 1], "taux": 0.6667}, "2026-12-25")
    assert "Burton Albion 15e, 24 points en 20 matchs" in d and "1 victoires, 1 nuls, 0 défaites ; 1.00 but marqué et 0.50 encaissé" in d
    assert "2026-12-12 chez Burton Albion : Burton Albion 2-1 Barnet" in d and "80.0 %" in d and "66.7 %" in d
    assert "inconnu" in d and "Barnet à domicile : aucun match disponible" in d
    assert A.empreinte(d) == A.empreinte(d) != A.empreinte(d + ".")


def lu(ligne, detail=DETAIL):
    return P.decouper("MATCH M1\n" + detail + "\nDÉCISIONS\n" + ligne, 1)[1]


R1 = {"marche": "total_moins_3.5", "libelle": "Moins de 3,5 buts", "cote": 1.4}


@pytest.mark.parametrize("ligne,decision,final", [("M1 | CONFIRMER | A | ÉLEVÉE | ok", "CONFIRMER", "12"), ("M1 | AMÉLIORER | R1 | MOYENNE | ok", "AMÉLIORER", "total_moins_3.5"), ("M1 | REFUSER | AUCUN | FAIBLE | ok", "REFUSER", None)])
def test_trois_decisions_et_pronostic_initial_conserve(ligne, decision, final):
    d = DETAIL.replace("STATISTIQUES | SOUTIENT", "STATISTIQUES | CONTREDIT")
    f = P.juger({**LISTE[0], "remplacements": [R1]}, lu(ligne, d), [], ENQUETE)
    assert (f["statut"], f["decision"], (f["pronostic"] or {}).get("marche"), f["pari"]["marche"]) == ("COMPLET", decision, final, "12") and f["confiance"]


@pytest.mark.parametrize("ligne", ["M1 | CONFIRMER | R1 | ÉLEVÉE | x", "M1 | REFUSER | R1 | FAIBLE | x", "M1 | AMÉLIORER | AUCUN | FAIBLE | x"])
def test_decision_et_code_incoherents_refuses(ligne):
    f = P.juger({**LISTE[0], "remplacements": [R1]}, lu(ligne), [], ENQUETE)
    assert f["statut"] == "INCOMPLET" and "décision" in f["manques"]


def points(*avis):
    return [{"point": p, "avis": a} for p, a in zip(A.POINTS, avis)]


def test_decision_contraire_a_son_propre_audit():
    s, c, n, i = "SOUTIENT", "CONTREDIT", "NEUTRE", "INTROUVABLE"
    assert A.contradictions("CONFIRMER", "A", points(c, c, s, n, n, n), None) and A.contradictions("REFUSER", "AUCUN", points(s, s, n, n, n, n), None) and A.contradictions("AMÉLIORER", "R1", points(s, s, s, s, s, s), None)
    assert not A.contradictions("CONFIRMER", "A", points(s, s, c, n, n, i), None) and not A.contradictions("REFUSER", "AUCUN", points(s, i, i, n, n, n), None) and not A.contradictions("AMÉLIORER", "R1", points(s, c, n, n, n, n), None)


def test_chiffres_absents_du_dossier_reperes():
    d = "A, 10 matchs : 2 victoires, 5 nuls, 3 défaites ; a marqué 9/10"
    assert A.chiffres_faux("a marqué 9/10, gagné 2/10, sans marquer 1/10, invaincu 7/10", d) == []
    assert A.chiffres_faux("passé 5/10 et 9/10, soit 14/20", d, "5/10 9/10") == []
    assert A.chiffres_faux("a marqué 6/10, 11/12", d) == ["11/12", "6/10"]


def test_ameliorer_ne_propose_que_des_marches_mieux_soutenus():
    D = {"dom": [{"date": "2026-12-01", "adversaire": "x", "marques": m, "encaisses": e} for m, e in ((1, 0), (2, 0), (1, 1), (4, 0))], "ext": [{"date": "2026-12-01", "adversaire": "x", "marques": m, "encaisses": e} for m, e in ((1, 0), (0, 2))]}
    p = lambda k, c: {"marche": k, "libelle": k, "cote": c, "verdict": "TIENT", "taux": 0.7}
    m = {"match_id": "a", "statut": "a_venir", "date": "2026-12-25", "coup_d_envoi_utc": "2026-12-25T14:00:00Z", "competition": "L", "domicile": "A", "exterieur": "B", "derniers_matchs": D,
         "categories": {"paris": [p("12", 1.4)]}, "paris": {"buts": [p("total_plus_2.5", 1.5), p("total_moins_4.5", 1.3)]}}
    from tests.test_gemini_pronostics import MAINTENANT
    from verif_pronostic import CATALOGUE
    assert [q["marche"] for q in P.selection({"matchs": [m]}, [], MAINTENANT, None, CATALOGUE)[0]["remplacements"]] == ["total_moins_4.5"]


def test_bilan_compare_initial_et_final_une_seule_fois(tmp_path):
    f = lambda i, d, a, b: {"match_id": i, "coup_d_envoi_utc": "x", "decision": d, "methode": 10, "statut": "COMPLET", "score": [1, 0], "pari": {"marche": "12", "cote": 1.3, "resultat": a}, "pronostic": {"marche": "1", "cote": 1.5, "resultat": b} if b else None}
    F, c = [f("1", "CONFIRMER", "WIN", "WIN"), f("2", "AMÉLIORER", "LOSS", "WIN"), f("3", "REFUSER", "LOSS", None), {**f("4", "CONFIRMER", "WIN", "WIN"), "statut": "INCOMPLET"}], tmp_path / "b.jsonl"
    for _ in (1, 2):
        b = A.bilan(c, F, 10)
        assert b["total"] == {"matchs": 3, "initiaux_gagnes": 1, "finaux": 2, "finaux_gagnes": 2} and b["REFUSER"]["finaux"] == 0
    assert len([json.loads(l) for l in c.read_text().splitlines()]) == 3


def test_la_cote_seule_ne_suffit_pas_a_refuser():
    v = P.construire_prompt_code([{**LISTE[0], "archetype": {}}])
    assert "ne suffit jamais, seule, à refuser" in v and "pas un deuxième moteur" in v and "n'est pas une preuve" in v


def test_mots_voisins_et_case_oubliee_acceptes():
    a = A.lire_audit("AUDIT | ABSENCES | INDÉTERMINÉ | rien\nAUDIT | COTE | DÉFAVORABLE | 80 %\nAUDIT | STATISTIQUES | PEUT-ÊTRE | x")
    assert [(p["point"], p["avis"]) for p in a] == [("ABSENCES", "INTROUVABLE"), ("COTE", "CONTREDIT")]
    court = P.absences(LISTE[0], "ABSENT | A | Jean Dupont | ailier | 3 buts | TITULAIRE | CONFIRMÉE | Luc Martin | NEUTRE | peu\nBilan des absences : NEUTRE, rien.", None, None)
    assert court["joueurs"][0]["impact_pari"] == "NEUTRE" and court["joueurs"][0]["impact_match"] is None and court["joueurs"][0]["pourquoi"] == "peu"
