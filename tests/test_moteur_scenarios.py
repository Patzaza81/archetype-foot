"""Moteur Scénarios (Patrick, 21/12/2026) : profil au même lieu, conditions, cote BetPawa, choix du scénario le plus sûr."""
import pytest

from moteur_scenarios import regle as R


def _m(L):
    return [{"buts_marques": a, "buts_encaisses": b, "date": f"2026-11-{i + 1:02d}", "saison": "2627"} for i, (a, b) in enumerate(L)]


def test_profil_dix_derniers_et_cinq_minimum():
    f = R.profil_listes(_m([(9, 9)] + [(2, 0)] * 10), _m([(0, 3)] * 5))
    assert f["hM"] == 2.0 and f["hE"] == 0.0 and f["hP"] == 3.0 and f["aE"] == 3.0 and f["aP"] == 0.0   # le 9-9 le plus ancien sort
    assert R.profil_listes(_m([(1, 0)] * 4), _m([(0, 3)] * 5)) is None


@pytest.mark.parametrize("f, attendu", [
    ({"aM": 2.4, "aP": 1.5}, True), ({"aM": 3.0, "aP": 2.0}, True), ({"aM": 2.4000000001, "aP": 1.5}, True),
    ({"aM": 2.3, "aP": 2.0}, False), ({"aM": 2.5, "aP": 1.4}, False), ({"aM": 0.0, "aP": 0.0}, False)])
def test_conditions(f, attendu):
    assert R.remplit(f, [["aM", ">=", 2.4], ["aP", ">=", 1.5]]) is attendu


def test_cote_betpawa():
    x = {"cotes_betpawa": {"double_chance": {"1N": 1.4}, "over_under_exterieur_0.5": {"plus": 1.31, "moins": 3.2},
                           "over_under_domicile_2.5": {"moins": 1.38}, "over_under_1.5": {"plus": 1.62}}}
    assert R.cote(x, "1N") == 1.4 and R.cote(x, "ext_plus_0.5") == 1.31 and R.cote(x, "dom_moins_2.5") == 1.38
    assert R.cote(x, "total_plus_1.5") == 1.62 and R.cote(x, "N2") is None and R.cote({}, "1N") is None


def _x(cotes):
    H = [{"buts_marques": 1, "buts_encaisses": 0, "date": f"2026-11-{i + 1:02d}", "domicile": True, "saison": "2627"} for i in range(6)]
    A = [{"buts_marques": 3, "buts_encaisses": 3, "date": f"2026-11-{i + 1:02d}", "domicile": False, "saison": "2627"} for i in range(6)]
    return {"match_id": "x", "date": "2026-12-22", "domicile": "Rec", "exterieur": "Dep", "cotes_betpawa": cotes,
            "equipe_dom": {"matchs": H}, "equipe_ext": {"matchs": A}}


S = {"cote_min": 1.26, "scenarios": [
    {"id": "S01", "conditions": [["aE", ">=", 2.4]], "marche": "1N", "controle": [880, 1000], "saison": [26, 31], "borne_controle": 0.86},
    {"id": "S02", "conditions": [["aM", ">=", 2.4]], "marche": "ext_plus_0.5", "controle": [850, 1000], "saison": [18, 20], "borne_controle": 0.83},
    {"id": "S03", "conditions": [["hM", ">=", 2.4]], "marche": "total_plus_1.5", "controle": [830, 1000], "saison": [25, 30], "borne_controle": 0.81}]}


def test_evaluer_prend_le_scenario_le_plus_sur_cote_126():
    e = R.evaluer(_x({"double_chance": {"1N": 1.40}, "over_under_exterieur_0.5": {"plus": 1.30}}), S)
    assert e["pari"]["scenario"] == "S01" and [a["scenario"] for a in e["autres"]] == ["S02"]   # S03 : hM = 1,0, non rempli


def test_evaluer_cote_trop_basse_ou_absente():
    e = R.evaluer(_x({"double_chance": {"1N": 1.20}, "over_under_exterieur_0.5": {"plus": 1.30}}), S)
    assert e["pari"]["scenario"] == "S02"                                  # S01 coté 1,20 : écarté
    assert R.evaluer(_x({}), S)["pari"] is None                            # aucune cote : aucun pari


def test_cote_123_pour_plus15_et_equipe_marque():
    S2 = {**S, "cote_min_marche": {"total_plus_1.5": 1.23, "dom_plus_0.5": 1.23, "ext_plus_0.5": 1.23}}
    assert R.evaluer(_x({"over_under_exterieur_0.5": {"plus": 1.23}}), S2)["pari"]["scenario"] == "S02"   # 1,23 : admis
    assert R.evaluer(_x({"over_under_exterieur_0.5": {"plus": 1.24}}), S2)["pari"]["scenario"] == "S02"
    assert R.evaluer(_x({"over_under_exterieur_0.5": {"plus": 1.23}}), S)["pari"] is None                # sans le réglage : 1,26
    assert R.evaluer(_x({"over_under_exterieur_0.5": {"plus": 1.22}}), S2)["pari"] is None               # 1,22 : écarté
    assert R.evaluer(_x({"double_chance": {"1N": 1.25}}), S2)["pari"] is None                           # X1 reste à 1,26
    assert R.evaluer(_x({"double_chance": {"1N": 1.23}}), S2)["pari"] is None
