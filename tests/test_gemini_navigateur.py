import datetime as dt

from renseignements.gemini_navigateur import construire_prompt, matchs_a_venir


def test_filtre_uniquement_matchs_a_venir():
    futur = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=1)).isoformat()
    passe = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1)).isoformat()
    data = {"matchs": [
        {"match_id": "f", "statut": "a_venir", "coup_d_envoi_utc": futur},
        {"match_id": "p", "statut": "a_venir", "coup_d_envoi_utc": passe},
        {"match_id": "x", "statut": "termine", "coup_d_envoi_utc": futur},
    ]}
    assert [m["match_id"] for m in matchs_a_venir(data, 5)] == ["f"]


def test_prompt_exige_sources_et_ne_touche_pas_aux_moteurs():
    prompt = construire_prompt({
        "domicile": "Équipe A", "exterieur": "Équipe B",
        "competition": "Ligue test", "coup_d_envoi_utc": "2026-12-25T15:00:00Z",
        "categories": [{"libelle": "Moins de 3,5 buts", "cote": 1.45, "taux": 0.82, "verdict": "TIENT"}],
    })
    assert "Google Search assistée par Gemini" in prompt
    assert "lien source direct" in prompt
    assert "Moins de 3,5 buts" in prompt
    assert "Ne modifie ni ne recalibre aucun moteur" in prompt
