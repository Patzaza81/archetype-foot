"""Confrontations directes affichées sur toutes les pages (confrontations.py, af-confrontations.js, 02/01/2027)."""
import datetime
import glob
import gzip
import json
import os

import confrontations as C

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES = os.path.join(RACINE, "tests", "fixtures", "pages_face_a_face")
MAINTENANT = datetime.datetime(2027, 1, 2, 9, tzinfo=datetime.timezone.utc)


def page(nom):
    with gzip.open(os.path.join(PAGES, nom + ".html.gz"), "rt", encoding="utf-8") as f: return f.read()


def match(**k):
    return {"match_id": "m1", "competition": "Italie : Serie A", "domicile": "Rome", "exterieur": "Frosinone", "date": "2027-01-02", "coup_d_envoi_utc": "2027-01-02T17:00:00Z",
            "url_match": "https://x/rome.html", **k}


def test_vraies_pages_lues_du_cote_de_l_equipe_qui_recoit():
    h = C.lire_page(page("rome-frosinone"), "Rome", "Frosinone", "2027-01-02")
    assert len(h) == 7 and h[0] == ["2024-02-18", 0, 3, 0] and h[1] == ["2023-10-01", 1, 2, 0] and all(x[2] > x[3] for x in h)
    w = C.lire_page(page("al-wasl-al-nasr-dubai"), "Al Wasl", "Al Nasr Dubai", "2027-01-02")
    assert len(w) == C.NB_MAX and w[:2] == [["2026-11-14", 1, 2, 0], ["2026-02-05", 0, 1, 1]]
    assert sum(x[2] > x[3] for x in w) == 9 and sum(x[2] == x[3] for x in w) == 1             # même bilan que le résumé du site


def test_jamais_une_rencontre_du_jour_ou_d_apres_ni_une_autre_equipe():
    assert C.lire_page(page("al-wasl-al-nasr-dubai"), "Al Wasl", "Al Nasr Dubai", "2026-11-14")[0][0] == "2026-02-05"
    assert C.lire_page(page("rome-frosinone"), "Rome", "Lazio", "2027-01-02") == []
    assert C.lire_page(page("rome-frosinone"), "Roma", "Frosinone", "2027-01-02") == []          # nom approché refusé


def test_page_pas_encore_preparee():
    assert C.lire_page(page("gouna-al-ahly"), "Gouna", "Al Ahly", "2027-01-02") is None
    assert C.lire_page("<h3>Confrontations entre les deux équipes</h3><h3>Autre</h3><table><tr><td>01.01.20</td><td>Rome 1 - 0 Frosinone</td></tr></table>", "Rome", "Frosinone", "2027-01-02") is None


def test_page_vide_a_la_premiere_visite_relue_aux_passages_suivants():
    visites = []
    def telecharger(url):
        visites.append(url); return page("gouna-al-ahly") if len(visites) < 3 else page("rome-frosinone")
    doc, bilan = C.construire([match()], None, MAINTENANT, telecharger, pause=0)
    assert len(visites) == 3 and visites[0].endswith("?p=face-a-face") and len(doc["matchs"]["m1"]["h"]) == 7 and bilan["avec_confrontations"] == 1


def test_un_vide_ou_une_erreur_n_est_jamais_une_lecture_reussie():
    vide, b = C.construire([match()], None, MAINTENANT, lambda u: page("gouna-al-ahly"), pause=0)
    assert vide["matchs"]["m1"]["h"] == [] and "lu" not in vide["matchs"]["m1"] and b["sans_tableau"] == 1
    assert len(C.construire([match()], vide, MAINTENANT, lambda u: page("rome-frosinone"), pause=0)[0]["matchs"]["m1"]["h"]) == 7      # redemandé
    def panne(u): raise RuntimeError("réseau")
    d, b = C.construire([match()], None, MAINTENANT, panne, pause=0)
    assert d["matchs"] == {} and b["erreurs"] == 1
    bon = C.construire([match()], None, MAINTENANT, lambda u: page("rome-frosinone"), pause=0)[0]
    plus_tard = MAINTENANT + datetime.timedelta(days=4)
    avenir = match(coup_d_envoi_utc="2027-01-09T17:00:00Z", date="2027-01-09")
    assert len(C.construire([avenir], bon, plus_tard, panne, pause=0)[0]["matchs"]["m1"]["h"]) == 7                                       # une panne n'efface rien


def test_un_match_joue_sans_tableau_n_est_pas_redemande_sans_fin():
    vide = lambda u: page("gouna-al-ahly")
    doc, joue, visites = None, MAINTENANT + datetime.timedelta(days=1), []
    for _ in range(5): doc, b = C.construire([match()], doc, joue, vide, pause=0); visites.append(b["demandes"])
    assert visites == [1, 1, 1, 0, 0]
    doc = None
    for _ in range(5): doc, b = C.construire([match()], doc, MAINTENANT, vide, pause=0); assert b["demandes"] == 1


def test_une_lecture_reussie_n_est_pas_refaite():
    bon = C.construire([match()], None, MAINTENANT, lambda u: page("rome-frosinone"), pause=0)[0]
    assert C.construire([match()], bon, MAINTENANT, lambda u: 1 / 0, pause=0)[1]["demandes"] == 0


def test_toutes_les_pages_de_pronostics_affichent_les_confrontations():
    pages = [os.path.basename(p) for p in glob.glob(os.path.join(RACINE, "pronostics_*.html"))] + ["index.html", "selector.html", "tickets.html", "journal.html", "panier.html", "corners_cartons.html"]
    for p in pages:
        with open(os.path.join(RACINE, p), encoding="utf-8") as f: s = f.read()
        assert s.count('<script src="af-confrontations.js') == 1 and s.count('href="af-confrontations.css') == 1, p
    for liste in ("atelier.json", os.path.join("..", "netlify.toml")):
        with open(os.path.join(RACINE, "netlify", liste), encoding="utf-8") as f: assert "/confrontations.json" in f.read()
    with open(os.path.join(RACINE, "netlify", "atelier.json"), encoding="utf-8") as f: assert {"af-confrontations.js", "af-confrontations.css"} <= set(json.load(f))


def test_site_public_recoit_les_confrontations_sans_modifier_la_fiche_d_origine():
    from distributeur import suivi as S
    with open(os.path.join(RACINE, "config", "distributeur.json"), encoding="utf-8") as f: P = json.load(f)
    verif = {"m1": {"equipes": {}, "derniers_matchs": {"dom": [], "h2h": []}}}
    l = {"match_id": "m1", "jour": "2027-01-02", "heure": "18:00", "coup_d_envoi_utc": "2027-01-02T17:00:00Z", "competition": "Italie : Serie A", "domicile": "Rome", "exterieur": "Frosinone",
         "marche": "1N", "cote": 1.3, "source": "Élites", "detail": {}, "lieu": {"dom": {"joues": 8, "passe": 6, "marques": 2.0, "encaisses": 1.0}, "ext": {"joues": 7, "passe": 5, "marques": 1.0, "encaisses": 2.0}}}
    f = S.fiche(l, None, P, {}, {}, {}, verif, {"m1": {"h": [["2024-02-18", 0, 3, 0]]}})
    assert f["equipes"]["derniers_matchs"]["h2h"] == [{"date": "2024-02-18", "domicile": False, "marques": 3, "encaisses": 0}] and verif["m1"]["derniers_matchs"]["h2h"] == []


def test_aucun_moteur_ne_lit_les_confrontations():
    for f in glob.glob(os.path.join(RACINE, "**", "*.py"), recursive=True):
        rel = os.path.relpath(f, RACINE)
        if rel in ("confrontations.py", os.path.join("distributeur", "suivi.py")) or rel.startswith("tests"): continue
        with open(f, encoding="utf-8", errors="replace") as h: assert "confrontations.json" not in h.read(), rel
