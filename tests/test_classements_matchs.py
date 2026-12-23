"""Classement et écart de points sur toutes les pages (classements_matchs.py, af-classement.js, 23/12/2026)."""
import glob
import os

import classements_matchs as C

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = {"égypte : première ligue": {"horodatage": "2026-12-23T01:43:46+00:00", "resultat": [
    {"equipe": "Pyramids", "pts": 33, "j": 11}, {"equipe": "Ahly", "pts": 26, "j": 11}, {"equipe": "El  Zamalek", "pts": 23, "j": 11}, {"equipe": "Smouha", "pts": None, "j": 11}]}}


def match(**k):
    return {"match_id": "m1", "competition": "Égypte :  Première Ligue", "domicile": "El Zamalek", "exterieur": "Pyramids", "coup_d_envoi_utc": "2026-12-23T18:00:00Z", **k}


def test_rang_points_et_matchs_lus_tels_quels():
    e = C.entree(match(), CACHE)
    assert e["dom"] == [3, 23, 11] and e["ext"] == [1, 33, 11] and e["n"] == 4 and e["au"] == "2026-12-23"
    assert C.entree(match(domicile="el zamalek"), CACHE)["dom"] == [3, 23, 11]          # casse et espaces seulement
    assert C.entree(match(domicile="Ahly"), CACHE)["dom"] == [2, 26, 11]


def test_rien_d_invente():
    assert C.entree(match(domicile="Zamalek"), CACHE) is None                            # nom approché refusé
    assert C.entree(match(domicile="Smouha"), CACHE) is None                             # points absents
    assert C.entree(match(competition="Égypte : Coupe"), CACHE) is None                  # pas de tableau
    assert C.entree(match(coup_d_envoi_utc="2026-12-23T01:00:00Z"), CACHE) is None       # classement relevé après le coup d'envoi
    double = {"x": {"horodatage": "2026-12-23T01:00:00+00:00", "resultat": CACHE["égypte : première ligue"]["resultat"][:1] * 2 + CACHE["égypte : première ligue"]["resultat"][2:3]}}
    assert C.entree(match(competition="X"), double) is None                              # deux lignes du même nom


def test_classement_gele_apres_le_coup_d_envoi_et_mis_a_jour_avant():
    d = C.construire([match()], CACHE, aujourdhui="2026-12-23")
    apres = {"égypte : première ligue": {"horodatage": "2026-12-24T01:00:00+00:00", "resultat": [{"equipe": "Pyramids", "pts": 36, "j": 12}, {"equipe": "El Zamalek", "pts": 23, "j": 12}]}}
    assert C.construire([match()], apres, d, "2026-12-24")["matchs"]["m1"]["ext"] == [1, 33, 11]
    avenir = match(coup_d_envoi_utc="2026-12-26T18:00:00Z")
    assert C.construire([avenir], apres, C.construire([avenir], CACHE, aujourdhui="2026-12-23"), "2026-12-24")["matchs"]["m1"]["ext"] == [1, 36, 12]
    assert C.construire([], {}, d, "2027-03-01")["matchs"] == {}


def test_toutes_les_pages_de_pronostics_affichent_le_classement():
    pages = [os.path.basename(p) for p in glob.glob(os.path.join(RACINE, "pronostics_*.html"))] + ["index.html", "selector.html", "tickets.html", "journal.html", "panier.html", "corners_cartons.html"]
    for p in pages:
        s = open(os.path.join(RACINE, p), encoding="utf-8").read()
        assert s.count('<script src="af-classement.js') == 1 and s.count('href="af-classement.css') == 1, p
