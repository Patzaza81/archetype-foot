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


def _match(scores_dom, scores_ext, mid="x1"):
    m = lambda L, dom: [{"date": f"2026-11-{i + 1:02d}", "domicile": dom, "buts_marques": s[0], "buts_encaisses": s[1], "saison": "2627"} for i, s in enumerate(L)]
    return {"match_id": mid, "date": "2026-12-20", "domicile": "Rec", "exterieur": "Dep",
            "equipe_dom": {"matchs": m(scores_dom, True)}, "equipe_ext": {"matchs": m(scores_ext, False)}}


P = {"cote_min": 1.26, "n_min_lieu": 4}
SPECS = {("A", "total_plus_1.5"): _b(80, 100), ("B", "total_plus_1.5"): _b(75, 100)}


def _cand(cote=1.30, source="A", marche="total_plus_1.5", mid="x1"):
    return [{"source": source, "match_id": mid, "marche": marche, "cote": cote, "coup_d_envoi_utc": "2026-12-20T15:00:00Z"}]


def test_specialistes_la_source_la_plus_sure_de_chaque_marche():
    B = {("Categories", "total_plus_1.5"): _b(25, 29), ("TIENT", "total_plus_1.5"): _b(223, 303),     # 20/12/2026 : Catégories plus sûr
         ("A", "12"): _b(80, 100), ("B", "12"): _b(75, 100),
         ("C", "btts_oui"): _b(65, 100),                                    # 65 % : jamais
         ("D", "1"): _b(1, 1),                                              # 1 sur 1 : la majorité n'est pas sûre
         ("E", "N2"): _b(90, 100), ("F", "N2"): _b(22, 30)}                 # E ne propose plus de X2 : F le remplace
    actives = {k for k in B if k != ("E", "N2")}
    assert set(R.specialistes(B, 0.70, actives)) == {("Categories", "total_plus_1.5"), ("A", "12"), ("F", "N2")}


@pytest.mark.parametrize("marche, attendu", [("total_plus_1.5", 1.24), ("total_moins_3.5", 1.26), ("1N", 1.26)])
def test_cote_minimale_du_marche(marche, attendu):
    assert R.cote_min_de({"cote_min": 1.26, "cote_min_marche": {"total_plus_1.5": 1.24}}, marche) == attendu


def test_evaluer_retient_quand_les_deux_equipes_vont_dans_le_sens_du_pari():
    x = _match([(2, 1), (1, 1), (3, 0), (0, 0)], [(1, 2), (2, 2), (0, 1), (1, 1)])
    e = R.evaluer(x, _cand(source="B"), SPECS, {}, P, {}, seuil=0.5)       # la 2e source spécialiste compte aussi
    assert e["pari"]["marche"] == "total_plus_1.5" and e["pari"]["source"] == "B" and e["pari"]["meme_lieu"]["dom"]["passe"] == 3


def test_evaluer_meme_pari_de_deux_sources_compte_une_fois():
    x = _match([(2, 1), (1, 1), (3, 0), (1, 1)], [(1, 2), (2, 2), (0, 1), (1, 1)])
    e = R.evaluer(x, _cand(source="B") + _cand(source="A"), SPECS, {}, P, {}, seuil=0.5)
    assert e["pari"]["source"] == "A" and e["autres"] == []


def test_evaluer_seuil_solide_ou_fragile():
    x = _match([(2, 1), (1, 1), (3, 0), (0, 0)], [(1, 2), (2, 2), (0, 1), (1, 1)])   # 3 sur 4 de chaque côté = 0,75
    assert R.evaluer(x, _cand(), SPECS, {}, P, {}, seuil=0.75)["pari"] is not None
    e = R.evaluer(x, _cand(), SPECS, {}, P, {}, seuil=0.8)
    assert e["pari"] is None and e["fragiles"][0]["meme_lieu_min"] == 0.75


@pytest.mark.parametrize("x, cand, motif", [
    (_match([(0, 0), (1, 0), (0, 1), (2, 1)], [(1, 2), (2, 2), (0, 1), (1, 1)]), _cand(), "majorité"),   # 1 sur 4 à domicile
    (_match([(2, 1), (1, 1), (3, 0)], [(1, 2), (2, 2), (0, 1), (1, 1)]), _cand(), "moins de 4"),        # 3 matchs à domicile
    (_match([(2, 1), (1, 1), (3, 0), (1, 1)], [(1, 2), (2, 2), (0, 1), (1, 1)]), _cand(1.20), None),    # cote sous 1,26
    (_match([(2, 1), (1, 1), (3, 0), (1, 1)], [(1, 2), (2, 2), (0, 1), (1, 1)]), _cand(source="C"), None),  # source non spécialiste
])
def test_evaluer_ecarte(x, cand, motif):
    e = R.evaluer(x, cand, SPECS, {}, P, {}, seuil=0.5)
    assert e["pari"] is None and e["fragiles"] == []
    if motif:
        assert motif in e["ecartes"][0]["raison"]


def test_apprendre_seuil_prend_la_plus_haute_borne():
    fort = _match([(2, 1)] * 8, [(1, 2)] * 8)                                      # 8 sur 8 des deux côtés
    moyen = _match([(2, 1)] * 5 + [(0, 0)] * 3, [(1, 2)] * 5 + [(0, 0)] * 3)       # 5 sur 8
    archive, paris, sc = {}, [], {}
    for i in range(40):
        mid = f"f{i}"; archive[mid] = {**fort, "match_id": mid}; paris += _cand(mid=mid); sc[mid] = (2, 1)          # les forts gagnent
    for i in range(40):
        mid = f"m{i}"; archive[mid] = {**moyen, "match_id": mid}; paris += _cand(mid=mid); sc[mid] = (2, 1) if i % 2 else (0, 0)   # 50 %
    S = R.apprendre_seuil(paris, sc, SPECS, archive, {}, P, {})
    assert S["seuil"] == 1.0 and S["paris"] == 40 and S["tous_paris"] == 80


@pytest.mark.parametrize("marche, attendu", [
    ("12", True), ("total_plus_2.5", True), ("btts_oui", True), ("12&total_moins_4.5", True), ("1N&btts_oui", True),   # écartés (Patrick, 20/12)
    ("hcp_ext_+1.5", True), ("hcp_dom_+1.5", True),                                                                  # handicaps (20/12)
    ("total_plus_1.5", False), ("1N&total_moins_4.5", False), ("total_moins_3.5", False), ("N2", False)])
def test_marches_exclus(marche, attendu):
    assert R.exclu(marche, {"marches_exclus": ["total_plus_2.5", "btts_oui", "12"], "prefixes_exclus": ["hcp_"]}) is attendu


def test_plus15_de_categories_pris_tel_quel_et_prioritaire():
    P2 = {**P, "tels_quels": {"total_plus_1.5": "Cat"}, "cote_min_marche": {"total_plus_1.5": 1.24}}
    specs = {("Cat", "total_plus_1.5"): _b(25, 29), ("A", "total_moins_3.5"): _b(80, 100)}
    x = _match([(0, 0), (1, 0), (0, 1), (2, 1)], [(0, 0), (0, 1), (1, 0), (1, 1)])     # au même lieu, le +1,5 ne passerait pas (1/4)
    cand = [{"source": "Cat", "match_id": "x1", "marche": "total_plus_1.5", "cote": 1.24},
            {"source": "A", "match_id": "x1", "marche": "total_moins_3.5", "cote": 1.40}]
    e = R.evaluer(x, cand, specs, {}, P2, {}, seuil=0.5)
    assert e["pari"]["marche"] == "total_plus_1.5" and e["pari"]["tel_quel"] is True       # coté 1,24 : règle de Catégories
