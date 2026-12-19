"""Collecte J+2 / J+3 : secours en HTTP simple quand le navigateur ne ramène rien (panne du 08/11/2026). Aucun accès réseau : tout est simulé."""
import datetime
import io

import pytest

import scraper
import scraper_semaine as S

JOUR = datetime.date(2026, 11, 14)
PAGE_OK = '<html><body><a href="/live-score/a-b_abc123.html">A - B</a></body></html>'


class _Page:
    def __init__(self, html, plante=False):
        self.html, self.plante = html, plante
    def goto(self, *a, **k):
        if self.plante:
            raise TimeoutError("page non chargée")
    def content(self):
        return self.html
    def title(self):
        return "Vérification"


@pytest.fixture
def lecture(monkeypatch):
    """parse_matches simulé : un match par lien /live-score/ ; fetch_html simulé et compté."""
    appels = {"http": 0, "html": PAGE_OK, "finale": None}
    monkeypatch.setattr(S, "parse_matches", lambda html, max_matchs=200, date_label=None: [{"match_id": f"m{i}", "date": date_label} for i in range(html.count("/live-score/"))])
    def faux_fetch(url, retries=3, delay=2):
        appels["http"] += 1
        return appels["html"], appels["finale"] or url
    monkeypatch.setattr(scraper, "fetch_html", faux_fetch)
    return appels


def test_navigateur_suffit_pas_de_http(lecture):
    matchs, chemin = S.scrape_jour(_Page(PAGE_OK), JOUR, journal=io.StringIO())
    assert chemin == "navigateur" and len(matchs) == 1 and lecture["http"] == 0


@pytest.mark.parametrize("page", [_Page("<html></html>"), _Page(PAGE_OK, plante=True), None])
def test_secours_http_dans_trois_cas(lecture, page):          # navigateur vide, navigateur en panne, pas de navigateur
    matchs, chemin = S.scrape_jour(page, JOUR, journal=io.StringIO())
    assert chemin == "http" and matchs == [{"match_id": "m0", "date": "2026-11-14"}] and lecture["http"] == 1


@pytest.mark.parametrize("finale", ["https://www.matchendirect.fr/", "https://www.matchendirect.fr/resultat-foot-11-11-2026/", "https://www.matchendirect.fr/resultat-foot-13-11-2026/"])
def test_redirection_vers_un_autre_jour_refusee(lecture, finale):   # jamais les matchs d'un autre jour sous la date demandée
    lecture["finale"] = finale
    with pytest.raises(RuntimeError):
        S.scrape_jour(_Page("<html></html>"), JOUR, journal=io.StringIO())


def test_jour_vraiment_sans_match(lecture):
    lecture["html"] = "<html></html>"
    assert S.scrape_jour(_Page("<html></html>"), JOUR, journal=io.StringIO()) == ([], "http")


def _m(mid, date_source, heure="07:00"):
    return {"match_id": mid, "date_source": date_source, "heure": heure,
            "date": scraper.convertit_date_cameroun(heure, date_source),
            "heure_cameroun": scraper.convertit_heure_cameroun(heure, date_source)}


def test_page_de_preuve_redate_le_match_de_nuit_du_dernier_jour():
    """Cas du 15/12/2026 : match du Japon vu sur J+3 (fin de page) et J+4 (tête) : date J+4, donc hors fenêtre J+3."""
    tous = [_m("japon", "2026-12-18"), _m("japon", "2026-12-19"), _m("soir", "2026-12-18", "20:00")]
    scraper.corrige_dates_minuit(tous)
    gardes, nb = S.retire_pages_de_preuve(tous, "2026-12-18")
    assert nb == 2 and [m["match_id"] for m in gardes] == ["soir"]


def test_sans_page_de_preuve_le_match_garde_la_date_de_la_veille():
    """Contrôle : sans la page J+4, le match reste daté J+3 (ancien défaut)."""
    tous = [_m("japon", "2026-12-18")]
    scraper.corrige_dates_minuit(tous)
    gardes, nb = S.retire_pages_de_preuve(tous, "2026-12-18")
    assert nb == 0 and gardes[0]["date"] == "2026-12-18"


def test_match_vraiment_du_dernier_jour_est_conserve():
    """Un match de J+3 vu sur J+3 seulement, de jour comme de soir, reste dans la fenêtre."""
    tous = [_m("normal", "2026-12-18", "15:00"), _m("soir", "2026-12-18", "23:30")]
    scraper.corrige_dates_minuit(tous)
    gardes, nb = S.retire_pages_de_preuve(tous, "2026-12-18")
    assert nb == 0 and {m["match_id"] for m in gardes} == {"normal", "soir"}


def test_match_du_jour_suivant_est_retire():
    tous = [_m("j4", "2026-12-19", "15:00")]
    gardes, nb = S.retire_pages_de_preuve(tous, "2026-12-18")
    assert nb == 1 and gardes == []
