"""Moteur Trident : règlement des marchés, conditions des repères, paliers (3 cas qui passent et 3 qui échouent par règle)."""
import math

from moteur_trident import regle as R

P = R.charger()


def _x(dom, ext, cotes, comp="Test : Ligue", date="2026-12-20"):
    m = lambda L, lieu: [{"date": f"2026-11-{i + 1:02d}", "domicile": lieu, "buts_marques": a, "buts_encaisses": b, "adversaire": "X"} for i, (a, b) in enumerate(L)]
    return {"match_id": "t", "date": date, "competition": comp, "domicile": "A", "exterieur": "B",
            "equipe_dom": {"url_equipe": "a", "matchs": m(dom, True)}, "equipe_ext": {"url_equipe": "b", "matchs": m(ext, False)}, "cotes_betpawa": cotes}


class _Champ:
    def __init__(self, buts=2.5, vdom=0.45): self.v = (buts, vdom)
    def avant(self, c, d): return self.v


def test_gagne_passe():
    assert R.gagne("u35", 2, 1) and R.gagne("1N", 1, 1) and R.gagne("N2_o15", 1, 2)


def test_gagne_echoue():
    assert not R.gagne("u35", 3, 1) and not R.gagne("1N", 0, 1) and not R.gagne("N2_o15", 0, 0)


def test_condition_passe():
    assert R._vrai(1.8, ">=", 1.8) and R._vrai(0.1, "<=", 0.143) and R._vrai(-12, "<=", -12)


def test_condition_echoue():
    assert not R._vrai(1.79, ">=", 1.8) and not R._vrai(math.nan, ">=", 0) and not R._vrai(0.2, "<=", 0.143)


def test_moins_de_4_matchs_rejete():
    assert R.mesures(_x([(1, 0)] * 3, [(0, 1)] * 6, {}), _Champ()) is None
    assert R.mesures(_x([(1, 0)] * 6, [(0, 1)] * 3, {}), _Champ()) is None
    assert R.mesures(_x([(1, 0)] * 4, [(0, 1)] * 4, {}), _Champ()) is not None


def test_profil_retenu_avec_cote():
    # domicile : 5 victoires (15 pts sur 5) ; championnat où le domicile gagne 45 % -> « domicile marque au moins 1 but » (85 %, Fort)
    x = _x([(2, 1)] * 5, [(1, 1)] * 5, {"over_under_domicile_0.5": {"plus": 1.30}})
    e = R.evaluer(x, _Champ(2.5, 0.45), {}, P)
    assert e["pari"]["marche"] == "dom_1plus" and e["pari"]["palier"] == "Fort"


def test_sans_cote_ou_cote_basse_rien():
    x = _x([(2, 1)] * 5, [(1, 1)] * 5, {"over_under_domicile_0.5": {"plus": 1.20}})
    assert R.evaluer(x, _Champ(2.5, 0.45), {}, P)["pari"] is None
    assert R.evaluer(_x([(2, 1)] * 5, [(1, 1)] * 5, {}), _Champ(2.5, 0.45), {}, P)["pari"] is None
    assert R.evaluer(x, _Champ(2.5, 0.30), {}, P)["pari"] is None      # championnat où le domicile gagne trop peu : profil non rempli


def test_equipe_fiable_jamais_seule_mais_accord():
    # B ne perd jamais dehors en encaissant peu : « domicile ou nul » non ; on prend « pas de nul » chez A (5 victoires) confirmé 4 fois
    x = _x([(2, 1)] * 5, [(1, 1), (0, 0), (2, 2), (1, 0), (0, 1)], {"double_chance": {"12": 1.40}}, comp="Pologne : Ekstraklasa")
    passe = {("a", True, "12"): [("2026-10-0%d" % i, True) for i in range(1, 5)]}
    e = R.evaluer(x, _Champ(2.5, 0.30), passe, P)
    assert e["pari"]["marche"] == "12" and e["pari"]["palier"] == "Accord de sources" and len(e["pari"]["sources"]) == 2
    x2 = _x([(2, 1)] * 5, [(1, 1), (0, 0), (2, 2), (1, 0), (0, 1)], {"double_chance": {"12": 1.40}})
    assert R.evaluer(x2, _Champ(2.5, 0.30), passe, P)["pari"] is None          # équipe fiable seule : jamais proposée
    passe3 = {("a", True, "12"): [("2026-10-0%d" % i, True) for i in range(1, 4)]}
    assert all(s["repere"] != "equipe" for s in R.evaluer(x, _Champ(2.5, 0.30), passe3, P)["sources"])   # 3 confirmations seulement
