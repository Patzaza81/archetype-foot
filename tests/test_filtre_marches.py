"""Filtre des marchés confirmés et tickets qui l'utilisent (Patrick, 01/01/2027) : moteur_moteurs/filtre.py, tickets_note.py filtres."""
import json
from datetime import datetime, timezone

import pytest

import filtre_championnat as FC
import tickets_note as TN
from moteur_moteurs import filtre as FI
from moteur_moteurs import marches as MK
from moteur_moteurs import regle as R
from moteur_moteurs import suivi as SU

F = {"paris_min": 10, "reussite_min": 0.7, "toujours": ["total_plus_1.5"], "depuis": "2027-01-01"}


@pytest.mark.parametrize("marche, gagnes, paris, attendu", [
    ("total_moins_3.5", 17, 20, "retenu"), ("1N", 8, 11, "retenu"), ("N2", 8, 10, "retenu"),
    ("dom_plus_0.5", 69, 104, "ecarte"), ("1N", 7, 10, "ecarte"), ("total_moins_4.5", 74, 110, "ecarte"),      # 70 % pile : ne dépasse pas
    ("1", 4, 5, "observation"), ("N2", 9, 9, "observation"), ("N2", 0, 0, "observation"),
    ("total_plus_1.5", 0, 0, "retenu"), ("total_plus_1.5", 1, 3, "retenu"),                                     # Catégories : toujours retenu
])
def test_statut(marche, gagnes, paris, attendu):
    assert FI.statut(marche, gagnes, paris, F) == attendu


def _p(m, g, jour="2027-01-02"):
    return {"jour": jour, "match_id": "x", "marche": m, "gagne": g}


def test_un_marche_ecarte_revient_quand_sa_reussite_remonte():
    L = [_p("1N", i < 6) for i in range(10)]
    assert FI.statuts(L, F)["1N"]["statut"] == "ecarte"
    assert FI.statuts(L + [_p("1N", True)] * 4, F)["1N"]["statut"] == "retenu"                                  # 10/14


def test_historique_puis_journal_sans_double_compte():
    passe = [_p("1N", True, "2026-12-30")]
    L = FI.paris_regles([_p("1N", True, "2026-12-30"), _p("1N", False, "2027-01-01"), _p("1N", None, "2027-01-02")], F, passe)
    assert [p["jour"] for p in L] == ["2026-12-30", "2027-01-01"]


def test_historique_fige_et_reglages():
    L, P = FI.historique(), R.charger()
    assert (len(L), sum(p["gagne"] for p in L)) == (652, 460) and max(p["jour"] for p in L) < P["filtre"]["depuis"]
    S = FI.statuts(L, P["filtre"])
    assert {m for m, v in S.items() if v["statut"] == "retenu"} == {"total_plus_1.5", "total_moins_3.5", "1N&total_moins_4.5", "N2&total_moins_4.5", "1N", "ext_moins_2.5"}


def _f(mid, marche, statut="retenu", ko="2027-01-02T15:00:00Z", lieu=0.8, comp="A", **k):
    return {"match_id": mid, "statut": "retenu", "coup_d_envoi_utc": ko, "competition": comp, "domicile": "D" + mid, "exterieur": "E" + mid,
            "filtre": {"statut": statut, "gagnes": 17, "paris": 20, "reussite": .85},
            "paris": [{"marche": marche, "libelle": marche, "cote": 1.3, "source": "S", "meme_lieu_min": lieu, **k}]}


def test_seuls_les_marches_retenus_et_plus15_de_categories_en_tete():
    d = {"a_venir": [_f("1", "total_moins_3.5", lieu=.9), _f("2", "dom_plus_0.5", "ecarte", lieu=1.0), _f("3", "1", "observation"),
                     _f("4", "total_plus_1.5", lieu=.6, tel_quel=True), {**_f("5", "1N"), "filtre": None}]}
    assert [p["match_id"] for p in TN.pronostics_filtres(d)] == ["4", "1"]


CFG = {"tailles": [2, 3], "meme_championnat_max": 2}


def test_tickets_figes_au_premier_match_du_jour(tmp_path):
    ch = str(tmp_path / "j.jsonl")
    P = TN.pronostics_filtres({"a_venir": [_f("1", "1N", ko="2027-01-02T12:00:00Z"), _f("2", "1N", ko="2027-01-02T18:00:00Z"), _f("3", "1N", ko="2027-01-02T20:00:00Z", comp="B")]})
    assert TN.geler_filtres(P, CFG, "2027-01-02T05:00:00Z", ch) == 1
    assert TN.geler_filtres(P, CFG, "2027-01-02T06:00:00Z", ch) == 0                    # rien n'a changé
    assert TN.geler_filtres(P, CFG, "2027-01-02T13:00:00Z", ch) == 0                    # premier match commencé : les tickets ne sont plus refaits
    assert TN.verifier_journal(ch) == [] and TN.lire_journal(ch)[0]["premier_coup_d_envoi"] == "2027-01-02T12:00:00Z"


def test_tickets_retires_si_plus_rien_n_est_retenu(tmp_path):
    ch = str(tmp_path / "j.jsonl")
    P = TN.pronostics_filtres({"a_venir": [_f("1", "1N"), _f("2", "1N")]})
    TN.geler_filtres(P, CFG, "2027-01-01T05:00:00Z", ch)
    assert TN.geler_filtres([], CFG, "2027-01-01T11:00:00Z", ch) == 1 and TN.lire_journal(ch)[-1]["pronostics"] == []
    assert TN.geler_filtres([], CFG, "2027-01-01T17:00:00Z", ch) == 0


def test_statut_gele_avec_le_pari_et_bilan_a_part():
    f = lambda mid, st: {"match_id": mid, "jour": "2027-01-02", "statut": "retenu", "coup_d_envoi_utc": "2027-01-02T15:00:00Z", "version": "2026-12-20e",
                         "filtre": {"statut": st}, "paris": [{"marche": "1N", "cote": 1.3, "source": "S"}]}
    L = []
    for mid, st, g in (("a", "retenu", True), ("b", "ecarte", False)):
        L.append({"type": "pronostic", "match_id": mid, "gele_le": "2027-01-02T05:00:00+00:00", "fiche": f(mid, st)})
        L.append({"type": "resultat", "match_id": mid, "score": [1, 1], "paris": [{"marche": "1N", "cote": 1.3, "source": "S", "gagne": g}]})
    o = SU.page_filtre(L, R.charger())
    assert (o["bilan"]["gagnes"], o["bilan"]["paris"]) == (1, 1) and o["liste_complete"]["paris"] == 2
    assert SU.bilan(L, "2026-12-20e")["tout"]["paris"] == 2                              # le bilan de la page garde tous les paris


def test_les_marches_de_la_page_se_reglent_pareil_dans_les_tickets():
    for m in {p["marche"] for p in FI.historique()}:
        assert all(FC.gagne(m, h, a) == MK.gagne(m, h, a) for h in range(7) for a in range(7)), m


def test_fichier_servi_et_ecrit_par_le_passage():
    lire = lambda p: open(f"{R.RACINE}/{p}", encoding="utf-8").read()
    assert "data/tickets_note/filtres.json" in json.loads(lire("netlify/atelier.json")) and '"data/tickets_note/filtres.json"' in lire("netlify.toml")
    w = lire(".github/workflows/moteurs.yml")
    assert w.index("moteur_moteurs.suivi pipeline") < w.index("tickets_note.py filtres") and "data/tickets_note/journal_filtres.jsonl" in w
