"""Tests de l'onglet « Classement » de Pat sélection (Patrick, 15/12/2026) : avance au classement (points par match, toute la saison, avant
le match), avance minimum par marché, X2 compté pour l'équipe qui se déplace, classement trop jeune refusé, seuls les 5 marchés de l'onglet."""
from __future__ import annotations

import json
import os
from datetime import datetime, timedelta, timezone

from pat_selection import classement as CL, matrice as M, suivi as S

MED = {"dom_marque": 1.4, "dom_encaisse": 1.1, "ext_marque": 1.1, "ext_encaisse": 1.4, "dom_points": 1.6, "ext_points": 1.1}
MAINTENANT = datetime(2026, 12, 12, 7, 0, tzinfo=timezone.utc)
CINQ = ["victoire_dom", "x1_plus15", "x1_moins45", "dc_x1", "dc_x2"]


def _P(**avance):
    P = {**M.charger(variante="classement"), "medianes": MED}
    if avance:
        P["avance_min"] = {**P["avance_min"], **avance}
    return P


def _serie(scores, domicile, debut, saison="2627"):
    d0 = datetime.fromisoformat(debut)
    return [{"date": (d0 + timedelta(days=7 * i)).strftime("%Y-%m-%d"), "domicile": domicile, "buts_marques": m, "buts_encaisses": e,
             "adversaire": f"Adv {i}", "saison": saison} for i, (m, e) in enumerate(scores)]


def _match(dom_d, dom_e, ext_e, ext_d, ko="2026-12-12T12:00:00Z", cotes=None):
    """dom_d / dom_e : matchs de l'équipe qui reçoit à domicile / à l'extérieur ; ext_e / ext_d : de celle qui se déplace."""
    eq = lambda d, e: {"matchs": _serie(d, True, "2026-08-01") + _serie(e, False, "2026-08-04")}
    return {"match_id": "m1", "date": ko[:10], "heure_cameroun": "13:00", "coup_d_envoi_utc": ko, "competition": "Indonésie : Ligue 1",
            "domicile": "Persija", "exterieur": "Madura Utd.", "score": None,
            "assemblage": {"saison_football_data": "2627", "equipe_dom": eq(dom_d, dom_e), "equipe_ext": eq(ext_d, ext_e)},
            "cotes_betpawa": cotes if cotes is not None else {"1x2": {"1": 1.31, "N": 5.6, "2": 9.0}, "dc_total_4.5": {"1N|moins": 1.31},
                                                              "dc_total_1.5": {"1N|plus": 1.27}, "double_chance": {"1N": 1.07, "N2": 1.30}}}


def _persija():
    """Persija : 7 victoires à domicile (21 pts) + 2 V, 2 N, 3 D dehors (8 pts) = 29 pts en 14 ; Madura : 2 V, 1 N, 3 D dehors (7 pts)
    + 5 V, 2 N, 1 D à domicile (17 pts) = 24 pts en 14. Avance : 29/14 − 24/14 = 0,357 -> +0,4."""
    return _match([(2, 0)] * 7, [(1, 0)] * 2 + [(1, 1)] * 2 + [(0, 1)] * 3,
                  [(1, 0)] * 2 + [(1, 1)] + [(0, 1)] * 3, [(2, 0)] * 5 + [(1, 1)] * 2 + [(0, 1)])


def _hist():
    """Un match passé au même profil, gagné 2-0 par l'équipe qui reçoit : la matrice retient tous les marchés X1."""
    return M.Historique([["2025-03-01", "D2", "H", "A", 7, 14, 0, 6, 3, 3, 2, 0, 21, 7]], 5)


def test_reglage_quatrieme_onglet():
    assert M.variantes()[:4] == ["buts", "points", "robustes", "classement"]
    P = M.charger(variante="classement")
    assert P["type"] == "classement" and P["mesures"] == M.charger(variante="buts")["mesures"] and P["j_min"] == 6
    assert sorted(P["avance_min"]) == sorted(CINQ) and set(P["pourcentage"].values()) == {0.7}       # Patrick : 70 % pour chaque marché


def test_avances_minimum_viennent_de_l_etude():
    """Règle unique de Patrick (16/12/2026) : +1,0 pour tous les marchés sauf la victoire domicile (jamais validée). Le palier est celui
    du test sur les vrais pronostics d'Analyse Verdict (etudes/ecart_classement_2026_12/bilan_verdict.json, partie regle_unique)."""
    E = json.load(open(os.path.join(M.RACINE, "etudes", "ecart_classement_2026_12", "bilan_verdict.json"), encoding="utf-8"))["regle_unique"]
    P = M.charger(variante="classement")
    assert P["avance_min"] == {k: (None if k == "victoire_dom" else E["palier_retenu"]) for k in CINQ}
    assert E["palier_retenu"] == 1.0 and E["plus_petit_palier_au_dessus_de_70"] <= E["palier_retenu"]
    assert E["gardes"]["reussite"] > 0.7 > E["ecartes"]["reussite"]                                  # au-dessus des 70 % de Patrick
    assert all(m["gardes"]["reussite"] > 0.7 for m in E["moities"])                                   # sur les deux moitiés
    assert E["victoire_domicile"]["+1.0"]["reussite"] < 0.7                                           # victoire domicile : refusée
    assert set(P["pourcentage"].values()) == {0.7} and P["etude"].endswith("bilan_verdict.json")


def test_classement_comme_le_tableau_officiel():
    C = CL.classement(_persija())
    assert C["dom"] == {"points": 29, "joues": 14} and C["ext"] == {"points": 24, "joues": 14}
    assert C["ecart_points"] == 5 and C["avance"] == 0.4


def test_classement_anti_fuite_et_saison():
    x = _persija()
    x["assemblage"]["equipe_dom"]["matchs"] += [{"date": "2026-12-12", "domicile": True, "buts_marques": 0, "buts_encaisses": 9, "saison": "2627"},
                                                {"date": "2026-05-01", "domicile": True, "buts_marques": 0, "buts_encaisses": 9, "saison": "2526"}]
    assert CL.classement(x)["dom"] == {"points": 29, "joues": 14}          # le jour même et la saison passée ne comptent pas


def test_avance_arrondie_au_demi_superieur():
    x = _match([(1, 0)] * 3, [(0, 1)], [(0, 1)] * 2, [(1, 1)] * 2)        # 9 pts en 4 (2,25) contre 2 pts en 4 (0,5) : +1,75 -> +1,8
    assert CL.classement(x)["avance"] == 1.8
    assert CL.M_fr(0.4) == "+0,4" and CL.M_fr(-0.2) == "−0,2" and CL.M_fr(0.0) == "0,0"


def test_victoire_refusee_si_avance_trop_petite():
    e = CL.evaluer(_persija(), _hist(), _P(victoire_dom=1.1, x1_plus15=0.5, x1_moins45=0.1))
    r = {x["marche"]: x for x in e["marches"]}
    assert [x["marche"] for x in e["marches"]] == [k for k, _, _, _ in M.MARCHES if k in CINQ]      # seuls les 5 marchés de l'onglet
    assert r["victoire_dom"]["retenu_matrice"] and not r["victoire_dom"]["admis"]
    assert r["victoire_dom"]["classement"] == {"avance": 0.4, "avance_min": 1.1, "passe": False, "raison": "avance +0,4 < +1,1"}
    assert not r["x1_plus15"]["admis"] and r["x1_moins45"]["admis"]          # Persija – Madura : seul X1 + moins de 4,5 est validé
    assert e["paris"] == ["x1_moins45"] and e["classement"]["avance"] == 0.4


def test_victoire_validee_si_avance_suffisante():
    e = CL.evaluer(_persija(), _hist(), _P(victoire_dom=0.4))
    assert "victoire_dom" in e["paris"]                                    # +0,4 atteint exactement le minimum


def test_x2_compte_pour_l_equipe_qui_se_deplace():
    e = CL.evaluer(_persija(), _hist(), _P(dc_x2=0.0))
    k = next(x for x in e["marches"] if x["marche"] == "dc_x2")["classement"]
    assert k["avance"] == -0.4 and not k["passe"]


def test_classement_trop_jeune_refuse():
    x = _match([(2, 0)] * 5, [], [(0, 1)] * 5, [])                         # 5 matchs joués chacun : moins de 6
    e = CL.evaluer(x, M.Historique([["2025-03-01", "D2", "H", "A", 5, 10, 0, 5, 0, 5, 2, 0, 15, 0]], 5), _P(victoire_dom=-9.0))
    assert e["paris"] == [] and all(r["classement"]["raison"] == "moins de 6 matchs joués" for r in e["marches"])


def test_marche_jamais_valide_si_pourcentage_jamais_atteint():
    e = CL.evaluer(_persija(), _hist(), _P(victoire_dom=None))
    k = next(x for x in e["marches"] if x["marche"] == "victoire_dom")["classement"]
    assert not k["passe"] and k["raison"].startswith("jamais validé")


def test_gel_et_page_de_l_onglet(tmp_path):
    P = _P(victoire_dom=1.1, x1_plus15=0.5, x1_moins45=0.1)
    j = tmp_path / "classement" / "journal.jsonl"
    assert S.geler(MAINTENANT, j, {"m1": _persija()}, P, _hist(), cartes={"m1": {}}) == 1
    f = S._lire(j)[0]["fiche"]
    assert f["variante"] == "classement" and f["classement"]["avance"] == 0.4 and [p["marche"] for p in f["paris"]] == ["x1_moins45"]
    assert all("classement" in r for r in f["marches"])
    pg = S.page(MAINTENANT, j, tmp_path / "classement" / "p.json", P)
    assert [m["cle"] for m in pg["marches"]] == [k for k, _, _, _ in M.MARCHES if k in CINQ]
    assert pg["parametres"]["avance_min"] == P["avance_min"] and pg["parametres"]["j_min"] == 6


def test_page_js_quatrieme_onglet():
    js = open(os.path.join(M.RACINE, "archetype_pat.js"), encoding="utf-8").read()
    assert '["classement", "Classement"]' in js and "function ptClassement" in js
