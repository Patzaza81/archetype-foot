"""historique_pronostics.json rangé par mois (Patrick, 14/12/2026) : même liste relue, conversion sans perte, seuls les mois changés réécrits."""
import json
import os

import historique_mensuel as H
import run_pipeline as R

JOURS = [{"date": "2026-11-29", "matchs": [{"match_id": "a", "score": "1-0"}]},
         {"date": "2026-11-30", "matchs": [{"match_id": "b", "score": None}]},
         {"date": "2026-12-01", "matchs": [{"match_id": "c", "score": "2-2"}]}]


def test_conversion_sans_perte_et_ancien_retire(tmp_path):
    p = tmp_path / "historique_pronostics.json"
    p.write_text(json.dumps(JOURS), encoding="utf-8")
    assert H.lire(p) == JOURS                                             # l'ancien fichier unique reste lu tel quel
    assert H.ecrire(H.lire(p), p) == ["2026-11", "2026-12"]
    assert not p.exists() and H.lire(p) == JOURS
    assert json.loads((tmp_path / "historique_pronostics" / "2026-11.json").read_text(encoding="utf-8")) == JOURS[:2]


def test_seuls_les_mois_changes_sont_reecrits(tmp_path):
    p = tmp_path / "h.json"
    H.ecrire(JOURS, p)
    nov = tmp_path / "h" / "2026-11.json"
    avant = os.stat(nov).st_mtime_ns
    j = H.lire(p); j[2]["matchs"][0]["score"] = "3-2"
    assert H.ecrire(j, p) == ["2026-12"] and os.stat(nov).st_mtime_ns == avant
    assert H.ecrire(j, p) == []


def test_absent_ou_illisible(tmp_path):
    p = tmp_path / "rien.json"
    assert H.lire_ou(p, []) == [] and not H.existe(p)
    try:
        H.lire(p); assert False
    except FileNotFoundError:
        pass
    p.write_text("{pas du json", encoding="utf-8")
    assert H.lire_ou(p, "defaut") == "defaut"


def test_archivage_du_pipeline_range_par_mois(tmp_path):
    p = tmp_path / "historique_pronostics.json"
    p.write_text(json.dumps(JOURS), encoding="utf-8")
    assert R.ajoute_matchs_a_historique([{"date": "2027-01-02", "match_id": "d", "domicile": "X", "exterieur": "Y"}], fichier=str(p)) == 1
    assert sorted(os.listdir(tmp_path / "historique_pronostics")) == ["2026-11.json", "2026-12.json", "2027-01.json"]
    assert [j["date"] for j in H.lire(p)] == ["2026-11-29", "2026-11-30", "2026-12-01", "2027-01-02"]
    assert R.ajoute_matchs_a_historique([{"date": "2027-01-02", "match_id": "d", "domicile": "X", "exterieur": "Y"}], fichier=str(p)) == 0
