"""Moteur Écart de force (Patrick, 29/12/2026) : note des équipes, ses propres pronostics sur tous les matchs, expliqués."""
import os
from datetime import datetime, timezone

import pytest

from moteur_ecart import regle as R
from moteur_ecart import suivi as S

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
P = R.charger()
PM = {"marches_exclus": []}


@pytest.fixture(autouse=True)
def _sans_exclusion(monkeypatch):
    monkeypatch.setattr(R.RM, "exclu", lambda mk, PM: "btts" in mk)


def _x(cotes, n=6):
    M = lambda dom: [{"buts_marques": 2, "buts_encaisses": 1, "date": f"2026-11-{i + 1:02d}", "domicile": dom, "saison": "2627"} for i in range(n)]
    return {"match_id": "x", "date": "2026-12-30", "domicile": "Rec", "exterieur": "Dep", "coup_d_envoi_utc": "2026-12-30T18:00:00+00:00",
            "cotes_betpawa": cotes, "equipe_dom": {"matchs": M(True)}, "equipe_ext": {"matchs": M(False)}}


def test_plus_l_ecart_monte_plus_l_equipe_forte_est_sure():
    for a, b in ((-1.5, -0.5), (-0.5, 0.5), (0.5, 1.5)):
        assert R.chance(P, "1N", a, 2.7) < R.chance(P, "1N", b, 2.7)
        assert R.chance(P, "N2", a, 2.7) > R.chance(P, "N2", b, 2.7)


def test_championnat_a_buts_favorise_plus_et_penalise_moins():
    for e in (-1.0, 0.0, 1.0):
        assert R.chance(P, "total_plus_1.5", e, 3.2) > R.chance(P, "total_plus_1.5", e, 2.3)
        assert R.chance(P, "total_moins_3.5", e, 3.2) < R.chance(P, "total_moins_3.5", e, 2.3)
    assert R.chance(P, "marche_inconnu", 0, 2.7) is None


def test_mesures_minimum_de_matchs(monkeypatch):
    import verif_pronostic as VP
    n = {"equipe_dom": 5, "equipe_ext": 5}; tot = [90, 30]
    monkeypatch.setattr(VP, "saison_complete", lambda x, eq: {"n": n[eq], "buts_marques": 2.0 if eq == "equipe_dom" else 1.0, "buts_encaisses": 1.5})
    monkeypatch.setattr(VP, "championnat_total_avant", lambda x, t: tuple(tot))
    m = R.mesures({}, {})
    assert m["note_dom"] == 0.5 and m["note_ext"] == -0.5 and m["ecart"] == 1.0 and m["championnat"] == 3.0
    tot[1] = 29; assert R.mesures({}, {}) is None
    tot[1] = 30; n["equipe_ext"] = 4; assert R.mesures({}, {}) is None


F = {"ecart": 1.5, "championnat": 2.7, "dom_marque": 2.0, "dom_encaisse": 0.8, "ext_marque": 0.9, "ext_encaisse": 1.2}
COTES = {"double_chance": {"1N": 1.30, "N2": 1.60}, "over_under_1.5": {"plus": 1.28}}


def test_propre_pronostic_le_plus_sur_et_explique():
    p = R.evaluer(_x(COTES), F, P, PM)["pari"]
    q = {m: R.chance(P, m, 1.5, 2.7) for m in ("1N", "total_plus_1.5")}
    assert p["marche"] == max(q, key=q.get) and p["source"] == "Écart de force"
    assert len(p["explication"]) == 5 and "Rec" in p["explication"][0]


@pytest.mark.parametrize("x, f, raison", [
    (_x(COTES), None, R.TROP_PEU), (_x(COTES, n=3), F, R.TROP_PEU), (_x({}), F, R.PAS_DE_COTE),
    (_x({"double_chance": {"1N": 1.25}}), F, R.PAS_DE_COTE), (_x({"double_chance": {"N2": 1.60}}), F, R.PAS_SUR)])
def test_sans_pari_la_raison_est_donnee(x, f, raison):
    e = R.evaluer(x, f, P, PM)
    assert e["pari"] is None and e["raison"] == raison


@pytest.mark.parametrize("mk, attendu", [
    ("1N", "Seule une défaite de A fait perdre ce pari."), ("total_plus_1.5", "On attend environ 2,4 buts dans le match, il en faut 2 pour gagner."),
    ("ext_moins_2.5", "On attend environ 0,9 but pour B, il en faut 3 pour perdre."), ("dom_plus_0.5", "On attend environ 1,6 but pour A, il en faut 1 pour gagner.")])
def test_constat(mk, attendu):
    assert R.constat(mk, "A", "B", {**F, "ext_encaisse": 1.2, "ext_marque": 0.9}) == attendu


def test_tous_les_matchs_au_journal_puis_regles(tmp_path):
    x, y = _x(COTES), {**_x(COTES), "match_id": "y"}
    j = tmp_path / "journal.jsonl"
    K = {"archive": {"x": x, "y": y}, "F": {"x": F, "y": None}, "PM": PM, "scores": {}}
    assert S.geler(datetime(2026, 12, 30, 19, tzinfo=timezone.utc), j, None, P, {}, K) == 0       # coup d'envoi passé
    avant = datetime(2026, 12, 30, 8, tzinfo=timezone.utc)
    assert S.geler(avant, j, None, P, {}, K) == 2 and S.geler(avant, j, None, P, {}, K) == 0     # le match sans pari est aussi au journal
    pg = S.page(avant, j, tmp_path / "p.json", P)
    assert pg["analyses"] == {"a_venir": 2, "sans_pari": {R.TROP_PEU: 1}} and len(pg["a_venir"]) == 1
    assert S.resultats(j, {"x": (2, 1), "y": (2, 1)}) == 1 and S.resultats(j, {"x": (2, 1)}) == 0
    assert S.page(datetime(2026, 12, 31, tzinfo=timezone.utc), j, tmp_path / "p.json", P)["bilan"]["tout"]["gagnes"] == 1


def test_page_branchee():
    lire = lambda p: open(os.path.join(RACINE, p), encoding="utf-8").read()
    assert 'data-pm-mode="ecart"' in lire("pronostics_ecart.html") and "pronostics_ecart.html" in lire("index.html")
    y = lire(".github/workflows/moteurs.yml")
    assert "python -m moteur_ecart.suivi pipeline" in y
