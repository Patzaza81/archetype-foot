"""Page « Pronostics des moteurs » (Patrick, 20/12/2026) : codes de marché, règlement, choix de la meilleure source, vérification au même lieu."""
import pytest

from moteur_moteurs import marches as MK
from moteur_moteurs import regle as R


@pytest.mark.parametrize("code, attendu", [
    ("over_under_domicile_2.5|moins", "dom_moins_2.5"),
    ("dc_total_4.5|N2|moins", "N2&total_moins_4.5"),
    ("dc_x1", "1N"),
    ("hcp_ext_+0.5", "N2"),                     # handicap +0,5 = double chance
    ("plus_1_5", "total_plus_1.5"),
    ("u35", "total_moins_3.5"),
])
def test_canon_reconnu(code, attendu):
    assert MK.canon(code) == attendu


@pytest.mark.parametrize("code", ["", "marche_inconnu", "corners_plus_9.5"])
def test_canon_inconnu(code):
    assert MK.canon(code) is None


@pytest.mark.parametrize("code, h, a, attendu", [
    ("total_moins_3.5", 2, 1, True), ("total_moins_3.5", 3, 1, False),
    ("1N&total_moins_4.5", 1, 1, True), ("1N&total_moins_4.5", 0, 1, False), ("1N&total_moins_4.5", 3, 2, False),
    ("N2", 0, 0, True), ("N2", 1, 0, False),
    ("ext_plus_0.5", 0, 1, True), ("ext_plus_0.5", 2, 0, False),
    ("12", 2, 1, True), ("12", 1, 1, False),
])
def test_gagne(code, h, a, attendu):
    assert MK.gagne(code, h, a) is attendu


def _b(g, n):
    return {"gagnes": g, "paris": n, "reussite": g / n, "borne": R.wilson(g, n), "du": "2026-12-01", "au": "2026-12-19"}


def test_meilleures_prend_la_borne_la_plus_haute_et_ecarte_les_faibles():
    B = {("A", "total_plus_1.5"): _b(80, 100), ("B", "total_plus_1.5"): _b(9, 10),        # A : 80 % sur 100 > B : 90 % sur 10 (borne)
         ("C", "btts_oui"): _b(65, 100),                                                    # 65 % : sous 70 %, jamais proposé
         ("D", "1"): _b(1, 1),                                                              # 1 sur 1 : la majorité n'est pas sûre
         ("E", "12"): _b(70, 100)}                                                          # 70 % pile : ne DÉPASSE pas 70 %
    M = R.meilleures(B, None, 0.70)
    assert M["total_plus_1.5"]["source"] == "A"
    assert "btts_oui" not in M and "1" not in M and "12" not in M


def test_meilleures_ignore_une_source_qui_ne_propose_plus_le_marche():
    B = {("A", "total_plus_1.5"): _b(80, 100), ("B", "total_plus_1.5"): _b(75, 100)}
    assert R.meilleures(B, {("B", "total_plus_1.5")}, 0.70)["total_plus_1.5"]["source"] == "B"


def _match(scores_dom, scores_ext):
    m = lambda L, dom: [{"date": f"2026-11-{i + 1:02d}", "domicile": dom, "buts_marques": s[0], "buts_encaisses": s[1], "saison": "2627"} for i, s in enumerate(L)]
    return {"match_id": "x1", "date": "2026-12-20", "domicile": "Rec", "exterieur": "Dep",
            "equipe_dom": {"matchs": m(scores_dom, True)}, "equipe_ext": {"matchs": m(scores_ext, False)}}


P = {"cote_min": 1.26, "n_min_lieu": 4}
MEILLEURS = {"total_plus_1.5": {"source": "A", "bilan": _b(80, 100)}}


def _cand(cote=1.30, source="A"):
    return [{"source": source, "match_id": "x1", "marche": "total_plus_1.5", "cote": cote}]


def test_evaluer_retient_quand_les_deux_equipes_vont_dans_le_sens_du_pari():
    x = _match([(2, 1), (1, 1), (3, 0), (0, 0)], [(1, 2), (2, 2), (0, 1), (1, 1)])
    e = R.evaluer(x, _cand(), MEILLEURS, {}, P, {})
    assert e["pari"]["marche"] == "total_plus_1.5" and e["pari"]["meme_lieu"]["dom"]["passe"] == 3


@pytest.mark.parametrize("x, cand, motif", [
    (_match([(0, 0), (1, 0), (0, 1), (2, 1)], [(1, 2), (2, 2), (0, 1), (1, 1)]), _cand(), "majorité"),   # 2 sur 4 à domicile : pas la majorité
    (_match([(2, 1), (1, 1), (3, 0)], [(1, 2), (2, 2), (0, 1), (1, 1)]), _cand(), "moins de 4"),        # 3 matchs à domicile
    (_match([(2, 1), (1, 1), (3, 0), (1, 1)], [(1, 2), (2, 2), (0, 1), (1, 1)]), _cand(1.20), None),    # cote sous 1,26 : pas même candidat
    (_match([(2, 1), (1, 1), (3, 0), (1, 1)], [(1, 2), (2, 2), (0, 1), (1, 1)]), _cand(source="B"), None),  # pas la meilleure source
])
def test_evaluer_ecarte(x, cand, motif):
    e = R.evaluer(x, cand, MEILLEURS, {}, P, {})
    assert e["pari"] is None
    if motif:
        assert motif in e["ecartes"][0]["raison"]


from datetime import datetime, timezone

from moteur_moteurs import suivi as S


def _fiche(mid, marche, passe_dom, passe_ext, jour="2026-12-20", ko="2026-12-20T15:00:00Z"):
    v = {"dom": {"passe": passe_dom, "joues": 8}, "ext": {"passe": passe_ext, "joues": 8}}
    p = {"marche": marche, "meme_lieu": v, "meme_lieu_min": min(passe_dom, passe_ext) / 8, "bilan_source": {"borne": 0.7}}
    return {"match_id": mid, "jour": jour, "coup_d_envoi_utc": ko, "statut": "retenu", "paris": [p], "autres": [], "ecartes": []}


def test_garder_les_3_meilleurs_du_marche():
    F = [_fiche("a", "12", 8, 8), _fiche("b", "12", 7, 7), _fiche("c", "12", 6, 8), _fiche("d", "12", 5, 8), _fiche("e", "12", 5, 5),
         _fiche("f", "total_moins_3.5", 5, 5)]
    S.garder_meilleurs(F, {}, datetime(2026, 12, 20, 9, tzinfo=timezone.utc), 3)
    gardes = {f["match_id"] for f in F if f["statut"] == "retenu"}
    assert gardes == {"a", "b", "c", "f"}                                 # 3 sur « 12 », le seul « moins de 3,5 » reste
    assert all("hors des 3 meilleurs" in f["ecartes"][0]["raison"] for f in F if f["statut"] == "ecarte")


def test_garder_compte_les_matchs_deja_commences():
    avant = {"z": _fiche("z", "12", 8, 8, ko="2026-12-20T10:00:00Z"), "y": _fiche("y", "12", 8, 8, ko="2026-12-20T10:00:00Z")}
    F = [_fiche("a", "12", 8, 8), _fiche("b", "12", 7, 7), _fiche("c", "12", 7, 6, jour="2026-12-21")]
    S.garder_meilleurs(F, avant, datetime(2026, 12, 20, 11, tzinfo=timezone.utc), 3)
    assert [f["statut"] for f in F] == ["retenu", "ecarte", "retenu"]     # 2 déjà joués + a = 3 ; le 21/12 a son propre quota
