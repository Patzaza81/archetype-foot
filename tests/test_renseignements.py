"""Collecteur de renseignements Gemini (docs/RENSEIGNEMENTS_GEMINI.md). Aucun appel réseau : Gemini et les pages
sources sont simulés."""
import datetime
import json

import pytest

from renseignements import bilan as B
from renseignements import collecte as C
from renseignements import faits as F
from renseignements import gemini as G
from renseignements import registre as R
from renseignements import verification as V

UTC = datetime.timezone.utc
MAINTENANT = datetime.datetime(2026, 12, 10, 18, 0, tzinfo=UTC)
CFG = {"modele": "gemini-2.5-flash", "plafond_requetes_jour": 3, "fuseau_du_quota": "America/Los_Angeles",
       "pause_entre_requetes_secondes": 0, "delai_page_source_secondes": 1, "taille_max_page_octets": 1000,
       "avant_match_fenetre_minutes": [60, 150], "page_verdict": "absent.json"}
SOURCES = [{"uri": "https://vertexaisearch.cloud.google.com/grounding-api-redirect/abc", "titre": "lequipe.fr"}]
PAGE = V.normaliser("AJ Auxerre : Gaëtan Perrin forfait contre Toulouse, blessé à la cuisse. "
                    "L'entraîneur a confirmé l'absence de son meneur de jeu.")


def match(i=1, coup="2026-12-11T19:45:00Z"):
    return {"match_id": f"m{i}", "domicile": "AJ Auxerre", "exterieur": "Toulouse", "competition": "France : Ligue 1",
            "date": "2026-12-11", "coup_d_envoi_utc": coup}


def fait(**k):
    f = {"equipe": "domicile", "joueur": "Gaëtan Perrin", "categorie": "blessure", "statut": "confirme",
         "detail": "Perrin est forfait.", "extrait": "Gaëtan Perrin forfait contre Toulouse, blessé à la cuisse",
         "source_url": "https://www.lequipe.fr/Football/article/perrin", "date_publication": "2026-12-10"}
    f.update(k)
    return f


def reponse(faits_=None, texte=None, sources=SOURCES):
    t = texte if texte is not None else "```json\n" + json.dumps({"faits": faits_ or []}) + "\n```"
    return G.Reponse(texte=t, sources=sources, recherches=["auxerre blessés"])


# --- lecture de la réponse -------------------------------------------------------------------------------------------

def test_lire_faits_bloc_json_et_champs_inconnus_retires():
    valides, ecartes, err = F.lire_faits(reponse([{**fait(), "impact": "attaque affaiblie", "probabilite": 0.3}]).texte)
    assert err is None and ecartes == [] and len(valides) == 1
    assert "impact" not in valides[0] and "probabilite" not in valides[0]   # jamais d'analyse transmise


def test_lire_faits_json_nu_accepte():
    valides, _, err = F.lire_faits('Voici : {"faits": []}')
    assert err is None and valides == []


@pytest.mark.parametrize("texte,erreur", [("rien trouvé", "aucun JSON dans la réponse"),
                                          ("```json\n{faits: [}\n```", "JSON invalide"),
                                          ('{"autre": 1}', "champ « faits » absent")])
def test_lire_faits_reponse_illisible(texte, erreur):
    assert F.lire_faits(texte) == ([], [], erreur)


@pytest.mark.parametrize("modif,raison", [({"equipe": "Auxerre"}, "équipe non précisée (domicile/exterieur)"),
                                          ({"categorie": "buts_mi_temps"}, "catégorie inconnue"),
                                          ({"statut": "introuvable"}, "statut inconnu"),
                                          ({"source_url": ""}, "source sans URL"),
                                          ({"joueur": None}, "joueur non nommé"),
                                          ({"date_publication": "hier"}, "date de publication illisible")])
def test_lire_faits_entrees_ecartees(modif, raison):
    valides, ecartes, err = F.lire_faits(reponse([fait(**modif)]).texte)
    assert err is None and valides == [] and ecartes[0]["raison"] == raison


def test_aucune_statistique_ni_cote_dans_les_categories():
    interdits = ("but", "mi_temps", "score", "carton", "h2h", "cote", "corner")
    assert not [c for c in F.CATEGORIES if any(i in c for i in interdits)]


# --- appel Gemini ----------------------------------------------------------------------------------------------------

class FausseSession:
    def __init__(self, code, donnees=None):
        self.code, self.donnees, self.appels = code, donnees, []

    def post(self, url, json=None, headers=None, timeout=None):
        self.appels.append({"url": url, "json": json, "headers": headers})
        s = self

        class Rep:
            status_code = s.code
            text = "erreur"

            def json(self_):
                return s.donnees
        return Rep()


def test_appel_gemini_lit_texte_et_ancrage_et_ignore_les_pensees():
    donnees = {"candidates": [{"content": {"parts": [{"text": "réflexion", "thought": True}, {"text": "{\"faits\": []}"}]},
                               "groundingMetadata": {"webSearchQueries": ["q"], "groundingChunks": [
                                   {"web": {"uri": "https://redirect/1", "title": "lequipe.fr"}}]}}]}
    s = FausseSession(200, donnees)
    r = G.appeler("p", "CLE", "gemini-2.5-flash", session=s)
    assert r.texte == '{"faits": []}' and r.sources == [{"uri": "https://redirect/1", "titre": "lequipe.fr"}]
    assert s.appels[0]["json"]["tools"] == [{"google_search": {}}]
    assert s.appels[0]["headers"]["x-goog-api-key"] == "CLE" and "CLE" not in s.appels[0]["url"]


def test_appel_gemini_429_leve_quota_epuise():
    with pytest.raises(G.QuotaEpuise):
        G.appeler("p", "CLE", "m", session=FausseSession(429))


def test_appel_gemini_sans_cle_ou_reponse_vide():
    with pytest.raises(G.ErreurGemini):
        G.appeler("p", "", "m", session=FausseSession(200, {}))
    with pytest.raises(G.ErreurGemini):
        G.appeler("p", "CLE", "m", session=FausseSession(200, {"candidates": []}))


# --- vérification ----------------------------------------------------------------------------------------------------

def lire(page=PAGE, url="https://www.lequipe.fr/Football/article/perrin", erreur=None):
    return lambda u: (page, url, erreur)


def test_verifie_si_page_ancree_equipe_joueur_et_extrait():
    v = V.verifier(fait(), match(), SOURCES, "2026-12-10T18:00:00Z", lire())
    assert v["resultat"] == "verifie" and v["preuves"]["extrait"] == "exact"


def test_domaine_hors_recherche_google_non_verifie():
    v = V.verifier(fait(source_url="https://blog-inconnu.example/perrin"), match(), SOURCES, "2026-12-10T18:00:00Z",
                   lire())
    assert v["resultat"] == "non_verifie" and "domaine absent des sources de la recherche Google" in v["raisons"]


def test_joueur_absent_de_la_page_non_verifie():
    v = V.verifier(fait(joueur="Lassine Sinayoko"), match(), SOURCES, "2026-12-10T18:00:00Z", lire())
    assert v["resultat"] == "non_verifie" and "joueur absent de la page" in v["raisons"]


def test_page_illisible_non_verifie():
    v = V.verifier(fait(), match(), SOURCES, "2026-12-10T18:00:00Z", lire(page=None, erreur="HTTP 403"))
    assert v["resultat"] == "non_verifie" and "HTTP 403" in v["raisons"]


def test_date_de_publication_future_non_verifie():
    v = V.verifier(fait(date_publication="2026-12-12"), match(), SOURCES, "2026-12-10T18:00:00Z", lire())
    assert "date de publication postérieure à la consultation" in v["raisons"]


def test_sans_extrait_un_mot_du_type_suffit_sinon_refus():
    assert V.verifier(fait(extrait=None), match(), SOURCES, "2026-12-10T18:00:00Z", lire())["resultat"] == "verifie"
    v = V.verifier(fait(extrait=None, categorie="suspension"), match(), SOURCES, "2026-12-10T18:00:00Z", lire())
    assert v["resultat"] == "non_verifie"


def test_composition_exige_huit_titulaires_sur_la_page():
    noms = ["Leon", "Perrin", "Sinayoko", "Mensah", "Joseph", "Akpa", "Danois", "Owusu", "Hein", "Diomande", "Sierro"]
    page = V.normaliser("Composition officielle AJ Auxerre : " + ", ".join(noms[:9]))
    f = fait(joueur=None, categorie="composition_officielle", joueurs=noms, extrait=None)
    assert V.verifier(f, match(), SOURCES, "2026-12-11T18:15:00Z", lire(page))["resultat"] == "verifie"
    page7 = V.normaliser("Composition officielle AJ Auxerre : " + ", ".join(noms[:7]))
    assert V.verifier(f, match(), SOURCES, "2026-12-11T18:15:00Z", lire(page7))["resultat"] == "non_verifie"


def test_domaine_ancre_sous_domaine():
    assert V.domaine_ancre("https://m.lequipe.fr/x", SOURCES)
    assert not V.domaine_ancre("https://lequipe.fr.faux.com/x", SOURCES)


# --- quota gratuit ---------------------------------------------------------------------------------------------------

def test_quota_remis_a_zero_au_jour_du_pacifique(tmp_path):
    q = R.Quota(2, "America/Los_Angeles", tmp_path)
    t = datetime.datetime(2026, 12, 10, 18, 0, tzinfo=UTC)       # 10/12, 10 h à Los Angeles
    q.compter(t)
    q.compter(t)
    assert q.restantes(t) == 0
    assert q.restantes(datetime.datetime(2026, 12, 11, 7, 0, tzinfo=UTC)) == 0     # encore le 10/12 à Los Angeles
    assert q.restantes(datetime.datetime(2026, 12, 11, 9, 0, tzinfo=UTC)) == 2     # 11/12 à Los Angeles


# --- collecte --------------------------------------------------------------------------------------------------------

def horloge(t=MAINTENANT):
    return lambda: t


def test_collecte_ecrit_collecte_et_faits_dans_le_registre(tmp_path):
    b = C.collecter([match()], "veille", CFG, lambda p: reponse([fait()]), horloge(), lire(), tmp_path)
    assert b["ok"] == 1 and b["faits"] == 1 and b["verifies"] == 1 and b["transmissibles"] == 1
    lignes = list(R.lire("2026-12-11", tmp_path))
    assert [l["type"] for l in lignes] == ["collecte", "fait"]
    f = lignes[1]
    assert f["nature"] == "information" and f["equipe"] == "AJ Auxerre" and f["consulte_le"] == "2026-12-10T18:00:00Z"
    assert f["coup_d_envoi_utc"] == "2026-12-11T19:45:00Z" and f["transmissible"] is True


def test_collecte_sans_fait_est_introuvable_et_pas_rejouee(tmp_path):
    appels = []
    rep = lambda p: appels.append(p) or reponse([])  # noqa: E731
    assert C.collecter([match()], "veille", CFG, rep, horloge(), lire(), tmp_path)["introuvable"] == 1
    assert C.collecter([match()], "veille", CFG, rep, horloge(), lire(), tmp_path)["deja_collectes"] == 1
    assert len(appels) == 1
    assert C.collecter([match()], "avant_match", CFG, rep, horloge(), lire(), tmp_path)["introuvable"] == 1


def test_quota_epuise_arrete_sans_nouvel_essai(tmp_path):
    appels = []

    def rep(p):
        appels.append(p)
        if len(appels) == 2:
            raise G.QuotaEpuise("HTTP 429")
        return reponse([])
    b = C.collecter([match(i) for i in range(5)], "veille", CFG, rep, horloge(), lire(), tmp_path)
    assert len(appels) == 2 and b["introuvable"] == 1 and b["quota"] == 4 and b["arret"] == "HTTP 429"
    # le même jour, plus aucun appel
    b2 = C.collecter([match(9)], "veille", CFG, rep, horloge(), lire(), tmp_path)
    assert len(appels) == 2 and b2["quota"] == 1


def test_plafond_quotidien_respecte(tmp_path):
    appels = []
    b = C.collecter([match(i) for i in range(5)], "veille", CFG, lambda p: appels.append(p) or reponse([]), horloge(),
                    lire(), tmp_path)
    assert len(appels) == 3 and b["quota"] == 2 and b["arret"] == "plafond quotidien atteint"


def test_erreur_gemini_passe_au_match_suivant(tmp_path):
    appels = []

    def rep(p):
        appels.append(p)
        if len(appels) == 1:
            raise G.ErreurGemini("HTTP 500")
        return reponse([])
    b = C.collecter([match(1), match(2)], "veille", CFG, rep, horloge(), lire(), tmp_path)
    assert b["erreur"] == 1 and b["introuvable"] == 1
    assert not R.deja_collecte("m1", "veille", "2026-12-11", tmp_path)       # réessayé au prochain passage


def test_match_commence_jamais_collecte(tmp_path):
    appels = []
    b = C.collecter([match(coup="2026-12-10T17:00:00Z")], "veille", CFG, lambda p: appels.append(p), horloge(),
                    lire(), tmp_path)
    assert b["commences"] == 1 and appels == []


def test_anti_fuite_consultation_apres_coup_d_envoi_non_transmissible(tmp_path):
    temps = iter([MAINTENANT, datetime.datetime(2026, 12, 11, 20, 0, tzinfo=UTC)])
    b = C.collecter([match()], "veille", CFG, lambda p: reponse([fait()]), lambda: next(temps), lire(), tmp_path)
    assert b["verifies"] == 1 and b["transmissibles"] == 0


def test_reponse_illisible_gardee_pour_controle(tmp_path):
    b = C.collecter([match()], "veille", CFG, lambda p: reponse(texte="désolé"), horloge(), lire(), tmp_path)
    assert b["reponse_illisible"] == 1
    assert next(R.lire("2026-12-11", tmp_path))["texte"] == "désolé"


# --- sélection des matchs --------------------------------------------------------------------------------------------

def page_verdict(tmp_path, matchs):
    f = tmp_path / "page_verif.json"
    f.write_text(json.dumps({"genere_le": "2026-12-10T11:57:44Z", "matchs": matchs}))
    return {**CFG, "page_verdict": str(f)}


def mv(mid, ce, paris=True, categories=False, statut="a_venir"):
    return {"match_id": mid, "date": ce[:10], "coup_d_envoi_utc": ce, "statut": statut, "domicile": "A",
            "exterieur": "B", "competition": "France :\n   Ligue 1",
            "paris": {"buts": [{"marche": "total_plus_1.5"}] if paris else [], "victoire": []},
            "categories": {"paris": [{"marche": "dom_plus_0.5"}]} if categories else {"paris": []}}


def test_selection_veille_categories_seul_par_defaut(tmp_path):
    cfg = page_verdict(tmp_path, [
        mv("verdict_tot", "2026-12-11T12:00:00Z"),
        mv("categorie_tard", "2026-12-11T19:45:00Z", categories=True),
        mv("verdict_tot", "2026-12-11T12:00:00Z"),                          # doublon
        mv("sans_pari", "2026-12-11T15:00:00Z", paris=False),
        mv("apres_demain", "2026-12-12T15:00:00Z", categories=True),
        mv("termine", "2026-12-11T15:00:00Z", statut="termine"),
        {**mv("sans_heure", "2026-12-11T15:00:00Z"), "coup_d_envoi_utc": None}])
    sel = C.selection_veille(cfg, MAINTENANT)                    # par défaut : onglet Catégories seul (11/12/2026)
    assert [m["match_id"] for m in sel] == ["categorie_tard"]
    assert sel[0]["onglets"] == ["verdict", "categories"] and sel[0]["competition"] == "France : Ligue 1"
    large = C.selection_veille({**cfg, "onglets_suivis": ["verdict", "categories"]}, MAINTENANT)
    assert [m["match_id"] for m in large] == ["categorie_tard", "verdict_tot"]     # Catégories d'abord


def test_selection_avant_match_categories_dans_la_fenetre(tmp_path):
    cfg = page_verdict(tmp_path, [
        mv("dans", "2026-12-10T19:30:00Z", categories=True),
        mv("verdict_seul", "2026-12-10T19:30:00Z"),
        mv("trop_tot", "2026-12-10T18:30:00Z", categories=True),
        mv("trop_tard", "2026-12-10T21:00:00Z", categories=True)])
    assert [m["match_id"] for m in C.selection_avant_match(cfg, MAINTENANT)] == ["dans"]


def test_matchs_de_la_page_des_moteurs_suivis(tmp_path):
    """Patrick, 20/12/2026 : les absents sont vérifiés pour chaque pronostic de la page Pronostics des moteurs."""
    cfg = page_verdict(tmp_path, [
        mv("moteur_sans_verdict", "2026-12-10T19:30:00Z", paris=False),     # sur la page des moteurs seulement
        mv("moteur_et_verdict", "2026-12-10T19:30:00Z"),
        mv("verdict_seul", "2026-12-10T19:30:00Z"),
        mv("moteur_trop_tot", "2026-12-10T18:30:00Z")])
    f = tmp_path / "moteurs.json"
    f.write_text(json.dumps({"a_venir": [{"match_id": k} for k in ("moteur_sans_verdict", "moteur_et_verdict", "moteur_trop_tot")]}))
    cfg = {**cfg, "page_moteurs": str(f), "onglets_suivis": ["categories", "moteurs"]}
    assert [m["match_id"] for m in C.selection_avant_match(cfg, MAINTENANT)] == ["moteur_et_verdict", "moteur_sans_verdict"]
    assert C.selection_avant_match({**cfg, "onglets_suivis": ["categories"]}, MAINTENANT) == []   # sans « moteurs » : rien de changé
    sel = {m["match_id"]: m["onglets"] for m in C.matchs_verdict(cfg, MAINTENANT)}
    assert sel["moteur_sans_verdict"] == ["moteurs"] and sel["moteur_et_verdict"] == ["verdict", "moteurs"] and "verdict_seul" not in [k for k, o in sel.items() if "moteurs" in o]


def test_page_verdict_absente_aucun_match():
    assert C.selection_veille(CFG, MAINTENANT) == [] and C.selection_avant_match(CFG, MAINTENANT) == []


def test_onglets_ecrits_dans_le_registre(tmp_path):
    m = {**match(), "onglets": ["verdict", "categories"]}
    C.collecter([m], "veille", CFG, lambda p: reponse([fait()]), horloge(), lire(), tmp_path)
    assert all(l["onglets"] == ["verdict", "categories"] for l in R.lire("2026-12-11", tmp_path))


def test_main_sans_cle_ne_collecte_rien(monkeypatch, tmp_path, capsys):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    cfg = page_verdict(tmp_path, [mv("x", "2099-01-01T19:45:00Z", categories=True)])
    sortie = tmp_path / "registre"
    monkeypatch.setattr(C, "charger_config", lambda: cfg)
    monkeypatch.setattr(R, "DOSSIER", sortie)
    assert C.main(["--passage", "veille", "--date", "2099-01-01"]) == 0
    out = capsys.readouterr().out
    assert "1 match(s)" in out and "GEMINI_API_KEY absente" in out
    assert not sortie.exists()


def refus(quota_id, delai="30s", valeur="10"):
    return json.dumps({"error": {"code": 429, "status": "RESOURCE_EXHAUSTED", "details": [
        {"@type": "type.googleapis.com/google.rpc.QuotaFailure",
         "violations": [{"quotaId": quota_id, "quotaValue": valeur}]},
        {"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": delai}]}})


def test_lire_refus_quota_minute_jour_inconnu():
    e = G.lire_refus_quota(refus("GenerateRequestsPerMinutePerProjectPerModel-FreeTier", "37s"))
    assert e.par_minute and e.attente == 37.0 and e.limite == "10"
    e = G.lire_refus_quota(refus("GenerateRequestsPerDayPerProjectPerModel-FreeTier", "3600s", "250"))
    assert not e.par_minute and e.limite == "250" and "par jour" in str(e)
    assert not G.lire_refus_quota("pas du json").par_minute            # dans le doute : quota du jour, on s'arrête


def test_quota_minute_attend_et_reessaie_une_fois(tmp_path):
    appels, pauses = [], []

    def rep(p):
        appels.append(p)
        if len(appels) == 1:
            raise G.QuotaEpuise("minute", par_minute=True, attente=30)
        return reponse([])
    b = C.collecter([match(1), match(2)], "veille", {**CFG, "plafond_requetes_jour": 10}, rep, horloge(), lire(),
                    tmp_path, pause=pauses.append)
    assert len(appels) == 3 and pauses[0] == 31 and b["introuvable"] == 2 and b["arret"] is None


def test_second_refus_minute_arrete(tmp_path):
    appels = []

    def rep(p):
        appels.append(p)
        raise G.QuotaEpuise("minute", par_minute=True, attente=30)
    b = C.collecter([match(1), match(2)], "veille", {**CFG, "plafond_requetes_jour": 10}, rep, horloge(), lire(),
                    tmp_path, pause=lambda s: None)
    assert len(appels) == 2 and b["quota"] == 2 and b["arret"] == "minute"


def test_quota_jour_arrete_et_garde_la_limite_google(tmp_path):
    appels = []

    def rep(p):
        appels.append(p)
        raise G.QuotaEpuise("jour", par_minute=False, attente=3600, limite="250")
    b = C.collecter([match(1), match(2)], "veille", CFG, rep, horloge(), lire(), tmp_path, pause=lambda s: None)
    assert len(appels) == 1 and b["quota"] == 2
    etat = json.loads((tmp_path / "quota.json").read_text())
    assert etat["limite_google"] == "250" and etat["quota_atteint"] is True


def test_attente_trop_longue_arrete(tmp_path):
    appels = []

    def rep(p):
        appels.append(p)
        raise G.QuotaEpuise("minute", par_minute=True, attente=900)
    C.collecter([match(1)], "veille", CFG, rep, horloge(), lire(), tmp_path, pause=lambda s: None)
    assert len(appels) == 1


# --- bilan -----------------------------------------------------------------------------------------------------------

def test_bilan_compte_faits_et_verifications(tmp_path):
    C.collecter([match(1)], "veille", CFG, lambda p: reponse([fait(), fait(joueur="Inconnu Total")]), horloge(), lire(),
                tmp_path)
    b = B.bilan(tmp_path)
    assert b["total"]["faits"] == 2 and b["total"]["verifies"] == 1 and b["taux_verification"] == 0.5
    assert b["raisons_de_non_verification"] == {"joueur absent de la page": 1}


# --- modèles accessibles à la clé ------------------------------------------------------------------------------------

class SessionModeles:
    def __init__(self, pages, code=200):
        self.pages, self.code, self.appels = list(pages), code, []

    def get(self, url, params=None, headers=None, timeout=None):
        self.appels.append({"params": params, "headers": headers})
        page, code = (self.pages.pop(0) if self.pages else {}), self.code

        class Rep:
            status_code = code
            text = "refus"

            def json(self_):
                return page
        return Rep()


def test_lister_modeles_garde_ceux_qui_generent_et_suit_les_pages():
    s = SessionModeles([
        {"models": [{"name": "models/gemini-4-hydrogen", "supportedGenerationMethods": ["generateContent"]},
                    {"name": "models/text-embedding", "supportedGenerationMethods": ["embedContent"]}],
         "nextPageToken": "p2"},
        {"models": [{"name": "models/gemini-2.5-flash", "supportedGenerationMethods": ["generateContent"]}]}])
    assert G.lister_modeles("CLE", session=s) == ["gemini-2.5-flash", "gemini-4-hydrogen"]
    assert s.appels[1]["params"]["pageToken"] == "p2" and s.appels[0]["headers"]["x-goog-api-key"] == "CLE"
    with pytest.raises(G.ErreurGemini):
        G.lister_modeles("CLE", session=SessionModeles([{}], code=403))


def test_modele_non_accessible_aucune_collecte(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("GEMINI_API_KEY", "CLE")
    cfg = page_verdict(tmp_path, [mv("x", "2099-01-01T19:45:00Z", categories=True)])
    sortie = tmp_path / "registre"
    monkeypatch.setattr(C, "charger_config", lambda: cfg)
    monkeypatch.setattr(R, "DOSSIER", sortie)
    monkeypatch.setattr(G, "lister_modeles", lambda cle: ["gemini-4-hydrogen"])
    monkeypatch.setattr(G, "appeler", lambda *a, **k: pytest.fail("aucun appel attendu"))
    assert C.main(["--passage", "veille", "--date", "2099-01-01"]) == 0
    out = capsys.readouterr().out
    assert "::error::" in out and "gemini-4-hydrogen" in out and not sortie.exists()
    assert C.main(["--passage", "modeles"]) == 0
    assert "NON accessible" in capsys.readouterr().out


# --- erreur de configuration (constat du 11/12/2026 : modèle retiré pour les nouveaux utilisateurs) ------------------

def test_http_404_est_une_erreur_de_configuration():
    with pytest.raises(G.ErreurConfiguration):
        G.appeler("p", "CLE", "gemini-2.5-flash", session=FausseSession(404))
    with pytest.raises(G.ErreurGemini) as e:
        G.appeler("p", "CLE", "m", session=FausseSession(500))
    assert not isinstance(e.value, G.ErreurConfiguration)


def test_erreur_de_configuration_arrete_le_passage(tmp_path):
    appels = []

    def rep(p):
        appels.append(p)
        raise G.ErreurConfiguration("HTTP 404 : model no longer available")
    b = C.collecter([match(i) for i in range(4)], "veille", {**CFG, "plafond_requetes_jour": 10}, rep, horloge(),
                    lire(), tmp_path)
    assert len(appels) == 1 and b["erreur"] == 1 and b["arrete"] == 3 and b["quota"] == 0
    assert b["nature_arret"] == "configuration"
    assert not R.deja_collecte("m2", "veille", "2026-12-11", tmp_path)     # réessayé une fois la config corrigée


# --- diagnostic du niveau gratuit ------------------------------------------------------------------------------------

def test_refus_429_garde_le_message_de_google():
    corps = json.dumps({"error": {"code": 429, "message": "Quota exceeded for metric: free_tier_requests, limit: 0",
                                  "status": "RESOURCE_EXHAUSTED"}})
    e = G.lire_refus_quota(corps)
    assert "limit: 0" in str(e) and not e.par_minute


def test_requete_sans_recherche_n_a_pas_d_outil():
    assert "tools" not in G.corps_requete("p", recherche=False)
    assert G.corps_requete("p")["tools"] == [{"google_search": {}}]


def test_diagnostic_essaie_sans_puis_avec_recherche(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("GEMINI_API_KEY", "CLE")
    monkeypatch.setattr(R, "DOSSIER", tmp_path)
    vus = []

    def appeler(recherche):
        vus.append(recherche)
        if recherche:
            raise G.QuotaEpuise("HTTP 429 : quota inconnu ; Google : limit: 0")
        return G.Reponse(texte="OK")
    assert C.diagnostic(CFG, appeler) == 0
    out = capsys.readouterr().out
    assert vus == [False, True] and "sans recherche Google : OK" in out and "AVEC recherche Google : REFUS" in out
    assert "limit: 0" in out and "CLE" not in out
    assert json.loads((tmp_path / "quota.json").read_text())["requetes"] == 2     # jamais le vrai data/renseignements
