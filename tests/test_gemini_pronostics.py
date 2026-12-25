import datetime as dt

import pytest

pytest.importorskip("playwright")
from renseignements import gemini_pronostics as P  # noqa: E402

NUL = {"marche": "12", "libelle": "Pas de match nul", "cote": 1.4, "verdict": "TIENT", "taux": 0.8}
MOINS = {"marche": "total_moins_3.5", "libelle": "Moins de 3,5 buts", "cote": 1.3, "verdict": "TIENT", "taux": 0.7}
MAINTENANT = dt.datetime(2026, 12, 25, 6, tzinfo=dt.timezone.utc)


def match(i, cat, heure=14, **k):
    return {"match_id": i, "statut": "a_venir", "date": "2026-12-25", "coup_d_envoi_utc": f"2026-12-25T{heure:02d}:00:00Z",
            "competition": "Ligue", "domicile": "A" + i, "exterieur": "B" + i, "categories": {"paris": cat}, "paris": {"buts": [MOINS], "equipes": [NUL]}, **k}


def liste(n=2):
    return P.selection({"matchs": [match(str(i), [NUL]) for i in range(n)]}, [], MAINTENANT)


def reponse(l1, l2, detail="Absents : non trouvé. " * 15 + "Sources : https://exemple.com/a"):
    return f"{l1}\n{l2}\n\nMATCH M1\n{detail}\nMATCH M2\n{detail}"


def test_un_pari_par_match_jamais_ne_tient_pas_ni_petite_cote():
    faible, refuse = {**NUL, "cote": 1.2}, {**NUL, "verdict": "NE TIENT PAS"}
    page = {"matchs": [match("a", [MOINS, NUL]), match("b", [faible]), match("c", [refuse]), match("d", []), match("e", [NUL], heure=5)]}
    S = P.selection(page, [], MAINTENANT)
    assert [(x["match_id"], x["pari"]["marche"]) for x in S] == [("a", "12")]


def test_match_complet_jamais_refait_incomplet_refait_trois_fois_au_plus():
    page = {"matchs": [match(i, [NUL]) for i in "abcd"]}
    anciens = [{"match_id": "a", "statut": "COMPLET", "essais": 1, "methode": P.METHODE}, {"match_id": "b", "statut": "INCOMPLET", "essais": 3, "methode": P.METHODE},
                {"match_id": "c", "statut": "INCOMPLET", "essais": 1, "methode": P.METHODE}, {"match_id": "d", "statut": "COMPLET", "essais": 1}]
    assert [x["match_id"] for x in P.selection(page, anciens, MAINTENANT)] == ["c", "d"]      # d : ancienne méthode, refait


def test_la_cote_du_remplacement_vient_d_archetype():
    L = liste()
    assert "R1 = Moins de 3,5 buts (1.3)" in P.construire_prompt(L)
    lu = P.decouper(reponse("M1 | RETENU | A | solide", "M2 | NON RETENU | R1 | cote 9.99 vue ailleurs"), 2)
    un, deux = (P.juger(x, lu[i], []) for i, x in enumerate(L, 1))
    assert (un["statut"], un["pronostic"]["marche"]) == ("COMPLET", "12")
    assert (deux["statut"], deux["pronostic"]["marche"], deux["pronostic"]["cote"]) == ("COMPLET", "total_moins_3.5", 1.3)


@pytest.mark.parametrize("ligne,manque", [("rien", "verdict"), ("M2 | NON RETENU | R9 | code inconnu", "choix"),
                                          ("M2 | RETENU | A | oui\nM2 | NON RETENU | R1 | contradiction", "verdict")])
def test_verdict_absent_faux_ou_contradictoire_reste_incomplet(ligne, manque):
    L = liste()
    f = P.juger(L[1], P.decouper(reponse("M1 | RETENU | A | ok", ligne), 2)[2], [])
    assert f["statut"] == "INCOMPLET" and manque in f["manques"] and f["pronostic"] is None


def test_sans_source_ou_sans_analyse_reste_incomplet():
    L = liste()
    r = P.decouper(reponse("M1 | RETENU | A | ok", "M2 | RETENU | A | ok", detail="court"), 2)
    assert P.juger(L[0], r[1], [])["manques"] == ["analyse", "sources"]


def test_resultat_du_pronostic_final():
    L = liste(1)
    f = P.juger(L[0], P.decouper(reponse("M1 | NON RETENU | R1 | x", ""), 1)[1], [])
    P.resultats([f], {"matchs": [{"match_id": "0", "statut": "termine", "resultat": {"buts_dom": 1, "buts_ext": 1}}]},
                {"12": lambda h, a: h != a, "total_moins_3.5": lambda h, a: h + a < 4})
    assert f["score"] == [1, 1] and f["pari"]["resultat"] == "LOSS" and f["pronostic"]["resultat"] == "WIN"


def test_une_page_de_google_n_est_pas_une_source():
    L = liste()
    r = P.decouper(reponse("M1 | RETENU | A | ok", "", detail="Absents : non trouvé. " * 15 + "https://support.google.com/knowledgepanel/answer/1"), 2)
    assert P.juger(L[0], r[1], [])["manques"] == ["sources"]


def test_classement_invente_par_gemini_refuse():
    """Aston Villa - Leeds, 24/12/2026 : Gemini donnait 33 et 16 points, le vrai classement était 25 et 27."""
    page = {"matchs": [match("v", [NUL])]}
    x = P.selection(page, [], MAINTENANT, {"v": {"dom": [7, 25, 16], "ext": [5, 27, 16]}})[0]
    assert "Av 7e avec 25 points en 16 matchs ; Bv 5e avec 27 points" in P.construire_prompt([x])
    base = "Classement : {} points\n contre {} points.\nForme : " + "solide " * 40 + "https://exemple.com/a"
    juge = lambda a, b: P.juger(x, P.decouper("M1 | RETENU | A | ok\nMATCH M1\n" + base.format(a, b), 1)[1], [])
    assert juge(33, 16)["manques"] == ["classement non conforme"] and juge(25, 27)["statut"] == "COMPLET"


def _controle(final, verdict, dom, ext, ko="2026-12-25T14:00:00Z", publie=True):
    cat = {"12": lambda h, a: h != a, "total_moins_3.5": lambda h, a: h + a < 4}
    f = {"match_id": "z", "statut": "COMPLET", "coup_d_envoi_utc": ko, "pari": dict(NUL), "pronostic": dict(final)}
    page = {"matchs": [{"match_id": "z", "paris": {"buts": [{**final, "verdict": verdict}] if publie else []}, "derniers_matchs": {
        "dom": [{"marques": a, "encaisses": b} for a, b in dom], "ext": [{"marques": a, "encaisses": b} for a, b in ext]}}]}
    P.controler([f], page, cat, MAINTENANT)
    return f.get("controle")


def test_controle_trois_cas_solides():
    assert _controle(NUL, "TIENT", [(1, 0), (0, 2)], [(3, 1), (0, 1)])["etat"] == "SOLIDE"
    c = _controle(MOINS, "TIENT", [(1, 1), (0, 0)], [(1, 0), (0, 1)])
    assert c["etat"] == "SOLIDE" and c["moins_bon"] is False and c["origine"]["dom"] == [0, 2]
    assert _controle(MOINS, "TIENT", [(1, 0), (0, 1)], [(1, 0), (0, 1)])["moins_bon"] is False      # à égalité : pas moins bon


def test_controle_trois_cas_fragiles():
    assert _controle(NUL, "TIENT AVEC RÉSERVE", [(1, 1), (0, 2)], [(3, 1), (0, 1)])["etat"] == "FRAGILE"
    assert _controle(NUL, "TIENT", [(1, 0)], [(0, 1)], publie=False)["etat"] == "FRAGILE"
    c = _controle(MOINS, "TIENT", [(3, 1), (1, 0)], [(4, 0), (0, 1)])
    assert c["moins_bon"] is True and c["dom"] == [1, 2] and c["ext"] == [1, 2]


def test_controle_fige_au_coup_d_envoi_et_non_verifiable_sans_match():
    assert _controle(NUL, "TIENT", [(1, 0)], [(0, 1)], ko="2026-12-25T05:00:00Z") is None
    assert _controle(NUL, "TIENT", [], [])["etat"] == "NON VÉRIFIABLE"


def test_les_vrais_passages_sont_donnes_a_gemini():
    m = match("p", [NUL], derniers_matchs={"dom": [{"marques": 1, "encaisses": 1}, {"marques": 2, "encaisses": 0}], "ext": [{"marques": 0, "encaisses": 3}]})
    cat = {"12": lambda h, a: h != a, "total_moins_3.5": lambda h, a: h + a < 4}
    q = P.construire_prompt(P.selection({"matchs": [m]}, [], MAINTENANT, None, cat))
    assert "Pas de match nul [passé 1/2 dom, 1/1 ext] | cote BetPawa 1.4" in q and "R1 = Moins de 3,5 buts [passé 2/2 dom, 1/1 ext] (1.3)" in q
