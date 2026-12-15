"""Page Tickets : tickets de la note des pronostics d'Analyse Verdict (Patrick, 15/12/2026, tickets_note.py)."""
import json, os, re
import tickets_note as TN

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def cfg():
    return {"reussites": {k: {} for k in TN.CRITERES}, "reussite_moyenne": 0.6, "seuil": 0.0, "tailles": [2, 3], "meme_championnat_max": 2,
            "coriaces": {"marches": ["total_plus_1.5", "total_moins_3.5"], "exclure_si_seulement": {"total_moins_3.5": ["top20"]}, "tailles": [2, 3]}}


def p(mid, note, comp="A", ko="2026-12-20T18:00:00Z", cote=1.3, marche="total_moins_3.5", onglets=("categories",)):
    return {"match_id": mid, "note": note, "competition": comp, "coup_d_envoi_utc": ko, "cote": cote, "marche": marche, "jour": TN.jour_douala(ko),
            "onglets": list(onglets)}


def test_criteres_sans_cote():
    c = TN.criteres("total_moins_3.5", "TIENT", 0.82, 2.7, ["top20", "categories"])
    assert c == {"marche": "total_moins_3.5", "verdict": "TIENT", "taux": "80-90", "championnat": "2,5-3", "nb_onglets": "2", "onglets": "categories+top20"}
    assert TN.criteres("1N", "TIENT", None, None, ["a", "b", "c"])["onglets"] == "3 onglets ou plus"
    assert "cote" not in TN.criteres.__code__.co_varnames        # la cote n'entre pas dans la note


def test_note_moyenne_des_criteres_et_groupe_inconnu():
    c = cfg(); c["reussites"]["marche"] = {"total_moins_3.5": 0.9}
    x = TN.criteres("total_moins_3.5", "TIENT", 0.8, 2.0, ["categories"])
    assert abs(TN.note(x, c) - (0.9 + 5 * 0.6) / 6) < 1e-9


def test_tickets_un_pari_par_match_sans_match_commun_et_deux_du_meme_championnat_au_plus():
    P = [p("m1", .9, "A"), p("m1", .89, "A", marche="1N"), p("m2", .88, "A"), p("m3", .87, "A"), p("m4", .86, "B"), p("m5", .85, "C")]
    T = TN.tickets(P, 3)
    assert [[x["match_id"] for x in t] for t in T] == [["m1", "m2", "m4"]]      # m3 : troisième du championnat A, sauté ; reste m3, m5 : pas assez
    T2 = TN.tickets(P, 2)
    ids = [x["match_id"] for t in T2 for x in t]
    assert len(ids) == len(set(ids)) and all(len({x["match_id"] for x in t}) == 2 for t in T2)


def test_gel_avant_le_premier_match_seulement_une_fois_et_registre_intact(tmp_path):
    ch = str(tmp_path / "j.jsonl"); c = cfg()
    J = TN.jours([p("m1", .9), p("m2", .8, "B")], c, "2026-12-20T10:00:00Z")
    assert TN.geler(J, "2026-12-20T10:00:00Z", ch) == 1
    assert TN.geler(J, "2026-12-20T11:00:00Z", ch) == 0                         # rien n'a changé
    assert TN.geler(J, "2026-12-20T19:00:00Z", ch) == 0                         # premier match commencé : plus de gel
    assert TN.verifier_journal(ch) == []
    L = open(ch).read().replace('"cote": 1.3', '"cote": 1.9', 1); open(ch, "w").write(L)
    assert TN.verifier_journal(ch) == [0]


def test_bilan_reel(tmp_path, monkeypatch):
    import p1_page_donnees as PD
    ch = str(tmp_path / "j.jsonl"); c = cfg()
    J = TN.jours([p("m1", .9, cote=1.5), p("m2", .8, "B", cote=2.0)], c, "2026-12-20T10:00:00Z")
    TN.geler(J, "2026-12-20T10:00:00Z", ch)
    monkeypatch.setattr(PD, "scores", lambda *a, **k: {"m1": [1, 1], "m2": [0, 0]})     # deux moins de 3,5 gagnés
    b = TN.bilan(ch)
    assert b["pronostics"] == {"paris": 2, "gagnes": 2, "reussite": 1.0}
    assert b["tickets"]["2"] == {"tickets": 1, "gagnes": 1, "mise": 1, "retour": 3.0, "reussite": 1.0, "rendement": 2.0}


def test_reglages_figes_du_depot():
    c = TN.config()
    assert set(c["reussites"]) == set(TN.CRITERES) and 0.6 < c["seuil"] < 0.8 and c["tailles"] == [2, 3, 4, 5]
    assert c["part_gardee"] == 0.10 and c["appris_sur"]["paris"] > 1000


def test_page_tickets_n_affiche_plus_l_ancien_tirage():
    h = open(os.path.join(RACINE, "tickets.html"), encoding="utf-8").read()
    s = [re.sub(r"\?.*$", "", x) for x in re.findall(r'<script src="([^"]+)"', h)]
    assert "tickets_note.js" in s and "tickets.js" not in s and "tickets_analyse.js" not in s
    assert s.index("af-marche-affichage.js") < s.index("tickets_note.js")
    js = open(os.path.join(RACINE, "tickets_note.js"), encoding="utf-8").read()
    d = "da" + "ta/"      # le script de la page est lu, pas le dossier des données du jour
    assert 'fetch("' + d + 'tickets_note/page.json' in js and 'fetch("' + d + 'tickets.json' not in js
    wf = open(os.path.join(RACINE, ".github", "workflows", "calibration_parallele.yml"), encoding="utf-8").read()
    assert "python tickets_note.py page" in wf and d + "tickets_note" in wf


def test_ancien_systeme_de_tickets_supprime():
    # Patrick, 15/12/2026 : l'ancien tirage au hasard n'a rien prouvé, il est supprimé (code, données, page, validation BetPawa).
    for f in ("tickets.js", "tickets_analyse.js", "generateur_tickets.py", "suivi_tickets.py", "suivi_selection_generateur.py",
              "betpawa_validation.py", "betpawa-validation.html", ".github/workflows/betpawa-validation-tests.yml"):
        assert not os.path.exists(os.path.join(RACINE, f)), f
    assert "betpawa_validation" not in open(os.path.join(RACINE, "netlify.toml"), encoding="utf-8").read()


# ---------------------------------------------------------------- tickets des deux marchés coriaces (Patrick, 15/12/2026)
def test_coriace_plus15_et_moins35_sauf_moins35_du_seul_top20():
    c = cfg()
    assert TN.coriace(p("m", .5, marche="total_plus_1.5", onglets=["top20"]), c)
    assert TN.coriace(p("m", .5, marche="total_moins_3.5", onglets=["categories"]), c)
    assert TN.coriace(p("m", .5, marche="total_moins_3.5", onglets=["top20", "categories"]), c)
    assert not TN.coriace(p("m", .5, marche="total_moins_3.5", onglets=["top20"]), c)       # 63,6 % puis 59,6 % : écarté
    assert not TN.coriace(p("m", .9, marche="1N"), c)
    assert TN.coriaces([p("a", .1, marche="total_plus_1.5"), p("b", .9, marche="1N")], c) == [p("a", .1, marche="total_plus_1.5")]   # note sans effet


def test_un_ticket_des_2_meilleurs_et_un_des_3_meilleurs_par_jour():
    c = cfg()
    C = [p("m1", .9), p("m2", .8, "B"), p("m3", .7, "C"), p("m4", .6, "D"), p("m5", .5, "E"), p("m6", .4, "F")]
    J = TN.jours([], c, "2026-12-20T10:00:00Z", C)
    v = J["2026-12-20"]
    assert v["pronostics"] == [] and v["tickets"] == {"2": [], "3": []}
    T = v["coriaces"]["tickets"]
    assert [[x["match_id"] for x in t] for t in T["2"]] == [["m1", "m2"]]
    assert [[x["match_id"] for x in t] for t in T["3"]] == [["m1", "m2", "m3"]]
    assert "coriaces" not in TN.jours([p("m1", .9)], c, "2026-12-20T10:00:00Z")["2026-12-20"]


def test_coriaces_geles_et_bilan_a_part(tmp_path, monkeypatch):
    import p1_page_donnees as PD
    ch = str(tmp_path / "j.jsonl"); c = cfg()
    C = [p("m1", .9, cote=1.5, marche="total_plus_1.5"), p("m2", .8, "B", cote=1.2), p("m3", .7, "C", cote=1.4)]
    J = TN.jours([p("m9", .95, "Z")], c, "2026-12-20T10:00:00Z", C)
    assert TN.geler(J, "2026-12-20T10:00:00Z", ch) == 1 and TN.geler(J, "2026-12-20T11:00:00Z", ch) == 0
    assert TN.verifier_journal(ch) == [] and TN.lire_journal(ch)[0]["coriaces"]["tickets"]["3"][0][2]["match_id"] == "m3"
    monkeypatch.setattr(PD, "scores", lambda *a, **k: {"m1": [2, 1], "m2": [1, 0], "m3": [3, 2], "m9": [0, 0]})   # m3 : 5 buts, perdu
    b = TN.bilan(ch)["coriaces"]
    assert b["pronostics"] == {"paris": 3, "gagnes": 2, "reussite": round(2 / 3, 4)}
    assert b["tickets"]["2"]["gagnes"] == 1 and b["tickets"]["3"]["gagnes"] == 0
    assert TN.bilan(ch)["pronostics"]["paris"] == 1                                   # tickets de la note comptés à part


def test_reglages_coriaces_du_depot_et_page():
    c = TN.config()["coriaces"]
    assert c["marches"] == ["total_plus_1.5", "total_moins_3.5"] and c["tailles"] == [2, 3] and c["exclure_si_seulement"] == {"total_moins_3.5": ["top20"]}
    h = open(os.path.join(RACINE, "tickets.html"), encoding="utf-8").read()
    assert 'id="tn-coriaces"' in h and 'id="tn-bilan-coriaces"' in h
