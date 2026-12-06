"""Tests du moteur Élites : la règle (cas qui passent, qui échouent, bornes, anti-fuite), le journal gelé et l'étude."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pytest

from moteur_elites import etude, regle, suivi

P = regle.charger_parametres()


def _serie(scores, domicile, debut="2026-05-01"):
    d0 = datetime.fromisoformat(debut)
    return [{"date": (d0 + timedelta(days=7 * i)).strftime("%Y-%m-%d"), "domicile": domicile, "buts_marques": m, "buts_encaisses": e,
             "adversaire": f"Adv {i}"} for i, (m, e) in enumerate(scores)]


# Domicile : 3 marqués, 0 encaissé, 8 victoires sur 8 ; extérieur : 1 marqué, 2 encaissés.
DOM_FORT = _serie([(3, 0)] * 8, True)
EXT_FAIBLE = _serie([(1, 2)] * 8, False)
JOUR = "2026-12-06"


def test_retenu():
    e = regle.evaluer(DOM_FORT, EXT_FAIBLE, JOUR, 1.25, P)
    assert e["statut"] == "retenu" and e["profil"] and e["raisons"] == []
    assert e["ecart_marques"] == pytest.approx(2.0) and e["ecart_encaisses"] == pytest.approx(-2.0)


def test_donnees_insuffisantes():
    e = regle.evaluer(DOM_FORT[:4], EXT_FAIBLE, JOUR, 1.25, P)
    assert e["statut"] == "donnees_insuffisantes"


@pytest.mark.parametrize("cote", [1.40, 1.55, None])
def test_cote_refusee(cote):
    e = regle.evaluer(DOM_FORT, EXT_FAIBLE, JOUR, cote, P)
    assert e["statut"] == "ecarte" and e["profil"] and not e["conditions"]["cote"]


def test_ecart_marques_insuffisant():
    ext = _serie([(2, 2)] * 8, False)                          # écart marqués +1,0
    e = regle.evaluer(DOM_FORT, ext, JOUR, 1.25, P)
    assert e["statut"] == "ecarte" and not e["conditions"]["ecart_marques"] and not e["profil"]


def test_ecart_encaisses_insuffisant():
    ext = _serie([(0, 0)] * 8, False)                          # écart encaissés 0
    e = regle.evaluer(DOM_FORT, ext, JOUR, 1.25, P)
    assert e["statut"] == "ecarte" and not e["conditions"]["ecart_encaisses"]


def test_victoires_domicile_insuffisantes():
    # 5 victoires sur 8 (62,5 %) avec de gros scores : bonnes moyennes, mais trop peu de victoires
    dom = _serie([(6, 0)] * 5 + [(0, 0)] * 3, True)
    e = regle.evaluer(dom, EXT_FAIBLE, JOUR, 1.25, P)
    assert e["profil"] and not e["conditions"]["victoires_domicile"] and e["statut"] == "ecarte"


def test_bornes_incluses():
    # Fenêtre portée à 20 pour viser les bornes exactes : écart marqués +1,10, écart encaissés −0,50, victoires 65 %, cote 1,39.
    p = {**P, "fenetre": 20}
    dom = _serie([(2, 0)] * 13 + [(1, 1)] * 7, True)           # marqués 1,65 ; encaissés 0,35 ; victoires 0,65
    ext = _serie([(1, 1)] * 11 + [(0, 1)] * 6 + [(0, 0)] * 3, False)   # marqués 0,55 ; encaissés 0,85
    e = regle.evaluer(dom, ext, JOUR, 1.39, p)
    assert e["ecart_marques"] == pytest.approx(1.10) and e["ecart_encaisses"] == pytest.approx(-0.50) and e["dom"]["victoires"] == pytest.approx(0.65)
    assert e["statut"] == "retenu"
    ext_juste_au_dessus = _serie([(1, 1)] * 11 + [(0, 1)] * 5 + [(0, 0)] * 4, False)   # encaissés 0,80 → écart −0,45
    assert regle.evaluer(dom, ext_juste_au_dessus, JOUR, 1.39, p)["statut"] == "ecarte"


def test_anti_fuite_et_fenetre():
    # Un match le jour même (défaite 0-5) ne compte pas ; seuls les 12 derniers comptent (les 3 plus anciens, des défaites, sont ignorés).
    dom = _serie([(0, 4)] * 3 + [(3, 0)] * 12, True) + [{"date": JOUR, "domicile": True, "buts_marques": 0, "buts_encaisses": 5}]
    e = regle.evaluer(dom, EXT_FAIBLE, JOUR, 1.25, P)
    assert e["dom"]["n"] == 12 and e["dom"]["victoires"] == 1.0 and e["statut"] == "retenu"


def test_matchs_de_l_autre_lieu_ignores():
    dom = DOM_FORT + _serie([(0, 3)] * 8, False)               # ses matchs à l'extérieur (mauvais) n'entrent pas
    assert regle.evaluer(dom, EXT_FAIBLE, JOUR, 1.25, P)["statut"] == "retenu"


# ---------- journal gelé ----------

def _match(mid="m1", cote=1.25, ko="2026-12-06T18:00:00Z", h=None, a=None, dom=DOM_FORT, ext=EXT_FAIBLE):
    return {"id": f"archetype|{mid}", "match_id": mid, "jour": JOUR, "heure": "19:00", "coup_d_envoi_utc": ko, "competition": "Test : D1",
            "domicile": "Fort", "exterieur": "Faible", "dom_matchs": dom, "ext_matchs": ext, "h": h, "a": a, "cotes": {"1x2": {"1": cote}}}


AVANT = datetime(2026, 12, 6, 10, 0, tzinfo=timezone.utc)
APRES = datetime(2026, 12, 6, 20, 0, tzinfo=timezone.utc)


def test_gel_avant_coup_d_envoi_seulement(tmp_path):
    j = tmp_path / "journal.jsonl"
    assert suivi.geler(AVANT, j, [_match()]) == 1
    assert suivi.geler(AVANT, j, [_match()]) == 0                # rien n'a changé : aucune ligne
    assert suivi.geler(APRES, j, [_match(cote=1.10)]) == 0       # après le coup d'envoi : jamais
    assert suivi.geler(AVANT, j, [_match(mid="m2", cote=1.80)]) == 0   # jamais retenu : rien n'est gelé


def test_match_ecarte_avant_coup_d_envoi(tmp_path):
    j = tmp_path / "journal.jsonl"
    suivi.geler(AVANT, j, [_match()])
    assert suivi.geler(AVANT + timedelta(hours=1), j, [_match(cote=1.50)]) == 1   # la cote monte : le match sort
    suivi.resultats(j, [_match(h=2, a=0)])
    lignes = suivi._lire(j)
    assert not [l for l in lignes if l["type"] == "resultat"]  # dernière décision avant le match = écarté : aucun pari réglé
    assert suivi.bilan(lignes) == {"matchs": 0}


def test_resultats_et_bilan(tmp_path):
    j = tmp_path / "journal.jsonl"
    suivi.geler(AVANT, j, [_match("m1"), _match("m2", cote=1.30)])
    assert suivi.resultats(j, [_match("m1", h=2, a=0), _match("m2", cote=1.30, h=1, a=1)]) == 2
    assert suivi.resultats(j, [_match("m1", h=2, a=0)]) == 0    # jamais réglé deux fois
    b = suivi.bilan(suivi._lire(j))
    assert b["matchs"] == 2 and b["gagnes"] == 1 and b["reussite"] == 0.5 and b["cote_moyenne"] == pytest.approx(1.275)


def test_page(tmp_path):
    j, s = tmp_path / "journal.jsonl", tmp_path / "pronostics.json"
    suivi.geler(AVANT, j, [_match("m1"), _match("m2", ko="2026-12-07T18:00:00Z")])
    suivi.resultats(j, [_match("m1", h=3, a=1)])
    out = suivi.page(APRES, j, s, tmp_path / "absent.json")
    assert [f["match_id"] for f in out["a_venir"]] == ["m2"]
    assert out["reglees"][0]["resultat"] == "WIN" and out["etude"] is None
    assert json.loads(s.read_text(encoding="utf-8"))["bilan"]["matchs"] == 1


# ---------- étude ----------

def test_etude_sur_snapshot_minimal(tmp_path):
    raw = tmp_path / "2122" / "raw"
    raw.mkdir(parents=True)
    lignes = ["Div,Date,HomeTeam,AwayTeam,FTHG,FTAG,FTR,AvgH"]
    for i in range(6):                                         # 6 matchs d'historique : A fort chez lui, B faible dehors
        lignes.append(f"T1,0{i + 1}/08/2021,A,X{i},3,0,H,1.2")
        lignes.append(f"T1,0{i + 1}/08/2021,Y{i},B,2,1,H,1.5")
    lignes.append("T1,20/08/2021,A,B,2,0,H,1.20")             # retenu, gagné
    lignes.append("T1,21/08/2021,A,Z,1,1,D,1.20")             # Z sans historique : non jugeable
    (raw / "T1.csv").write_text("\n".join(lignes), encoding="latin1")
    ms = etude.matchs_evalues(P, tmp_path, ["2122"])
    ret = [m for m in ms if m["retenu"]]
    assert len(ret) == 1 and ret[0]["domicile"] == "A" and ret[0]["exterieur"] == "B" and ret[0]["gagne"]
    assert all(m["date"] != "2021-08-21" for m in ms)
