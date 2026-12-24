import datetime as dt
import json

from renseignements import analyse_contextuelle as A


def test_faits_verifies_seulement_avant_coup_denvoi(tmp_path):
    lignes = [
        {"type": "fait", "match_id": "m1", "transmissible": True,
         "verification": {"resultat": "verifie"}, "consulte_le": "2026-12-23T10:00:00Z",
         "equipe": "Club A", "categorie": "blessure", "source_url": "https://club.example/news"},
        {"type": "fait", "match_id": "m1", "transmissible": False,
         "verification": {"resultat": "non_verifie"}, "consulte_le": "2026-12-23T10:00:00Z"},
        {"type": "fait", "match_id": "m1", "transmissible": True,
         "verification": {"resultat": "verifie"}, "consulte_le": "2026-12-23T19:00:00Z"},
    ]
    (tmp_path / "2026-12-23.jsonl").write_text(
        "\n".join(json.dumps(x) for x in lignes), encoding="utf-8")
    faits = A.faits_verifies("m1", "2026-12-23", "2026-12-23T18:00:00Z", tmp_path)
    assert len(faits) == 1
    assert faits[0]["categorie"] == "blessure"


def test_construire_ne_modifie_pas_verdict_et_alternative_cote_min(tmp_path):
    page = {"matchs": [{
        "match_id": "m1", "date": "2026-12-24", "coup_d_envoi_utc": "2026-12-24T20:00:00Z",
        "domicile": "A", "exterieur": "B", "statut": "a_venir",
        "paris": {"buts": [
            {"marche": "total_plus_1.5", "libelle": "Plus de 1,5", "cote": 1.4, "taux": .8, "verdict": "TIENT"},
            {"marche": "total_moins_3.5", "libelle": "Moins de 3,5", "cote": 1.2, "taux": .9, "verdict": "TIENT"},
            {"marche": "1", "libelle": "Victoire domicile", "cote": 2.0, "taux": .5, "verdict": "NE TIENT PAS"},
        ]}, "categories": {"paris": []}
    }]}
    r = A.construire(page, {}, tmp_path, dt.datetime(2026, 12, 24, 10, tzinfo=dt.timezone.utc))
    m = r["matchs"][0]
    assert len(m["marches"]) == 3
    assert m["marches"][0]["statut"] == "RETENU_STATISTIQUEMENT"
    assert [x["marche"] for x in m["alternatives_disponibles"]] == ["total_plus_1.5"]
    assert r["moteurs_modifies"] is False


def test_aucun_fait_n_est_invente(tmp_path):
    r = A.construire({"matchs": [{"match_id": "x", "date": "2026-12-24",
                                  "coup_d_envoi_utc": "2026-12-24T20:00:00Z", "statut": "a_venir"}]}, {}, tmp_path,
                      dt.datetime(2026, 12, 24, 10, tzinfo=dt.timezone.utc))
    assert r["matchs"][0]["faits_verifies"] == []
    assert r["matchs"][0]["couverture_contextuelle"] == "AUCUN_FAIT_VERIFIE"


def test_rapport_ne_charge_pas_les_matchs_termines(tmp_path):
    page = {"matchs": [
        {"match_id": "futur", "date": "2026-12-25", "coup_d_envoi_utc": "2026-12-25T20:00:00Z",
         "statut": "a_venir"},
        {"match_id": "passe", "date": "2026-12-23", "coup_d_envoi_utc": "2026-12-23T20:00:00Z",
         "statut": "termine"},
    ]}
    r = A.construire(page, {}, tmp_path, dt.datetime(2026, 12, 24, 10, tzinfo=dt.timezone.utc))
    assert [m["match_id"] for m in r["matchs"]] == ["futur"]


def test_rapport_ne_charge_pas_les_matchs_termines(tmp_path):
    page = {"matchs": [
        {"match_id": "futur", "date": "2026-12-25", "coup_d_envoi_utc": "2026-12-25T20:00:00Z",
         "statut": "a_venir"},
        {"match_id": "passe", "date": "2026-12-23", "coup_d_envoi_utc": "2026-12-23T20:00:00Z",
         "statut": "termine"},
    ]}
    r = A.construire(page, {}, tmp_path, dt.datetime(2026, 12, 24, 10, tzinfo=dt.timezone.utc))
    assert [m["match_id"] for m in r["matchs"]] == ["futur"]


def test_categories_est_la_source_des_alternatives(tmp_path):
    page = {"matchs": [{
        "match_id": "mcat", "date": "2026-12-25", "coup_d_envoi_utc": "2026-12-25T20:00:00Z",
        "statut": "a_venir",
        "paris": {"buts": [
            {"marche": "total_plus_1.5", "libelle": "Plus de 1,5", "cote": 1.5, "taux": .8, "verdict": "TIENT"}
        ]},
        "categories": [
            {"marche": "dom_plus_0.5", "libelle": "Domicile marque", "cote": 1.25, "taux": .87, "verdict": "TIENT"}
        ]
    }]}
    r = A.construire(page, {}, tmp_path, dt.datetime(2026, 12, 24, 10, tzinfo=dt.timezone.utc))
    m = r["matchs"][0]
    assert len(m["marches"]) == 2
    assert [x["marche"] for x in m["alternatives_disponibles"]] == ["dom_plus_0.5"]
