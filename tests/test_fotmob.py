"""Collecteur FotMob (renseignements/fotmob.py, renseignements/collecte_fotmob.py) : mode mesure, sans réseau."""
import datetime
import json

from renseignements import collecte_fotmob as CF
from renseignements import fotmob as FM
from renseignements import registre as R

UTC = datetime.timezone.utc


def _html(props):
    return ('<html><script id="__NEXT_DATA__" type="application/json" crossorigin="anonymous">'
            + json.dumps({"props": {"pageProps": props}}) + "</script></html>")


LIGUE = {"fixtures": {"allMatches": [
    {"id": "1", "pageUrl": "/matches/leeds-united-vs-liverpool/2f6tdb#1", "home": {"name": "Liverpool"},
     "away": {"name": "Leeds United"}, "status": {"utcTime": "2026-12-12T15:00:00Z", "cancelled": False}},
    {"id": "2", "pageUrl": "/matches/a-vs-b/x#2", "home": {"name": "Fulham"}, "away": {"name": "Brentford"},
     "status": {"utcTime": "2026-12-12T15:00:00Z"}},
    {"id": "3", "pageUrl": "/matches/c-vs-d/y#3", "home": {"name": "Everton"}, "away": {"name": "Chelsea"},
     "status": {"utcTime": "2026-12-12T17:30:00Z", "cancelled": True}},
]}}


def _page_match(mid="1", type_compo="predicted", termine=False, titulaires=("A", "B")):
    equipe = lambda nom, abs_: {"name": nom, "formation": "4-3-3", "coach": {"name": "Coach"},
                                "starters": [{"name": n} for n in titulaires], "unavailable": abs_}
    return {"general": {"matchId": mid, "leagueName": "Premier League", "matchTimeUTCDate": "2026-12-12T15:00:00.000Z",
                        "started": termine, "finished": termine,
                        "homeTeam": {"name": "Liverpool"}, "awayTeam": {"name": "Leeds United"}},
            "header": {"status": {"utcTime": "2026-12-12T15:00:00.000Z"}},
            "content": {"lineup": {"lineupType": type_compo, "source": "enetpulse",
                                   "homeTeam": equipe("Liverpool", [{"name": "Alexis Mac Allister", "unavailability": {
                                       "type": "suspension", "expectedReturn": "Mid December 2026",
                                       "expectedReturnDate": "2026-12-12T16:00:00Z"}}]),
                                   "awayTeam": equipe("Leeds United", [{"name": "Daniel James", "unavailability": {
                                       "injuryId": 42, "type": "injury", "expectedReturn": "Late December 2026"}}])}}}


MATCH = {"match_id": "m1", "domicile": "Liverpool FC", "exterieur": "Leeds", "competition": "Angleterre : Premier League",
         "date": "2026-12-12", "coup_d_envoi_utc": "2026-12-12T15:00:00Z", "onglets": ["categories"]}
CFG = {"ligues": {"Angleterre : Premier League": 47}, "pause_entre_pages_secondes": 0}


def test_lire_next_data_avec_attributs():
    assert FM.lire_next_data(_html({"x": 1})) == {"x": 1}
    assert FM.lire_next_data("<html></html>") is None
    assert FM.lire_next_data('<script id="__NEXT_DATA__">pas du json</script>') is None


def test_rencontres_ignore_les_matchs_annules():
    r = FM.rencontres(LIGUE)
    assert [x["id"] for x in r] == ["1", "2"]
    assert r[0]["domicile"] == "Liverpool" and r[0]["lien"].startswith("/matches/")


def test_ressemblance_des_noms():
    assert FM.ressemblance("Liverpool FC", "Liverpool") == 1.0
    assert FM.ressemblance("Leeds", "Leeds United") == 1.0
    assert FM.ressemblance("Manchester City", "Manchester United") < 0.75
    assert FM.ressemblance("FC", "Liverpool") == 0.0
    assert FM.ressemblance("Madura Utd.", "Madura United") == 1.0
    assert FM.ressemblance("Queens Park R.", "Queens Park Rangers") == 1.0
    assert FM.ressemblance("O. Petrolero", "Oriente Petrolero") == 1.0
    assert FM.ressemblance("Hanovre", "Hannover 96") == 1.0
    assert FM.ressemblance("R.", "Rangers") == 0.0          # une initiale seule ne suffit pas


def test_trouver_rencontre_exige_heure_et_deux_equipes():
    liste = FM.rencontres(LIGUE)
    r, res = FM.trouver_rencontre(MATCH, liste)
    assert res == "ok" and r["id"] == "1"
    # équipes inversées : refus
    _, res = FM.trouver_rencontre(dict(MATCH, domicile="Leeds", exterieur="Liverpool"), liste)
    assert res == "introuvable"
    # mauvaise heure : refus
    _, res = FM.trouver_rencontre(dict(MATCH, coup_d_envoi_utc="2026-12-13T15:00:00Z"), liste)
    assert res == "introuvable"


def test_trouver_rencontre_doublon_ambigu():
    double = {"fixtures": {"allMatches": LIGUE["fixtures"]["allMatches"][:1] + [
        dict(LIGUE["fixtures"]["allMatches"][0], id="9", pageUrl="/matches/z#9")]}}
    _, res = FM.trouver_rencontre(MATCH, FM.rencontres(double))
    assert res == "ambigu"


def test_lire_match():
    lu = FM.lire_match(_page_match())
    assert lu["type_composition"] == "predicted" and lu["fournisseur"] == "enetpulse"
    assert lu["equipes"]["domicile"]["absents"] == [{"joueur": "Alexis Mac Allister", "type": "suspension",
                                                     "retour_prevu": "Mid December 2026",
                                                     "retour_date": "2026-12-12T16:00:00Z"}]
    assert lu["equipes"]["exterieur"]["absents"][0]["type"] == "injury"
    assert lu["equipes"]["domicile"]["titulaires"] == ["A", "B"] and not lu["commence"]


def _lecteur(pages):
    vus = []

    def lire(chemin):
        vus.append(chemin)
        return pages.get(chemin, (None, "HTTP 404"))
    lire.vus = vus
    return lire


def test_collecter_ecrit_une_ligne_transmissible(tmp_path):
    lire = _lecteur({"/leagues/47/fixtures/x": (LIGUE, None),
                     "/matches/leeds-united-vs-liverpool/2f6tdb#1": (_page_match(), None)})
    t = lambda: datetime.datetime(2026, 12, 11, 18, 0, tzinfo=UTC)
    c = CF.collecter([MATCH], "veille", CFG, lire=lire, maintenant=t, dossier=tmp_path, dormir=lambda s: None)
    assert c == {"ok": 1}
    (l,) = list(R.lire("2026-12-12", tmp_path))
    assert l["resultat"] == "ok" and l["transmissible"] is True and l["fotmob_ligue"] == 47
    assert l["equipes"]["exterieur"]["absents"][0]["joueur"] == "Daniel James"
    # déjà fait : aucune nouvelle lecture
    CF.collecter([MATCH], "veille", CFG, lire=lire, maintenant=t, dossier=tmp_path, dormir=lambda s: None)
    assert len(lire.vus) == 2 and len(list(R.lire("2026-12-12", tmp_path))) == 1


def test_collecter_apres_coup_d_envoi_non_transmissible(tmp_path):
    lire = _lecteur({"/leagues/47/fixtures/x": (LIGUE, None),
                     "/matches/leeds-united-vs-liverpool/2f6tdb#1": (_page_match(), None)})
    t = lambda: datetime.datetime(2026, 12, 12, 15, 5, tzinfo=UTC)
    CF.collecter([MATCH], "avant_match", CFG, lire=lire, maintenant=t, dossier=tmp_path, dormir=lambda s: None)
    (l,) = list(R.lire("2026-12-12", tmp_path))
    assert l["transmissible"] is False


def test_collecter_ligue_inconnue_et_erreurs(tmp_path):
    lire = _lecteur({})
    t = lambda: datetime.datetime(2026, 12, 11, 18, 0, tzinfo=UTC)
    m2 = dict(MATCH, match_id="m2", competition="Inconnue")
    c = CF.collecter([MATCH, m2], "veille", CFG, lire=lire, maintenant=t, dossier=tmp_path, dormir=lambda s: None)
    assert c == {"erreur": 1, "ligue_inconnue": 1}
    assert lire.vus == ["/leagues/47/fixtures/x"]     # la ligue inconnue ne coûte aucune page


def test_collecter_page_qui_ne_correspond_pas(tmp_path):
    lire = _lecteur({"/leagues/47/fixtures/x": (LIGUE, None),
                     "/matches/leeds-united-vs-liverpool/2f6tdb#1": (_page_match(mid="999"), None)})
    t = lambda: datetime.datetime(2026, 12, 11, 18, 0, tzinfo=UTC)
    c = CF.collecter([MATCH], "veille", CFG, lire=lire, maintenant=t, dossier=tmp_path, dormir=lambda s: None)
    assert c == {"erreur": 1}


def test_controle_et_bilan(tmp_path):
    t = lambda: datetime.datetime(2026, 12, 11, 18, 0, tzinfo=UTC)
    lire = _lecteur({"/leagues/47/fixtures/x": (LIGUE, None),
                     "/matches/leeds-united-vs-liverpool/2f6tdb#1": (_page_match(titulaires=("A", "B")), None)})
    CF.collecter([MATCH], "veille", CFG, lire=lire, maintenant=t, dossier=tmp_path, dormir=lambda s: None)
    # le lendemain : composition officielle, un titulaire sur deux prévu correctement
    officielle = _page_match(type_compo="standard", termine=True, titulaires=("A", "C"))
    lire2 = _lecteur({"/matches/leeds-united-vs-liverpool/2f6tdb#1": (officielle, None)})
    t2 = lambda: datetime.datetime(2026, 12, 13, 8, 0, tzinfo=UTC)
    assert CF.controler("2026-12-12", CFG, lire=lire2, maintenant=t2, dossier=tmp_path, dormir=lambda s: None) == {"ok": 1}
    assert CF.a_controler("2026-12-12", tmp_path) == []
    b = CF.bilan(tmp_path)
    assert b["matchs_suivis"] == 1 and b["matchs_trouves_avant_coup_d_envoi"] == 1
    assert b["comparaison_a_la_composition_officielle"] == {"predicted": {
        "matchs": 1, "titulaires_prevus": 4, "titulaires_prevus_justes": 2, "taux_titulaires_justes": 0.5}}
    assert b["periode"] == ["2026-12-12", "2026-12-12"]


def test_controle_match_pas_termine(tmp_path):
    t = lambda: datetime.datetime(2026, 12, 11, 18, 0, tzinfo=UTC)
    lire = _lecteur({"/leagues/47/fixtures/x": (LIGUE, None),
                     "/matches/leeds-united-vs-liverpool/2f6tdb#1": (_page_match(), None)})
    CF.collecter([MATCH], "veille", CFG, lire=lire, maintenant=t, dossier=tmp_path, dormir=lambda s: None)
    c = CF.controler("2026-12-12", CFG, lire=lire, maintenant=t, dossier=tmp_path, dormir=lambda s: None)
    assert c == {"pas_termine": 1}
    assert len(CF.a_controler("2026-12-12", tmp_path)) == 1     # sera retenté


def test_config_reelle_coherente():
    cfg = CF.charger_config()
    assert cfg["onglets_suivis"] == ["categories", "moteurs"]           # + page Pronostics des moteurs (Patrick, 20/12/2026)
    assert cfg["page_moteurs"].split("/")[-2:] == ["moteurs", "pronostics.json"]
    assert all(isinstance(v, int) and v > 0 for v in cfg["ligues"].values())


def test_page_garde_la_derniere_lecture_avant_le_coup_d_envoi(tmp_path):
    lire = _lecteur({"/leagues/47/fixtures/x": (LIGUE, None),
                     "/matches/leeds-united-vs-liverpool/2f6tdb#1": (_page_match(titulaires=("A", "B")), None)})
    CF.collecter([MATCH], "veille", CFG, lire=lire, maintenant=lambda: datetime.datetime(2026, 12, 11, 18, 0, tzinfo=UTC),
                 dossier=tmp_path, dormir=lambda s: None)
    lire2 = _lecteur({"/leagues/47/fixtures/x": (LIGUE, None),
                      "/matches/leeds-united-vs-liverpool/2f6tdb#1": (_page_match(titulaires=("A", "C")), None)})
    CF.collecter([MATCH], "avant_match", CFG, lire=lire2,
                 maintenant=lambda: datetime.datetime(2026, 12, 12, 13, 30, tzinfo=UTC), dossier=tmp_path, dormir=lambda s: None)
    # lecture après le coup d'envoi : jamais affichée
    lire3 = _lecteur({"/leagues/47/fixtures/x": (LIGUE, None),
                      "/matches/leeds-united-vs-liverpool/2f6tdb#1": (_page_match(titulaires=("Z", "Y")), None)})
    CF.collecter([dict(MATCH)], "veille", CFG, lire=lire3,
                 maintenant=lambda: datetime.datetime(2026, 12, 12, 15, 10, tzinfo=UTC), dossier=tmp_path / "x", dormir=lambda s: None)
    for l in R.lire("2026-12-12", tmp_path / "x"):
        R.ajouter([dict(l, passage="avant_match", consulte_le="2026-12-12T15:10:00Z")], "2026-12-12", tmp_path)
    p = CF.page(tmp_path, maintenant=datetime.datetime(2026, 12, 12, 16, 0, tzinfo=UTC))
    m = p["matchs"]["m1"]
    assert m["passage"] == "avant_match" and m["equipes"]["domicile"]["titulaires"] == ["A", "C"]
    assert m["equipes"]["exterieur"]["absents"][0]["joueur"] == "Daniel James"
    assert json.loads((tmp_path / "page.json").read_text(encoding="utf-8")) == p
    # rien de neuf : le fichier n'est pas réécrit
    assert CF.page(tmp_path, maintenant=datetime.datetime(2026, 12, 12, 17, 0, tzinfo=UTC))["genere_le"] == p["genere_le"]
    # au-delà de JOURS_PAGE jours : le match sort de la page
    assert CF.page(tmp_path, maintenant=datetime.datetime(2026, 12, 20, 0, 0, tzinfo=UTC))["matchs"] == {}


def test_page_verdict_affiche_sans_toucher_aux_paris():
    import pathlib
    js = (pathlib.Path(__file__).resolve().parent.parent / "archetype_verif.js").read_text(encoding="utf-8")
    assert "renseignements/fotmob/page.json" in js and "blocRens(m)" in js and "resumeRens(m)" in js   # code de la page, pas data
    # le bloc FotMob n'entre dans aucun calcul de sélection
    for f in ("function calculerBestSelection", "function scoreBest", "function candidatBest"):      # Top 20 supprimé le 18/12/2026
        debut = js.index(f)
        corps = js[debut: js.index("\nfunction ", debut + 10)]
        assert "RENS" not in corps
