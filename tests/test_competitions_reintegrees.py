"""Coupes et deuxièmes divisions remises dans l'analyse (Patrick, 23/12/2026)."""
import os

import pytest

import competitions_reintegrees as R
import controle_saisons as cs
import precalcul as P
import stats_saison_en_cours as ss

PAGES = os.path.join(os.path.dirname(__file__), "fixtures", "pages_equipes")


@pytest.mark.parametrize("nom", ["Angleterre : FA Cup 3e Tour", "France : Coupe de France 32es de finale", "Espagne : Coupe du Roi 16ème de Finale",
    "Égypte :\n                        Coupe de la Ligue", "Afrique : Ligue des Champions CAF Groupe A", "Amérique du Sud : Coupe Libertadores Finale",
    "Italie : Super Coupe Finale", "Turquie : Coupe 5th Round", "Angleterre : Trophée EFL 2e Tour", "Europe : Ligue Europa Play-off"])
def test_coupes_analysees(nom):
    assert R.est_coupe(nom) and not P.est_match_a_masquer({"competition": nom})


@pytest.mark.parametrize("nom", ["Égypte : 2. Ligue", "Brésil : Série B", "Japon : J2 Ligue", "Chine : Ligue 1", "Tunisie : Ligue 2 Groupe B",
    "Algérie : Ligue 2 Est", "Danemark : 1ère Division", "Serbie : Prva Liga", "Grèce : Super Ligue 2 Groupe A", "Autriche : Ligue 2", "Etats-Unis : USL"])
def test_deuxiemes_divisions_analysees(nom):
    assert R.est_deuxieme_division(nom) and not P.est_match_a_masquer({"competition": nom})


@pytest.mark.parametrize("nom", ["Angleterre : Coupe Femmes FA", "Angleterre : Coupe de Premier Ligue U18", "Grèce : Super League Cup K19 Ronde Préliminaire",
    "Japon : Coupe de l'Impératrice 1er Tour", "Afrique : Coupe des Nations Qualification Groupe A", "Europe : Ligue des Nations de l'UEFA Ligue A Groupe 1",
    "Brésil : Série C", "Brésil : Série D Finales", "Etats-Unis : USL Ligue 1", "Japon : J3 Ligue", "Italie : Serie D Groupe A", "Turquie : 3. Ligue",
    "Angleterre : Ligue Nationale N/S Nord", "Monde : Matchs Amicaux", "Chine : 2. Ligue Ronde de Promotion", "Grèce : Super Ligue 2 K19 Groupe A"])
def test_toujours_hors_champ(nom):
    assert P.est_jeune_ou_reserve(nom) or P.est_match_a_masquer({"competition": nom})


@pytest.mark.parametrize("nom", ["Argentine : Copa de la Liga Profesional 2e Tour", "Etats-Unis : MLS MLS Cup - Finale", "Angleterre : League One",
    "Équateur : Première A Copa Sudamericana Play-off", "Europe : Ligue des Champions Phase de Ligue"])
def test_lecture_inchangee_pour_les_competitions_deja_suivies(nom):
    assert not R.historique_a_lire_en_championnat(nom) and not P.est_match_a_masquer({"competition": nom})


@pytest.mark.parametrize("page,equipe,coupe,attendu,nb", [("bradford.html", "bradford", "Angleterre : FA Cup 1er Tour", "Angleterre : League One", 7),
    ("cosenza.html", "cosenza", "Italie : Coppa Italia Série C 2e Tour", "Italie : Série C", 6),
    ("the_new_saints.html", "the new saints", "Pays de Galles : Coupe de Galles 3e Tour", "Pays de Galles : Cymru Premier", 10)])
def test_match_de_coupe_lit_le_championnat_sur_de_vraies_pages(monkeypatch, page, equipe, coupe, attendu, nb):
    with open(os.path.join(PAGES, page), encoding="utf-8") as f: html = f.read()
    monkeypatch.setattr(ss._loader, "fetch_html", lambda url: html)
    monkeypatch.setattr(ss, "_RESULTATS_CONNUS", {})
    r = ss.stats_saison_en_cours("https://x/equipe/a_1.html", equipe, coupe)
    direct = ss.stats_saison_en_cours("https://x/equipe/a_1.html", equipe, attendu)
    assert r["competition_lue"] == attendu and r["nb_matchs_saison_courante"] == nb
    assert "competition_lue" not in direct and {k: v for k, v in r.items() if k != "competition_lue"} == direct


def test_equipe_sans_championnat_refusee():
    assert R.choisit_championnat([("Monde : Matchs Amicaux", 6), ("Angleterre : FA Cup", 2), ("Europe : Ligue Europa", 5), ("France : Ligue 1", 0)]) is None


def test_controle_de_saison_compare_au_championnat_lu():
    entree = {"horodatage": "2026-12-23", "resultat": {"competition_lue": "Angleterre : League One", "matchs_domicile_bruts": [
        {"domicile": True, "buts_marques": 2, "buts_encaisses": 0}], "matchs_exterieur_bruts": []}}
    connu = lambda comp, g: {"date": "2026-12-01", "competition": comp, "domicile": True, "marques": g, "encaisses": 0, "adversaire": "z"}
    cle = "https://x/equipe/a_1.html||angleterre : fa cup 1er tour"
    slug = cs.slug_equipe("https://x/equipe/a_1.html")
    assert cs.controle_equipe(cle, entree, {slug: [connu("league one", 2), connu("fa cup 1er tour", 4)]})["statut"] == "COHERENTE"
    assert cs.controle_equipe(cle, entree, {slug: [connu("league one", 5)]})["statut"] == "INCOHERENTE"
