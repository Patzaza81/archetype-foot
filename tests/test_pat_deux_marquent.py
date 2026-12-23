"""Onglet « Les deux marquent » de Pat sélection (Patrick, 23/12/2026) : trois conditions, écart de points, gel avant match, mise en avant."""
import json
import os
from datetime import datetime, timedelta, timezone

import pytest

from pat_selection import deux_marquent as DM, matrice as M, suivi as S

P = M.charger(variante="btts")
AVANT = datetime(2026, 12, 23, 7, 0, tzinfo=timezone.utc)


def _serie(scores, domicile):
    d = datetime(2026, 8, 1)
    return [{"date": (d + timedelta(days=7 * i)).strftime("%Y-%m-%d"), "domicile": domicile, "buts_marques": m, "buts_encaisses": e, "adversaire": f"A{i}", "saison": "2627"} for i, (m, e) in enumerate(scores)]


def _match(cote=1.36, marque=3, n=4, n_ext=4, score=None):
    """L'équipe qui reçoit marque dans `marque` de ses `n` matchs à domicile."""
    H = [(1, 1)] * marque + [(0, 1)] * (n - marque)
    return {"match_id": "m1", "date": "2026-12-23", "heure_cameroun": "19:00", "coup_d_envoi_utc": "2026-12-23T18:00:00Z", "competition": "Pays : Ligue", "domicile": "Dom", "exterieur": "Ext", "score": score,
            "assemblage": {"saison_football_data": "2627", "equipe_dom": {"matchs": _serie(H, True)}, "equipe_ext": {"matchs": _serie([(1, 2)] * n_ext, False)}},
            "cotes_betpawa": {"btts": {"Oui": cote, "Non": 2.8}} if cote else {}}


def _T(d, e): return {"m1": {"dom": [5, d, 14], "ext": [3, e, 14]}}


@pytest.mark.parametrize("m,T", [(_match(), _T(20, 25)), (_match(cote=1.26), _T(20, 29)), (_match(cote=1.40, marque=4), _T(29, 20)), (_match(marque=9, n=12), {})])
def test_admis(m, T):
    e = DM.evaluer(m, None, P, T)
    assert e["paris"] == ["btts"] and all(c["passe"] for c in e["conditions"])


@pytest.mark.parametrize("m,T,cle", [(_match(cote=1.41), _T(20, 25), "cote"), (_match(cote=1.25), _T(20, 25), "cote"), (_match(cote=None), _T(20, 25), "cote"),
                                     (_match(marque=8, n=11), _T(20, 25), "domicile_marque"), (_match(), _T(20, 30), "ecart"), (_match(), _T(30, 20), "ecart")])
def test_refuse(m, T, cle):
    e = DM.evaluer(m, None, P, T)
    assert e["paris"] == [] and [c["cle"] for c in e["conditions"] if not c["passe"]] == [cle]


def test_moins_de_quatre_matchs_au_meme_lieu():
    assert DM.evaluer(_match(marque=3, n=3), None, P, _T(20, 25)) is None and DM.evaluer(_match(n_ext=3), None, P, _T(20, 25)) is None


def test_ecart_calcule_sans_tableau():
    C = DM.ecart(_match(marque=3, n=4), {})
    assert C["source"] == "calcul" and C["dom"]["points"] == 3 and C["ext"]["points"] == 0 and C["ecart_points"] == 3


def test_gel_avant_le_match_puis_reglement(tmp_path, monkeypatch):
    monkeypatch.setattr(DM, "tableaux", lambda chemin=None: _T(20, 25))
    j, p = tmp_path / "journal.jsonl", tmp_path / "pronostics.json"
    assert S.geler(AVANT, j, {"m1": _match()}, P, object(), cartes={}) == 1
    assert S.geler(AVANT, j, {"m1": _match()}, P, object(), cartes={}) == 0
    assert S.geler(datetime(2026, 12, 23, 19, tzinfo=timezone.utc), j, {"m1": _match(cote=1.30)}, P, object(), cartes={}) == 0      # match commencé
    d = S.page(AVANT, j, p, P)
    assert [m["cle"] for m in d["marches"]] == ["btts"] and len(d["a_venir"]) == 1 and d["bilan"]["tout"] == {"paris": 0}                # l'étude n'entre jamais dans le bilan réel
    assert S.resultats(j, {"m1": _match(score={"buts_dom": 2, "buts_ext": 1})}) == 1
    assert S.page(AVANT + timedelta(days=1), j, p, P)["bilan"]["tout"]["gagnes"] == 1


def test_etude_reproduite_et_pages_en_avant():
    E = json.load(open(os.path.join(M.RACINE, P["etude"]), encoding="utf-8"))
    assert (E["regle"]["gagnes"], E["regle"]["paris"]) == (96, 123) and E["regle"]["reussite"] > 0.7 > E["ecart_trop_grand"]["reussite"]
    for page in ("pronostics_pat.html", "pronostics_moteurs.html", "pronostics_scenarios.html"):
        h = open(os.path.join(M.RACINE, page), encoding="utf-8").read()
        assert h.count('id="adm-une"') == 1 and h.count('src="af-deux-marquent.js') == 1 and h.count('href="af-deux-marquent.css') == 1, page
