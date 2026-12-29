"""Moteur Écart de force (Patrick, 29/12/2026) : note des équipes, confirmation des paris des autres moteurs, un pari par match."""
import json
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


F = {"ecart": 1.5, "championnat": 2.7}
B = {"Sigma": {"gagnes": 80, "paris": 100, "reussite": 0.8, "borne": 0.71}}


def _c(mk, cote, source="Sigma"):
    return {"source": source, "marche": mk, "cote": cote}


def test_confirme_le_pari_qui_va_dans_le_sens_de_l_ecart():
    p = R.evaluer(_x({}), F, [_c("1N", 1.30)], B, P, PM)["pari"]
    assert p["marche"] == "1N" and p["mode"] == "confirme" and p["source"] == "Sigma"


@pytest.mark.parametrize("cand, x, f", [
    (_c("N2", 1.30), _x({}), F),                       # contre l'écart
    (_c("1N", 1.25), _x({}), F),                       # cote trop basse
    (_c("1N", 1.30, "Autre"), _x({}), F),              # moteur non retenu
    (_c("1N", 1.30), _x({}, n=3), F),                  # moins de 4 matchs au même lieu
    (_c("btts_oui", 1.30), _x({}), F),                 # marché écarté / non couvert
    (_c("1N", 1.30), _x({}), None)])                   # notes non calculables
def test_pari_refuse(cand, x, f):
    assert R.evaluer(x, f, [cand], B, P, PM)["pari"] is None


def test_sources_seulement_paris_termines_confirmes_et_avant():
    paris = [{"source": "Sigma", "marche": "1N", "cote": 1.3, "match_id": str(i), "coup_d_envoi_utc": f"2026-12-{i:02d}T18:00:00+00:00"} for i in range(1, 6)]
    fm = {str(i): F for i in range(1, 5)} | {"5": {"ecart": -2.0, "championnat": 2.7}}
    sc = {"1": (1, 0), "2": (0, 1), "3": (2, 2), "5": (1, 0)}            # 4 : pas terminé ; 5 : non confirmé
    b = R.sources(paris, sc, fm, P, PM)["Sigma"]
    assert (b["gagnes"], b["paris"]) == (2, 3)
    assert R.sources(paris, sc, fm, P, PM, "2026-12-03")["Sigma"]["paris"] == 2
    assert R.retenues({"a": {"paris": 29, "reussite": 0.9}, "b": {"paris": 30, "reussite": 0.75}, "c": {"paris": 99, "reussite": 0.74}}, P).keys() == {"b"}


def test_gel_avant_le_coup_d_envoi_et_reglement(tmp_path):
    x = _x({}); j = tmp_path / "journal.jsonl"
    K = {"archive": {"x": x}, "F": {"x": F}, "par": {"x": [_c("1N", 1.30)]}, "retenues": B, "bilans": B, "PM": PM, "scores": {}}
    assert S.geler(datetime(2026, 12, 30, 19, tzinfo=timezone.utc), j, None, P, {}, K) == 0       # coup d'envoi passé
    avant = datetime(2026, 12, 30, 8, tzinfo=timezone.utc)
    assert S.geler(avant, j, None, P, {}, K) == 1 and S.geler(avant, j, None, P, {}, K) == 0     # rien de nouveau
    assert S.resultats(j, {"x": (1, 1)}) == 1 and S.resultats(j, {"x": (1, 1)}) == 0
    pg = S.page(datetime(2026, 12, 31, tzinfo=timezone.utc), j, tmp_path / "p.json", P, K)
    assert pg["bilan"]["tout"]["gagnes"] == 1 and pg["reglees"][0]["paris"][0]["resultat"] == "WIN"


def test_page_branchee():
    lire = lambda p: open(os.path.join(RACINE, p), encoding="utf-8").read()
    assert 'data-pm-mode="ecart"' in lire("pronostics_ecart.html") and "pronostics_ecart.html" in lire("index.html")
    y = lire(".github/workflows/moteurs.yml")
    assert "python -m moteur_ecart.suivi pipeline" in y
    assert [s["marche"] for s in json.loads(lire("moteur_ecart/parametres.json"))["seuls"]] == ["N2&total_plus_1.5"]
