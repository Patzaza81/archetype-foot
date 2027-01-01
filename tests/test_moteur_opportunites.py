"""Moteur Opportunités (Patrick, 01/01/2027) : scénarios figés, chance tirée des cotes, juge des scénarios, tickets du jour, journal gelé."""
import json
import os
from datetime import datetime, timezone

import pytest

from moteur_opportunites import regle as R
from moteur_opportunites import suivi as V

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = R.charger()
AVANT, APRES = datetime(2027, 1, 9, 8, tzinfo=timezone.utc), datetime(2027, 1, 10, 8, tzinfo=timezone.utc)
T = {**S, "scenarios": [{"id": 1, "marche": "1N", "cote_de": 1.26, "cote_a": 1.36, "conditions": [["h_vM", ">", 1.5], ["p2", "<=", 0.35]],
                         "avant": [80, 100], "recent": [78, 100], "plancher": 0.75, "normal": 0.73}]}


def _matchs(dom, n=8, m=2, e=1):          # une équipe : n matchs, un sur deux à domicile
    return [{"date": f"2026-{9 + i // 28:02d}-{1 + i % 28:02d}", "domicile": i % 2 == (0 if dom else 1), "buts_marques": m, "buts_encaisses": e,
             "adversaire": f"A{i}", "url_match": f"/{'d' if dom else 'e'}{i}"} for i in range(n)]


def _x(mid="x", x1=1.30, comp="L", n=8, **k):
    return {"match_id": mid, "date": "2027-01-09", "coup_d_envoi_utc": "2027-01-09T15:00:00Z", "competition": comp, "domicile": "Rec", "exterieur": "Dep",
            "cotes_betpawa": {"1x2": {"1": 1.9, "N": 3.5, "2": 3.8}, "over_under_2.5": {"plus": 1.85, "moins": 1.85}, "double_chance": {"1N": x1, "N2": 1.8, "12": 1.25}},
            "assemblage": {"equipe_dom": {"matchs": _matchs(True, n)}, "equipe_ext": {"matchs": _matchs(False, n, 1, 2)}}, **k}


def _champ(comp="L", n=40):
    return {comp: {"dates": ["2026-10-01"] * n, "buts": [3 * i for i in range(n + 1)], "nuls": [i // 4 for i in range(n + 1)]}}


def test_mesures_exactes_et_sans_le_futur():
    x = _x(); f, r = R.mesures(x, _champ(), S)
    assert r is None and f["h_vM"] == 2 and f["a_vC"] == 2 and f["SM"] == 3 and f["h_P"] == 3 and f["a_P"] == 0 and f["h_sInv"] == 8 and f["a_sSsV"] == 8 and f["lT"] == 3 and f["lX"] == 0.25
    assert abs(f["p1"] + f["pN"] + f["p2"] - 1) < 1e-9 and f["po"] == 0.5
    for d in ("2027-01-09", "2027-01-12"):                      # le jour du match ou après : ignoré
        y = _x(); y["assemblage"]["equipe_dom"]["matchs"].append({"date": d, "domicile": True, "buts_marques": 9, "buts_encaisses": 9})
        assert R.mesures(y, _champ(), S)[0] == f


@pytest.mark.parametrize("x, c, raison", [(_x(n=6), _champ(), R.TROP_PEU), (_x(), _champ(n=29), R.TROP_PEU), (_x(), {}, R.TROP_PEU), (_x(cotes_betpawa={}), _champ(), R.PAS_DE_COTE)])
def test_sans_mesures_la_raison_est_donnee(x, c, raison):
    assert R.mesures(x, c, S) == (None, raison) and R.evaluer(x, c, S)["raison"] == raison


def test_la_chance_suit_la_cote():
    f = lambda p1, po=0.5: {"p1": p1, "pN": 0.27, "p2": 0.73 - p1, "po": po}
    for a, b in ((0.3, 0.4), (0.4, 0.5), (0.5, 0.6)):
        assert R.chance(S, "1N", f(a)) < R.chance(S, "1N", f(b)) and R.chance(S, "N2", f(a)) > R.chance(S, "N2", f(b))
        assert R.chance(S, "total_plus_1.5", f(0.4, a)) < R.chance(S, "total_plus_1.5", f(0.4, b)) and R.chance(S, "total_moins_3.5", f(0.4, a)) > R.chance(S, "total_moins_3.5", f(0.4, b))
    assert abs(R.chance(S, "1N", f(0.45)) - 0.72) < 0.03         # proche de la somme des deux chances


@pytest.mark.parametrize("cote, pris", [(1.26, True), (1.30, True), (1.35, True), (1.25, False), (1.36, False), (None, False)])
def test_bande_de_cote_du_scenario(cote, pris):
    e = R.evaluer(_x(x1=cote), _champ(), T)
    assert (e["pari"] is not None) is pris and len(e["scenarios"]) == int(pris)


def test_scenario_ecarte_suivi_mais_plus_propose_et_categories_prioritaire():
    e = R.evaluer(_x(), _champ(), T, {"1": {"statut": "ecarte"}})
    assert e["pari"] is None and e["scenarios"][0]["id"] == 1 and e["raison"] == R.AUCUN
    cat = {"x": {"marche": "total_plus_1.5", "libelle": "Plus de 1,5 buts", "cote": 1.28, "source": R.CATEGORIES, "tel_quel": True, "chance": 0.5, "plancher": 0, "scenario_id": None, "explication": ["", "", ""]}}
    e = R.evaluer(_x(), _champ(), T, None, cat)
    assert e["pari"]["source"] == R.CATEGORIES and e["autres"][0]["marche"] == "1N" and 0.7 < e["pari"]["chance"] < 0.8 and "sur 100" in e["pari"]["explication"][2]


@pytest.mark.parametrize("n, k, statut", [(40, 30, "test"), (40, 38, "confirme"), (40, 20, "ecarte"), (10, 0, "test"), (10, 10, "test"), (40, 26, "test")])
def test_juge_des_scenarios(n, k, statut):
    j = R.juger([{"id": 1, "chance": 0.75, "gagne": i < k} for i in range(n)], T)["1"]
    assert j["statut"] == statut and j["gagnes"] == k and j["attendus"] == round(0.75 * n, 1)


def _f(mid, q, comp, cat=False, h="15"):
    return {"match_id": mid, "coup_d_envoi_utc": f"2027-01-09T{h}:00:00Z", "competition": comp, "domicile": mid, "exterieur": "E",
            "paris": [{"marche": "1N", "libelle": mid, "cote": 1.3, "chance": q, **({"tel_quel": True} if cat else {})}]}


def test_tickets_les_plus_surs_deux_par_championnat_categories_d_abord():
    F = [_f("a", .80, "L1"), _f("b", .79, "L1"), _f("c", .78, "L1"), _f("d", .70, "L2"), _f("e", .60, "L3", True), _f("g", .50, "L4")]
    t = R.tickets(F)
    assert [f["match_id"] for f in t["trois"]] == ["e", "a", "b"] and [f["match_id"] for f in t["cinq"]] == ["e", "a", "b", "d", "g"]
    assert R.tickets(F[:3]) == {} and "cinq" not in R.tickets(F[:5])


def test_bibliotheque_figee_et_lisible():
    L = S["scenarios"]
    assert len({s["id"] for s in L}) == len(L) >= 50 and {s["marche"] for s in L} <= set(S["chances"]["marches"])
    f = R.mesures(_x(), _champ(), S)[0]
    for s in L:
        assert 1.26 <= s["cote_de"] < s["cote_a"] <= 1.5 and "btts" not in s["marche"] and "plus_2.5" not in s["marche"]
        assert s["recent"][0] / s["recent"][1] >= s["normal"] + S["gain_min"] - 1e-3
        for c in s["conditions"]:
            assert c[0] in f and "{" not in R.phrase(c, "Rec", "Dep", f)


def test_journal_gele_regle_et_tickets(tmp_path):
    j = tmp_path / "journal.jsonl"; A = {m: _x(m, comp=c) for m, c in (("x", "L"), ("y", "M"), ("z", "N"))}; C = {**_champ("L"), **_champ("M"), **_champ("N")}
    A["sans"] = _x("sans", x1=None)
    assert V.geler(datetime(2027, 1, 9, 16, tzinfo=timezone.utc), j, A, T, C) == 0            # coup d'envoi passé
    assert V.geler(AVANT, j, A, T, C) == 4 and V.geler(AVANT, j, A, T, C) == 0 and V.geler_tickets(AVANT, j) == 1 and V.geler_tickets(AVANT, j) == 0
    pg = V.page(AVANT, j, tmp_path / "p.json", T)
    assert len(pg["a_venir"]) == 3 and pg["analyses"] == 4 and pg["tickets"][0]["etat"] == "a_venir" and pg["tickets"][0]["cote"] == 2.2
    assert V.resultats(j, {"x": (1, 0), "y": (1, 1)}) == 2 and V.resultats(j, {"x": (0, 5)}) == 0
    assert V.page(APRES, j, tmp_path / "p.json", T)["tickets"][0]["etat"] == "en_cours"
    V.resultats(j, {"z": (0, 1)}); pg = V.page(APRES, j, tmp_path / "p.json", T)
    assert pg["tickets"][0]["etat"] == "perdu" and pg["bilan_tickets"]["trois"]["retour"] == 0
    assert pg["bilan"]["tout"]["gagnes"] == 2 and pg["bilan"]["tout"]["paris"] == 3 and pg["scenarios"][0]["paris"] == 3


def test_un_ticket_commence_ne_change_plus(tmp_path):
    j = tmp_path / "journal.jsonl"; A = {m: _x(m, comp=c, x1=1.30) for m, c in (("x", "L"), ("y", "M"), ("z", "N"), ("w", "O"))}; C = {k: v for c in "LMNO" for k, v in _champ(c).items()}
    for m in ("y", "z", "w"):
        A[m]["coup_d_envoi_utc"] = "2027-01-09T20:00:00Z"
    V.geler(AVANT, j, {k: A[k] for k in "xyz"}, T, C); V.geler_tickets(AVANT, j)
    V.geler(datetime(2027, 1, 9, 17, tzinfo=timezone.utc), j, A, T, C)
    assert V.geler_tickets(datetime(2027, 1, 9, 17, tzinfo=timezone.utc), j) == 0


def test_page_branchee_et_servie():
    lire = lambda p: open(os.path.join(RACINE, p), encoding="utf-8").read()
    h = lire("pronostics_opportunites.html"); servis = json.loads(lire("netlify/atelier.json"))
    assert 'data-pm-mode="opportunites"' in h and 'href="pronostics_opportunites.html" aria-current="page"' in h and "pronostics_opportunites.html" in lire("index.html")
    assert {"pronostics_opportunites.html", "data/opportunites/pronostics.json"} <= set(servis) and '"data/opportunites/pronostics.json"' in lire("netlify.toml")
    y = lire(".github/workflows/moteurs.yml")
    assert "python -m moteur_opportunites.suivi pipeline" in y and "data/ecart data/opportunites" in y and y.index("moteur_moteurs.suivi") < y.index("moteur_opportunites.suivi")
