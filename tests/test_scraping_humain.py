import datetime as dt
from renseignements import scraping_humain as S


def test_parse_resultats_ddg():
    html = """
    <div class="result">
      <a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fwww.bbc.com%2Fsport%2Ffootball">BBC report</a>
      <a class="result__snippet">Team injury update</a>
    </div>"""
    r = S.analyser_resultats_recherche(html)
    assert len(r) == 1
    assert r[0]["url"] == "https://www.bbc.com/sport/football"


def test_extraire_page_et_date():
    html = """<html><head><title>Match report</title>
    <meta property="article:published_time" content="2026-12-23T10:00:00Z"></head>
    <body><nav>Navigation</nav><article><p>Arsenal injury update and team news.</p></article></body></html>"""
    p = S.extraire_page(html, "https://www.bbc.com/a")
    assert p["titre_page"] == "Match report"
    assert p["date_publication"] == "2026-12-23T10:00:00Z"
    assert "injury update" in p["texte"]
    assert "Navigation" not in p["texte"]


def test_sources_classees_sans_inventer():
    assert S.niveau_source("https://www.bbc.com/sport") == "presse_reconnue"
    assert S.niveau_source("https://www.uefa.com/football/") == "officielle"
    assert S.niveau_source("https://random-blog.example/post") == "a_recouper"


def test_categories_extraites_depuis_la_structure_reelle():
    m = {"categories": [{"marche": "total_moins_3.5", "libelle": "Moins de 3,5", "cote": 1.4}]}
    assert S._marches_categories(m)[0]["marche"] == "total_moins_3.5"


def test_selection_incrementale_et_matchs_a_venir_uniquement():
    page = {"matchs": [
        {"match_id": "a", "statut": "a_venir", "coup_d_envoi_utc": "2026-12-25T10:00:00Z"},
        {"match_id": "b", "statut": "termine", "coup_d_envoi_utc": "2026-12-23T10:00:00Z"},
        {"match_id": "c", "statut": "a_venir", "coup_d_envoi_utc": "2026-12-26T10:00:00Z"}]}
    ancien = {"matchs": [{"match_id": "a"}]}
    assert [x["match_id"] for x in S.construire(page, ancien, 5)] == ["c"]


def test_requete_recherche_inclut_match_et_competition():
    q = S._requete({"domicile": "A", "exterieur": "B", "competition": "Ligue 1"}, "absences")
    assert '"A"' in q and '"B"' in q and "Ligue 1" in q and "injury" in q


def test_preuve_doit_etre_publiee_avant_le_coup_d_envoi():
    consulte = "2026-12-24T12:00:00Z"
    kickoff = "2026-12-24T18:00:00Z"
    assert S._avant_coup_d_envoi("2026-12-23T22:00:00Z", kickoff, consulte)
    assert S._avant_coup_d_envoi("2026-12-23", kickoff, consulte)
    assert not S._avant_coup_d_envoi("2026-12-24", kickoff, consulte)
    assert not S._avant_coup_d_envoi("2026-12-25T08:00:00Z", kickoff, consulte)
    assert not S._avant_coup_d_envoi(None, kickoff, consulte)
