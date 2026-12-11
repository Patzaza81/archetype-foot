"""Sonde Transfermarkt (lecture seule) : aucun appel réseau, pages simulées."""
import datetime
import json

from renseignements import sonde_transfermarkt as S

RECHERCHE = """<html><body>
<a href="/schnellsuche/ergebnis/schnellsuche?query=x">recherche</a>
<a href="/udinese-calcio/startseite/verein/410">Udinese Calcio</a>
<a href="/udinese-calcio/startseite/verein/410">Udinese</a>
<a href="/udinese-calcio-primavera/startseite/verein/9999">Udinese U19</a>
<a href="/lorenzo-lucca/profil/spieler/123">Lucca</a>
</body></html>"""
ABSENCES = """<html><body><table class="items"><thead><tr><th>Player</th></tr></thead><tbody>
<tr class="odd"><td>Keinan Davis Centre-Forward</td><td>Hamstring injury</td><td>Nov 30, 2026</td><td>Dec 20, 2026</td></tr>
<tr class="even"><td>Jesper Karlström Defensive Midfield</td><td>Red card suspension</td><td>Dec 8, 2026</td><td>Dec 12, 2026</td></tr>
</tbody></table></body></html>"""


def test_clubs_de_la_recherche_ordre_sans_doublon_ni_joueur():
    assert [(c["slug"], c["id"]) for c in S.clubs_de_la_recherche(RECHERCHE)] == [
        ("udinese-calcio", "410"), ("udinese-calcio-primavera", "9999")]


def test_lignes_absences_texte_des_cellules():
    l = S.lignes_absences(ABSENCES)
    assert len(l) == 2 and l[0][1] == "Hamstring injury" and l[1][1] == "Red card suspension"


def test_matchs_categories_a_venir_une_competition_chacun(tmp_path):
    def m(mid, ce, compet, cat=True, statut="a_venir"):
        return {"match_id": mid, "coup_d_envoi_utc": ce, "statut": statut, "domicile": "A", "exterieur": "B",
                "competition": compet, "categories": {"paris": [{"marche": "x"}] if cat else []}}
    f = tmp_path / "page.json"
    f.write_text(json.dumps({"matchs": [
        m("passe", "2026-12-10T10:00:00Z", "L1"), m("a", "2026-12-11T19:00:00Z", "L1"),
        m("meme_compet", "2026-12-11T20:00:00Z", "L1"), m("sans_cat", "2026-12-11T19:30:00Z", "L2", cat=False),
        m("b", "2026-12-12T15:00:00Z", "L2"), m("c", "2026-12-12T16:00:00Z", "L3")]}))
    t = datetime.datetime(2026, 12, 11, 3, 0, tzinfo=datetime.timezone.utc)
    assert [x["match_id"] for x in S.matchs_categories(str(f), t, 2)] == ["a", "b"]


class Session:
    def __init__(self):
        self.urls = []

    def get(self, url, headers=None, timeout=None):
        self.urls.append(url)

        class R:
            status_code = 200
            text = RECHERCHE if "schnellsuche" in url else ABSENCES
        return R()


def test_sonder_ecrit_seulement_dans_la_sortie(tmp_path):
    s = Session()
    m = {"match_id": "x", "domicile": "Udinese", "exterieur": "Frosinone", "competition": "Serie A",
         "coup_d_envoi_utc": "2026-12-11T19:45:00Z"}
    r = S.sonder([m], tmp_path / "sortie", session=s, pause=lambda t: None)
    e = r["matchs"][0]["equipes"]["domicile"]
    assert e["club_retenu"]["id"] == "410" and len(e["lignes"]) == 2
    assert s.urls[1] == "https://www.transfermarkt.com/udinese-calcio/sperrenundverletzungen/verein/410"
    assert len(s.urls) == 4 and (tmp_path / "sortie" / "resume.json").exists()
    assert sorted(p.name for p in tmp_path.iterdir()) == ["sortie"]


def test_apercu_reconnait_un_controle_anti_robot():
    a = S.apercu(202, "<html><head><title>Human Verification</title></head><script>window.gokuProps={}</script></html>")
    assert a["http"] == 202 and a["titre"] == "Human Verification" and a["controle_anti_robot"] == ["gokuprops"]
    assert S.apercu(200, RECHERCHE)["controle_anti_robot"] == []
