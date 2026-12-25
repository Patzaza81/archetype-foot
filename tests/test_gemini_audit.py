import json

import pytest

pytest.importorskip("playwright")
from renseignements import gemini_audit as A  # noqa: E402
from renseignements import gemini_pronostics as P  # noqa: E402
from tests.test_gemini_contexte import DETAIL, ENQUETE, LISTE  # noqa: E402
from verif_pronostic import CATALOGUE  # noqa: E402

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


PASSE = {"dom": [6, 10], "ext": [7, 10], "taux": 0.65}
INITIAL = {"marche": "12", "libelle": "Pas de match nul", "cote": 1.25, "passages": PASSE}
MIEUX = {"marche": "total_moins_3.5", "libelle": "Moins de 3,5 buts", "cote": 1.4, "verdict": "TIENT", "passages": PASSE, "comparaison": {"matchs": 20, "initial": 13, "autre": 17, "autre_seul": 6, "initial_seul": 2}}
BILANS = {"12": {"paris": 40, "reussis": 24, "taux": 0.6}, "total_moins_3.5": {"paris": 352, "reussis": 263, "taux": 0.7472}}


def pts(c, a, t, cote="CONTREDIT"):
    return [{"point": "STATISTIQUES", "avis": "SOUTIENT"}, {"point": "CONFRONTATIONS", "avis": c}, {"point": "ABSENCES", "avis": a}, {"point": "ACTUALITÉ", "avis": t}, {"point": "COTE", "avis": cote}]


S, K, N, I = "SOUTIENT", "CONTREDIT", "NEUTRE", "INTROUVABLE"


@pytest.mark.parametrize("points,mieux,decision", [
    (pts(I, I, I), None, "CONFIRMER"), (pts(N, K, I), MIEUX, "CONFIRMER"), (pts(K, K, S), MIEUX, "CONFIRMER"), (pts(S, S, S), MIEUX, "CONFIRMER"),
    (pts(K, K, N), None, "REFUSER"), (pts(I, K, K), None, "REFUSER"), (pts(K, K, K), None, "REFUSER"),
    (pts(K, N, K), MIEUX, "AMÉLIORER"), (pts(K, K, K), MIEUX, "AMÉLIORER"), (pts(K, K, I), MIEUX, "AMÉLIORER")])
def test_regle_unique_de_decision(points, mieux, decision):
    x = {"pari": INITIAL}
    d = A.decider(x, points, mieux)
    assert d[0] == decision and d[1] == {"CONFIRMER": INITIAL, "AMÉLIORER": MIEUX, "REFUSER": None}[decision]
    assert d == A.decider(x, points, mieux)                                                       # mêmes preuves, même décision
    for cote in (S, K, N, I):                                                                     # la cote ne change jamais rien
        assert A.decider(x, [*points[:4], {"point": "COTE", "avis": cote}], mieux) == d


def test_trop_peu_de_matchs_refuse():
    x = {"pari": {**INITIAL, "passages": {"dom": [3, 3], "ext": [7, 10], "taux": 0.77}}}
    assert A.decider(x, pts(S, S, S), None)[0] == "REFUSER"


def test_l_avis_brut_de_gemini_ne_change_pas_la_decision():
    x, D = {**LISTE[0], "remplacements": [MIEUX]}, []
    for ligne in ("M1 | CONFIRMER | A | ÉLEVÉE | ok", "M1 | AMÉLIORER | R1 | MOYENNE | fréquence plus haute", "M1 | REFUSER | AUCUN | ÉLEVÉE | cote sans marge"):
        f = P.juger(x, lu(ligne), [], ENQUETE, CATALOGUE, {}, BILANS)
        assert f["statut"] == "COMPLET" and f["pari"]["marche"] == "12" and f["avis_gemini"]["decision"] == ligne.split(" | ")[1]
        D.append((f["decision"], f["pronostic"]["marche"]))
    assert len(set(D)) == 1


@pytest.mark.parametrize("change,garde", [({}, True), ({"verdict": "TIENT AVEC RÉSERVE"}, False), ({"comparaison": {"matchs": 20, "initial": 13, "autre": 13, "autre_seul": 3, "initial_seul": 3}}, False),
                                          ({"marche": "1N"}, False), ({"comparaison": None}, False)])
def test_ameliorer_exige_des_statistiques_comparables(change, garde):
    q = {**MIEUX, **change}
    assert bool(A.meilleur_marche({"pari": INITIAL, "remplacements": [q]}, BILANS, [], CATALOGUE)) is garde
    assert not A.meilleur_marche({"pari": INITIAL, "remplacements": [q]}, {**BILANS, "12": {"paris": 40, "reussis": 32, "taux": 0.8}}, [], CATALOGUE)
    H = [("2026-01-01", 3, 2), ("2025-01-01", 2, 2), ("2024-01-01", 4, 1), ("2023-01-01", 3, 1)]
    assert not A.meilleur_marche({"pari": INITIAL, "remplacements": [q]}, BILANS, H, CATALOGUE)


def test_comparaison_sur_les_memes_matchs():
    m = {"derniers_matchs": {"dom": [{"marques": 1, "encaisses": 1}, {"marques": 4, "encaisses": 1}], "ext": [{"marques": 0, "encaisses": 2}]}}
    assert A.comparer(m, "12", "total_moins_3.5", CATALOGUE) == {"matchs": 3, "initial": 2, "autre": 2, "autre_seul": 1, "initial_seul": 1}


def test_confrontations_lues_et_orientees():
    x = {"domicile": "Bradford", "exterieur": "Stockport"}
    t = ("2026-02-17 — League One — Bradford City 1–0 Stockport County\n19/08/2025 | Stockport County 1–2 Bradford City\n10/12/2024 | Domicile : Stockport | Score : 2-3.\n"
         "2027-01-01 Bradford 5-0 Stockport\nBradford mène 4 victoires à 2\n2023-08-15 Autre 3-3 Equipe")
    H = A.scores_confrontations(t, x, "2026-12-26T15:00:00Z")
    assert H == [("2026-02-17", 1, 0), ("2025-08-19", 2, 1), ("2024-12-10", 3, 2)]
    assert A.point_confrontations(H, "1", CATALOGUE)["avis"] == "NEUTRE"                           # moins de 4 : rien à conclure
    Q = H + [("2023-01-01", 0, 1)]
    assert (A.point_confrontations(Q, "1", CATALOGUE)["avis"], A.point_confrontations(Q, "2", CATALOGUE)["avis"], A.point_confrontations([], "1", CATALOGUE)["avis"]) == ("SOUTIENT", "CONTREDIT", "INTROUVABLE")


def test_seuls_les_absents_verifies_comptent():
    j = lambda **k: {"joueur": "Jean Dupont", "statut": "TITULAIRE", "confirmation": "CONFIRMÉE", "stats": "9 buts", "impact_pari": "DÉFAVORABLE", "verifie": True, **k}
    assert A.point_absences([j()])["avis"] == "CONTREDIT" and A.point_absences([j(impact_pari="FAVORABLE")])["avis"] == "SOUTIENT" and A.point_absences([j(), j(impact_pari="FAVORABLE")])["avis"] == "NEUTRE"
    for k in ({"verifie": False}, {"confirmation": "INCERTAINE"}, {"statut": "REMPLAÇANT"}, {"stats": "non trouvé"}):
        assert A.point_absences([j(**k)])["avis"] == "NEUTRE"
    assert A.noms_verifies(["Jean Dupont", "Ánton Müller", "Luc Martin"], {"u": "Injured: DUPONT, Muller; Martinez back"}) == {"Jean Dupont", "Ánton Müller"}


def test_une_frequence_n_est_pas_une_garantie():
    assert len(A.promesses("Le pari a 80 % de chances de passer. C'est un pari sans risque ; victoire garantie.")) == 3
    assert A.promesses("Estimation plausible, sans garantie ; aucune garantie. Passé 8 fois sur 10, soit 80 % (fréquence passée, pas une probabilité garantie). La cote contient 70 %. Rien n'est non garanti.") == []


def test_preuves_reutilisees_seulement_sur_les_memes_donnees():
    d, e = "Dossier ARCHETYPE, données du 25\nPRONOSTIC", "Absents : x. https://club.com/news"
    x = {**LISTE[0], "dossier": d, "ancien": {"dossier": d, "origines": {"enquete": e}, "pari": LISTE[0]["pari"]}}
    assert P.preuves(x) == e and "Absents : x." in P.construire_prompt_preuves([x], {1: e})
    for faux in ({"dossier": "Dossier ARCHETYPE, données du 26"}, {"pari": {**LISTE[0]["pari"], "cote": 1.5}}, {"ancien": None}, {"ancien": {**x["ancien"], "origines": {"enquete": "sans source"}}}):
        assert P.preuves({**x, **faux}) is None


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
    f = lambda i, d, a, b, t="2026-12-25T14:00:00": {"match_id": i, "coup_d_envoi_utc": "2026-12-25T15:00:00Z", "analyse_le": t, "decision": d, "methode": 11, "statut": "COMPLET", "score": [1, 0], "pari": {"marche": "12", "cote": 1.3, "resultat": a},
                                "pronostic": {"marche": "1", "cote": 1.5, "resultat": b} if b else None, "avis_gemini": {"decision": "REFUSER", "pronostic": None}}
    F, c = [f("1", "CONFIRMER", "WIN", "WIN"), f("2", "AMÉLIORER", "LOSS", "WIN"), f("3", "REFUSER", "LOSS", None), f("6", "REFUSER", "WIN", None), {**f("4", "CONFIRMER", "WIN", "WIN"), "statut": "INCOMPLET"},
            f("5", "CONFIRMER", "WIN", "WIN", "2026-12-25T15:30:00"), {**f("7", "CONFIRMER", "WIN", "WIN"), "methode": 10}], tmp_path / "b.jsonl"          # 5 : analysé après le coup d'envoi, jamais compté
    for _ in (1, 2):
        b = A.bilan(c, F, 11)
        assert b["total"] == {"matchs": 4, "initiaux_gagnes": 2, "finaux": 2, "finaux_gagnes": 2} and b["refus"] == {"justifies": 1, "a_tort": 1} and b["gemini_seul"]["finaux"] == 0 and b["avant_regle_stable"]["matchs"] == 1
    assert len(c.read_text().splitlines()) == 5


def test_archive_complete_en_ajout_seulement(tmp_path):
    import gzip
    for k in (1, 2):
        A.archiver(tmp_path, {"n": k, "statut": "INCOMPLET"}, "2026-12-25")
    assert [json.loads(l)["n"] for l in gzip.open(tmp_path / "2026-12-25.jsonl.gz", "rt")] == [1, 2]


def test_la_cote_seule_ne_suffit_pas_a_refuser():
    v = P.construire_prompt_code([{**LISTE[0], "archetype": {}}])
    assert "ne suffit jamais, seule, à refuser" in v and "ne l'appelle jamais chance" in v and "pas un deuxième moteur" in v and "n'est pas une preuve" in v


def test_mots_voisins_et_case_oubliee_acceptes():
    a = A.lire_audit("AUDIT | ABSENCES | INDÉTERMINÉ | rien\nAUDIT | COTE | DÉFAVORABLE | 80 %\nAUDIT | STATISTIQUES | PEUT-ÊTRE | x")
    assert [(p["point"], p["avis"]) for p in a] == [("ABSENCES", "INTROUVABLE"), ("COTE", "CONTREDIT")]
    court = P.absences(LISTE[0], "ABSENT | A | Jean Dupont | ailier | 3 buts | TITULAIRE | CONFIRMÉE | Luc Martin | NEUTRE | peu\nBilan des absences : NEUTRE, rien.", None, None)
    assert court["joueurs"][0]["impact_pari"] == "NEUTRE" and court["joueurs"][0]["impact_match"] is None and court["joueurs"][0]["pourquoi"] == "peu"


@pytest.mark.parametrize("autre,initial,attendu", [((263, 352), (30, 49), True), ((202, 278), (30, 49), True), ((95, 100), (263, 352), True), ((26, 30), (263, 352), False), ((8, 9), (263, 352), False), ((13, 18), (263, 352), False), ((78, 106), (263, 352), False), ((2, 2), (30, 49), False), ((0, 0), (30, 49), False)])
def test_petit_echantillon_ne_prouve_rien(autre, initial, attendu):
    f = lambda t: {"reussis": t[0], "paris": t[1], "taux": t[0] / t[1] if t[1] else 0}
    assert A.nettement_meilleur(f(autre), f(initial)) is attendu


def test_bilan_des_marches_sur_pronostics_geles(tmp_path):
    import gzip
    V, T = tmp_path / "gel", tmp_path / "scores"
    V.mkdir(), T.mkdir()
    l = lambda i, gel, marche, sel="categories": json.dumps({"match_id": i, "selection": sel, "gele_le": gel, "coup_d_envoi_utc": "2026-12-25T15:00:00Z", "paris": [{"marche": marche}]})
    (V / "journal_selections.jsonl").write_text("\n".join([l("a", "2026-12-24", "1"), l("a", "2026-12-25T01", "12"), l("a", "2026-12-25T16", "2"), l("b", "2026-12-24", "12"), l("b", "2026-12-24", "1", "regles"), l("c", "2026-12-24", "12")]))
    with gzip.open(T / "2026-12-25.json.gz", "wt") as j:
        json.dump({"a": {"score": {"buts_dom": 1, "buts_ext": 0}}, "b": {"score": {"buts_dom": 1, "buts_ext": 1}}, "c": {"score": None}}, j)
    assert A.bilans_marches(V / "journal_selections.jsonl", T, CATALOGUE) == {"12": {"reussis": 1, "paris": 2, "taux": 0.5}}


def test_relecture_reproduit_la_decision_sans_gemini():
    from renseignements import gemini_relecture as L
    x = {**LISTE[0], "remplacements": [MIEUX]}
    f = P.juger(x, lu("M1 | REFUSER | AUCUN | FAIBLE | x"), [], ENQUETE, CATALOGUE, {}, BILANS)
    assert L.relire(f, x, BILANS, CATALOGUE)["decision"] == f["decision"] == "CONFIRMER"
    f["audit"] = pts(K, K, K)
    assert (L.relire(f, x, BILANS, CATALOGUE)["decision"], L.relire(f, x, {}, CATALOGUE)["decision"]) == ("AMÉLIORER", "REFUSER")
    assert L.relire({**f, "methode": 10}, x, BILANS, CATALOGUE)["decision"] == "CONFIRMER"


def test_un_refus_doit_etre_confirme_par_une_deuxieme_lecture():
    d, e = "Dossier ARCHETYPE, données du 25", "Absents : x. https://club.com/news"
    f = {"match_id": "1", "statut": "COMPLET", "decision": "REFUSER", "pronostic": None, "pari": LISTE[0]["pari"], "dossier": d, "origines": {"enquete": e}, "essais": 1, "audit": []}
    oui, non = [{**f, "essais": 2}], [{**f, "decision": "CONFIRMER", "pronostic": f["pari"]}]
    assert P.confirmer([f], [LISTE[0]], lambda L: oui)[0]["decision"] == "REFUSER"
    g = P.confirmer([f], [LISTE[0]], lambda L: non)[0]
    assert (g["decision"], g["pronostic"], g["deuxieme_lecture"]["premiere"]) == ("CONFIRMER", f["pari"], "REFUSER")
    assert P.confirmer([f], [LISTE[0]], lambda L: [{**f, "statut": "INCOMPLET"}])[0]["decision"] == "REFUSER"
    P.confirmer(non, [LISTE[0]], lambda L: pytest.fail("un pronostic confirmé n'est jamais relu"))


def test_classement_faux_bloque_mais_classement_absent_est_une_reserve():
    x, l = {**LISTE[0], "classement": {"dom": [1, 37, 19], "ext": [18, 21, 20]}}, "M1 | CONFIRMER | A | MOYENNE | ok"
    c = lambda t: P.juger(x, lu(l, DETAIL.replace("Audit du pronostic initial", t + "\nForme : bonne.\nAudit du pronostic initial")), [], ENQUETE, CATALOGUE, {}, {})
    assert c("Classement : A 1er avec 37 points, B 18e avec 21 points")["statut"] == "COMPLET"
    assert c("Classement : A 3e avec 33 points, B 17e avec 16 points")["manques"] == ["classement non conforme"]
    assert (c("Classement : non vérifié")["statut"], c("Classement : non vérifié")["reserves"]) == ("COMPLET", ["classement non repris"])
