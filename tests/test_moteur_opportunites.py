"""Moteur Opportunités (Patrick, 01/01/2027) : moteur autonome, les sept scénarios validés, journal gelé."""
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
                         "avant": [80, 100], "recent": [78, 100], "betpawa": [8, 10], "honnete": [75, 100]}]}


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
        assert R.chance(S, "total_moins_3.5", f(0.4, a)) > R.chance(S, "total_moins_3.5", f(0.4, b))
    assert abs(R.chance(S, "1N", f(0.45)) - 0.72) < 0.03         # proche de la somme des deux chances


@pytest.mark.parametrize("cote, pris", [(1.26, True), (1.30, True), (1.35, True), (1.25, False), (1.36, False), (None, False)])
def test_bande_de_cote_du_scenario(cote, pris):
    e = R.evaluer(_x(x1=cote), _champ(), T)
    assert (e["pari"] is not None) is pris and len(e["scenarios"]) == int(pris)


def test_les_sept_scenarios_valides():
    """Ceux validés par Patrick le 01/01/2027 au soir, avec leurs chiffres : rien d'ajouté."""
    assert all((s["cote_de"], s["cote_a"]) == (1.26, 1.36) for s in S["scenarios"])
    assert [(s["marche"], s["honnete"]) for s in S["scenarios"]] == [
        ("1N", [361, 486]), ("total_moins_3.5", [377, 482]), ("dom_moins_2.5", [374, 512]), ("12", [507, 683]), ("N2", [510, 668]),
        ("1N&total_moins_4.5", [315, 407]), ("1N&total_plus_1.5", [258, 336])]
    f = R.mesures(_x(), _champ(), S)[0]
    for s in S["scenarios"]:
        assert s["marche"] in S["chances"]["marches"] and all(c[0] in f and "{" not in R.phrase(c, "Rec", "Dep", f) for c in s["conditions"])


@pytest.mark.parametrize("c, parts, attendu", [
    (1.30, {"1|moins": 2.0, "N|moins": 3.7}, 1.30), (1.35, {"1|moins": 2.1, "N|moins": 3.8}, 1.35), (1.30, {}, 1.30),      # cohérent, ou non vérifiable mais plausible
    (1.30, {"1|moins": 3.0, "N|moins": 4.5}, None), (1.30, {"1|moins": 1.5, "N|moins": 3.0}, None), (1.60, {}, None), (1.05, {}, None)])
def test_cote_d_un_combine_verifiee(c, parts, attendu):
    x = {"cotes_betpawa": {"dc_total_4.5": {"1N|moins": c}, **({"1x2_total_4.5": parts} if parts else {})}}
    assert R.cote_sure(x, S["scenarios"][5], 0.72) == attendu


def test_moteur_autonome():
    """Aucune donnée d'un autre moteur n'est lue, aucun ticket n'est fabriqué."""
    for n in ("regle.py", "suivi.py"):
        t = open(os.path.join(RACINE, "moteur_opportunites", n), encoding="utf-8").read().lower()
        assert not [m for m in ("categories", "data/moteurs", '"moteurs"', "ticket(", "sigma", "robustes") if m in t], n


def test_journal_gele_puis_regle(tmp_path):
    j = tmp_path / "journal.jsonl"; A = {m: _x(m) for m in ("x", "y")}; A["sans"] = _x("sans", x1=None); C = _champ()
    assert V.geler(datetime(2027, 1, 9, 16, tzinfo=timezone.utc), j, A, T, C) == 0            # coup d'envoi passé
    assert V.geler(AVANT, j, A, T, C) == 3 and V.geler(AVANT, j, A, T, C) == 0
    pg = V.page(AVANT, j, tmp_path / "p.json", T)
    assert len(pg["a_venir"]) == 2 and pg["analyses"] == 3 and "tickets" not in pg
    assert V.resultats(j, {"x": (1, 0), "y": (0, 1)}) == 2 and V.resultats(j, {"x": (0, 5)}) == 0
    pg = V.page(APRES, j, tmp_path / "p.json", T)
    assert (pg["bilan"]["tout"]["gagnes"], pg["bilan"]["tout"]["paris"]) == (1, 2) == (pg["scenarios"][0]["gagnes"], pg["scenarios"][0]["paris"])


def test_page_rangee_par_jour_et_par_heure(tmp_path):
    """Patrick, 01/01/2027 : l'ordre suit le coup d'envoi ; la note est affichée mais ne change pas l'ordre."""
    def y(mid, v1, ko):
        x = _x(mid, coup_d_envoi_utc=ko); x["cotes_betpawa"] = {**x["cotes_betpawa"], "1x2": {"1": v1, "N": 3.5, "2": 3.8}}
        return x
    j = tmp_path / "journal.jsonl"
    A = {m: y(m, v, k) for m, v, k in (("tot", 2.1, "2027-01-09T12:00:00Z"), ("tard", 1.7, "2027-01-09T20:00:00Z"), ("milieu", 1.9, "2027-01-09T15:00:00Z"))}
    V.geler(AVANT, j, A, T, _champ()); L = V.page(AVANT, j, tmp_path / "p.json", T)["a_venir"]
    assert [f["match_id"] for f in L] == ["tot", "milieu", "tard"]
    c = [f["paris"][0]["chance"] for f in L]
    assert c == sorted(c) and c[0] < c[2]                       # le mieux noté est le dernier à jouer : il reste à sa place


def _leger(mid="l", ko="2027-01-09T15:00:00Z"):
    """Un scénario dont une condition sur trois manque (l'équipe qui se déplace marque 1 but, il en faut plus de 1,11)."""
    return _x(mid, coup_d_envoi_utc=ko)


TL = {**T, "leger": S["leger"], "scenarios": [{**T["scenarios"][0], "conditions": [["h_vM", ">", 1.5], ["p2", "<=", 0.35], ["a_vM", ">", 1.11]]}]}


def test_filtre_leger_deux_conditions_sur_trois():
    e = R.evaluer(_leger(), _champ(), TL)
    assert e["pari"] is None and e["scenarios"] == [] and e["leger"]["marche"] == "1N" and "2 conditions sur 3" in e["leger"]["explication"][0] and "Il manque" in e["leger"]["explication"][0]
    sc = TL["scenarios"][0]; avec = lambda **k: {**TL, "scenarios": [{**sc, **k}]}
    une = [["h_vM", ">", 1.5], ["p2", "<=", 0.01], ["a_vM", ">", 1.11]]; trois = [["h_vM", ">", 1.5], ["p2", "<=", 0.35], ["a_vM", ">", 0.5]]
    assert R.evaluer(_leger(), _champ(), avec(conditions=une))["leger"] is None                 # une seule condition
    assert R.evaluer(_leger(), _champ(), avec(cote_de=1.31))["leger"] is None                    # cote hors de la bande
    assert R.evaluer(_leger(), _champ(), {**TL, "leger": {"conditions": 2, "marches": {}}})["leger"] is None     # marché non admis
    e = R.evaluer(_leger(), _champ(), avec(conditions=trois))
    assert e["pari"] and e["leger"] is None                                                       # trois conditions : filtre resserré seulement
    assert set(S["leger"]["marches"]) == {"1N", "N2", "total_moins_3.5", "1N&total_moins_4.5"}


@pytest.mark.parametrize("q, n, admis", [(0.7150, 72, True), (0.7198, 72, True), (0.78, 78, True), (0.7149, 71, False), (0.7049, 70, False), (0.6949, 69, False)])
def test_filtre_leger_note_minimum(monkeypatch, q, n, admis):
    """Patrick, 01/01/2027 : note affichée sous 72 = refusé au filtre léger ; un pari à trois conditions n'est pas concerné."""
    monkeypatch.setattr(R, "chance", lambda *a: q)
    assert S["leger"]["note_min"] == 72 and R.note(q) == n and (R.evaluer(_leger(), _champ(), TL)["leger"] is not None) is admis
    assert R.evaluer(_x(), _champ(), T)["pari"] is not None


def test_deux_onglets_le_leger_contient_le_resserre(tmp_path):
    j = tmp_path / "journal.jsonl"; A = {m: _leger(m) for m in ("l", "m")}
    fort = _x("f"); [z.update(buts_marques=2) for z in fort["assemblage"]["equipe_ext"]["matchs"]]; A["f"] = fort
    V.geler(AVANT, j, A, TL, _champ()); assert V.geler(AVANT, j, A, TL, _champ()) == 0
    p = V.page(AVANT, j, tmp_path / "p.json", TL); ids = lambda L: [f["match_id"] for f in L]
    assert ids(p["a_venir"]) == ["f"] and sorted(ids(p["leger"]["a_venir"])) == ["f", "l", "m"] and all("leger" not in f for f in p["a_venir"] + p["leger"]["a_venir"])
    V.resultats(j, {"l": (1, 0), "m": (0, 1), "f": (2, 0)}); p = V.page(APRES, j, tmp_path / "p.json", TL); t = lambda b: (b["tout"]["gagnes"], b["tout"]["paris"])
    assert t(p["bilan"]) == (1, 1) == (p["scenarios"][0]["gagnes"], p["scenarios"][0]["paris"]) and t(p["leger"]["bilan"]) == (2, 3)
    assert {f["match_id"]: f["paris"][0]["resultat"] for f in p["leger"]["reglees"]} == {"f": "WIN", "l": "WIN", "m": "LOSS"}


def test_page_branchee_et_servie():
    lire = lambda p: open(os.path.join(RACINE, p), encoding="utf-8").read()
    h = lire("pronostics_opportunites.html"); servis = json.loads(lire("netlify/atelier.json"))
    assert 'data-pm-mode="opportunites"' in h and 'href="pronostics_opportunites.html" aria-current="page"' in h and "pronostics_opportunites.html" in lire("index.html")
    assert {"pronostics_opportunites.html", "data/opportunites/pronostics.json"} <= set(servis) and '"data/opportunites/pronostics.json"' in lire("netlify.toml")
    y = lire(".github/workflows/moteurs.yml")
    assert "python -m moteur_opportunites.suivi pipeline" in y and "data/ecart data/opportunites" in y and y.index("moteur_moteurs.suivi") < y.index("moteur_opportunites.suivi")
