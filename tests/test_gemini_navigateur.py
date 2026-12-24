import datetime as dt

from renseignements.gemini_navigateur import (
    construire_prompt,
    extraire_marches_categories,
    matchs_a_venir,
    rapport_complet,
    valider_rapport,
)


def futur(jours=1):
    return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=jours)).isoformat()


def marche(libelle="Moins de 3,5 buts", code="total_moins_3.5"):
    return {
        "marche": code,
        "libelle": libelle,
        "cote": 1.45,
        "taux": 0.82,
        "verdict": "TIENT",
        "categorie": {"taux_vu": 0.81, "seuil": 0.75},
    }


def match(match_id="m1", categories=True, kickoff=None):
    return {
        "match_id": match_id,
        "statut": "a_venir",
        "coup_d_envoi_utc": kickoff or futur(),
        "domicile": "Équipe A",
        "exterieur": "Équipe B",
        "competition": "Ligue test",
        **({"categories": {"paris": [marche()]}} if categories else {}),
    }


def reponse_valide():
    return (
        "Recherche documentaire complète avec faits datés et recoupement de sources. " * 12
        + "\nMARCHÉ : Moins de 3,5 buts\nVERDICT : CONFORTÉ\n"
        + "Source : https://example.com/article"
    )


def rapport_ok(match_id="m1"):
    return {
        "match_id": match_id,
        "statut": "OK",
        "reponse": reponse_valide(),
        "sources": [{"url": "https://example.com/article"}],
        "marches_categories": [{"libelle": "Moins de 3,5 buts"}],
        "validation": {"controles": {"generation_terminee": True}},
    }


def test_selectionne_uniquement_les_matchs_avec_marches_categories():
    data = {"matchs": [
        match("avec"),
        match("sans", categories=False),
        match("passe", kickoff=(dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1)).isoformat()),
        {**match("sans-heure"), "coup_d_envoi_utc": None},
    ]}
    assert [m["match_id"] for m in matchs_a_venir(data, 10)] == ["avec"]


def test_source_exacte_est_onglet_categories_pas_tous_les_paris():
    m = match()
    m["paris"] = {"buts": [marche("Marché hors Catégories")]}
    assert [p["libelle"] for p in extraire_marches_categories(m)] == ["Moins de 3,5 buts"]


def test_ne_rejoue_pas_les_matchs_deja_complets_et_ajoute_les_incomplets():
    data = {"matchs": [match("complet"), match("incomplet"), match("nouveau")]}
    incomplet = {"match_id": "incomplet", "statut": "INCOMPLET", "reponse": "partielle"}
    choisis = matchs_a_venir(data, 10, [rapport_ok("complet"), incomplet])
    assert [m["match_id"] for m in choisis] == ["nouveau", "incomplet"]


def test_ok_exige_une_source_et_un_verdict_par_marche():
    bon = rapport_ok()
    assert rapport_complet(bon)
    sans_source = {**bon, "sources": []}
    sans_verdict = {**bon, "reponse": "Recherche complète. " * 40}
    generation_active = {**bon, "validation": {"controles": {"generation_terminee": False}}}
    assert not valider_rapport(sans_source)["complete"]
    assert not valider_rapport(sans_verdict)["complete"]
    assert not valider_rapport(generation_active)["complete"]


def test_prompt_transmet_uniquement_les_marches_categories_et_demande_preuves():
    prompt = construire_prompt(match())
    assert "Google Search assistée par Gemini" in prompt
    assert "URL directe" in prompt
    assert "Moins de 3,5 buts" in prompt
    assert "Ne modifie ni ne recalibre aucun moteur" in prompt
