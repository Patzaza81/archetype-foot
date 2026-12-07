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


# ---------- combiné 1X et moins de 4,5 ----------
# Domicile : 1-0 chez lui (marque 1, encaisse 0, gagne tout) ; extérieur : 0-1 dehors (encaisse 1) ; moyenne de buts (1 + 0 + 0 + 1) / 2 = 1.
DOM_SOLIDE = _serie([(1, 0)] * 8, True)
EXT_SEC = _serie([(0, 1)] * 8, False)


def test_1x45_retenu_et_bornes():
    assert regle.evaluer_1x45(DOM_SOLIDE, EXT_SEC, JOUR, 1.45, 1.85, P)["statut"] == "retenu"
    assert regle.evaluer_1x45(DOM_SOLIDE, EXT_SEC, JOUR, 1.45, 1.70, P)["statut"] == "retenu"        # 1,70 inclus
    for c1, c25 in ((1.60, 1.85), (1.45, 1.69), (None, 1.85), (1.45, None)):                       # 1,60 exclu ; sans cote : aucun pari
        assert regle.evaluer_1x45(DOM_SOLIDE, EXT_SEC, JOUR, c1, c25, P)["statut"] == "ecarte"
    assert regle.evaluer_1x45(DOM_SOLIDE[:4], EXT_SEC, JOUR, 1.45, 1.85, P)["statut"] == "donnees_insuffisantes"


def test_1x45_match_trop_prolifique_et_defense():
    e = regle.evaluer_1x45(DOM_FORT, EXT_FAIBLE, JOUR, 1.25, 1.85, P)          # (3 + 0 + 1 + 2) / 2 = 3 buts de moyenne
    assert e["statut"] == "ecarte" and not e["conditions"]["moyenne_buts"] and e["moyenne_buts"] == pytest.approx(3.0)
    trop_fort = _serie([(2, 0)] * 8, True)                                    # marque 2 chez lui (il faut 1,7 ou moins)
    e = regle.evaluer_1x45(trop_fort, EXT_SEC, JOUR, 1.45, 1.85, P)
    assert e["statut"] == "ecarte" and [k for k, v in e["conditions"].items() if not v] == ["marques_domicile"]
    juste = _serie([(2, 0)] * 7 + [(1, 0)] * 3, True)                        # (14 + 3) / 10 = 1,7 : borne incluse
    assert regle.evaluer_1x45(juste, EXT_SEC, JOUR, 1.45, 1.85, P)["statut"] == "retenu"
    passoire = _serie([(1, 1)] * 2 + [(1, 0)] * 6, True)                     # gagne 75 %, encaisse 0,25 : passe ; puis 1-1 partout : encaisse 1
    assert regle.evaluer_1x45(passoire, EXT_SEC, JOUR, 1.45, 1.85, P)["conditions"]["encaisses_domicile"]
    passoire = _serie([(2, 1)] * 8, True)                                     # encaisse 1 chez lui (il faut 0,9 ou moins)
    e = regle.evaluer_1x45(passoire, _serie([(0, 2)] * 8, False), JOUR, 1.45, 1.85, P)
    assert not e["conditions"]["encaisses_domicile"] and e["conditions"]["ecart_encaisses"]


def test_anti_fuite_et_fenetre():
    # Un match le jour même (défaite 0-5) ne compte pas ; seuls les 12 derniers comptent (les 3 plus anciens, des défaites, sont ignorés).
    dom = _serie([(0, 4)] * 3 + [(3, 0)] * 12, True) + [{"date": JOUR, "domicile": True, "buts_marques": 0, "buts_encaisses": 5}]
    e = regle.evaluer(dom, EXT_FAIBLE, JOUR, 1.25, P)
    assert e["dom"]["n"] == 12 and e["dom"]["victoires"] == 1.0 and e["statut"] == "retenu"


def test_matchs_de_l_autre_lieu_ignores():
    dom = DOM_FORT + _serie([(0, 3)] * 8, False)               # ses matchs à l'extérieur (mauvais) n'entrent pas
    assert regle.evaluer(dom, EXT_FAIBLE, JOUR, 1.25, P)["statut"] == "retenu"


# ---------- journal gelé ----------

def _match(mid="m1", cote=1.25, ko="2026-12-06T18:00:00Z", h=None, a=None, dom=DOM_FORT, ext=EXT_FAIBLE, plus25=None, combo=None):
    cotes = {"1x2": {"1": cote}}
    if plus25:
        cotes["over_under_2.5"] = {"plus": plus25, "moins": 2.4}
    if combo:
        cotes["dc_total_4.5"] = {"1N|moins": combo, "1N|plus": 9.0}
    return {"id": f"archetype|{mid}", "match_id": mid, "jour": JOUR, "heure": "19:00", "coup_d_envoi_utc": ko, "competition": "Test : D1",
            "domicile": "Fort", "exterieur": "Faible", "dom_matchs": dom, "ext_matchs": ext, "h": h, "a": a, "cotes": cotes}


def _p15(mid="m1", cote=1.27, ko="2026-12-06T18:00:00Z"):
    """Fiche « plus de 1,5 » telle que la rend plus15.selection (sélection de l'onglet Catégories)."""
    return {"match_id": mid, "jour": JOUR, "heure": "19:00", "coup_d_envoi_utc": ko, "competition": "Test : D1", "domicile": "Fort", "exterieur": "Faible",
            "statut": "retenu", "cote": cote, "verdict": "TIENT", "categorie": {"seuil": 0.77}, "mesures": {}, "raisons": [], "derniers_matchs": {"dom": [], "ext": []}}


RIEN = ({}, {})
AVANT = datetime(2026, 12, 6, 10, 0, tzinfo=timezone.utc)
APRES = datetime(2026, 12, 6, 20, 0, tzinfo=timezone.utc)


def test_gel_avant_coup_d_envoi_seulement(tmp_path):
    j = tmp_path / "journal.jsonl"
    assert suivi.geler(AVANT, j, [_match()], plus15=RIEN) == 1
    assert suivi.geler(AVANT, j, [_match()], plus15=RIEN) == 0                # rien n'a changé : aucune ligne
    assert suivi.geler(APRES, j, [_match(cote=1.10)], plus15=RIEN) == 0       # après le coup d'envoi : jamais
    assert suivi.geler(AVANT, j, [_match(mid="m2", cote=1.80)], plus15=RIEN) == 0   # jamais retenu : rien n'est gelé
    assert suivi._lire(j)[0]["marche"] == "victoire_domicile"


def test_match_ecarte_avant_coup_d_envoi(tmp_path):
    j = tmp_path / "journal.jsonl"
    suivi.geler(AVANT, j, [_match()], plus15=RIEN)
    assert suivi.geler(AVANT + timedelta(hours=1), j, [_match(cote=1.50)], plus15=RIEN) == 1   # la cote monte : le match sort
    suivi.resultats(j, [_match(h=2, a=0)])
    lignes = suivi._lire(j)
    assert not [l for l in lignes if l["type"] == "resultat"]  # dernière décision avant le match = écarté : aucun pari réglé
    assert suivi.bilan(lignes)["tout"] == {"matchs": 0}


def test_resultats_et_bilan(tmp_path):
    j = tmp_path / "journal.jsonl"
    suivi.geler(AVANT, j, [_match("m1"), _match("m2", cote=1.30)], plus15=RIEN)
    assert suivi.resultats(j, [_match("m1", h=2, a=0), _match("m2", cote=1.30, h=1, a=1)]) == 2
    assert suivi.resultats(j, [_match("m1", h=2, a=0)]) == 0    # jamais réglé deux fois
    b = suivi.bilan(suivi._lire(j))["victoire_domicile"]
    assert b["matchs"] == 2 and b["gagnes"] == 1 and b["reussite"] == 0.5 and b["cote_moyenne"] == pytest.approx(1.275)


def test_plus15_gele_et_regle(tmp_path):
    j = tmp_path / "journal.jsonl"
    # m1 retenu pour les deux marchés, m3 pour le plus de 1,5 seulement, m4 évalué mais non retenu
    p15 = ({"m1": _p15("m1"), "m3": _p15("m3", 1.30)}, {"m1": 1.27, "m3": 1.30, "m4": 1.40})
    assert suivi.geler(AVANT, j, [_match("m1")], plus15=p15) == 3
    lignes = suivi._lire(j)
    assert sorted(suivi.cle_de(l) for l in lignes) == ["m1|plus_1_5", "m1|victoire_domicile", "m3|plus_1_5"]
    # 1-0 : victoire à domicile gagnée, plus de 1,5 perdu ; 1-1 : plus de 1,5 gagné
    assert suivi.resultats(j, [_match("m1", h=1, a=0), _match("m3", h=1, a=1)]) == 3
    b = suivi.bilan(suivi._lire(j))
    assert b["victoire_domicile"]["gagnes"] == 1 and b["plus_1_5"]["matchs"] == 2 and b["plus_1_5"]["gagnes"] == 1
    assert b["tout"]["matchs"] == 3 and b["tout"]["gagnes"] == 2


def test_plus15_sort_avant_coup_d_envoi(tmp_path):
    j = tmp_path / "journal.jsonl"
    suivi.geler(AVANT, j, [], plus15=({"m1": _p15("m1")}, {"m1": 1.27}))
    assert suivi.geler(AVANT + timedelta(hours=1), j, [], plus15=({}, {"m1": 1.22})) == 1      # l'onglet Catégories ne le retient plus
    assert suivi.geler(AVANT + timedelta(hours=2), j, [], plus15=({}, {"m1": 1.22})) == 0      # déjà écarté : rien de plus
    assert suivi.geler(AVANT + timedelta(hours=3), j, [], plus15=({}, {"m9": 1.22})) == 0      # jamais retenu : rien
    suivi.resultats(j, [_match("m1", h=3, a=0)])
    assert suivi.bilan(suivi._lire(j))["plus_1_5"] == {"matchs": 0}


def test_cote_minimale_du_combine():
    assert "un_x_plus15" not in P and "dc_plus_1_5" not in suivi.MARCHES          # 1X +1,5 retiré le 07/12/2026
    assert P["un_x_moins45"]["cote_combine_min"] == 1.26
    e = regle.evaluer_1x45(DOM_SOLIDE, EXT_SEC, JOUR, 1.45, 1.85, P)
    assert regle.exiger_cote_combine(e, 1.26, 1.26)["statut"] == "retenu"          # 1,26 inclus
    x = regle.exiger_cote_combine(e, 1.25, 1.26)
    assert x["statut"] == "ecarte" and "1.26 ou plus" in x["raisons"][-1]
    x = regle.exiger_cote_combine(e, None, 1.26)
    assert x["statut"] == "ecarte" and not x["conditions"]["cote_combine"] and "combiné" in x["raisons"][-1]
    m = lambda c: _match("m1", cote=1.45, plus25=1.85, dom=DOM_SOLIDE, ext=EXT_SEC, combo=c)   # en production
    assert suivi.evaluer_combine(m(1.25), "dc_moins_4_5", P)["statut"] == "ecarte"
    assert suivi.evaluer_combine(m(1.26), "dc_moins_4_5", P)["statut"] == "retenu"
    assert suivi.evaluer_combine(m(None), "dc_moins_4_5", P)["statut"] == "ecarte"


def test_1x45_gele_et_regle(tmp_path):
    j = tmp_path / "journal.jsonl"
    m = _match("m1", cote=1.45, plus25=1.85, dom=DOM_SOLIDE, ext=EXT_SEC)
    m["cotes"]["dc_total_4.5"] = {"1N|moins": 1.27, "1N|plus": 9.0}
    sans = _match("m2", cote=1.45, plus25=1.85, dom=DOM_SOLIDE, ext=EXT_SEC)                   # pas de cote du combiné : pas retenu
    assert suivi.geler(AVANT, j, [m, sans], plus15=RIEN) == 1
    l = suivi._lire(j)[0]
    assert suivi.cle_de(l) == "m1|dc_moins_4_5" and l["fiche"]["cote"] == 1.27 and l["version"] == P["un_x_moins45"]["version"]
    assert suivi.resultats(j, [{**m, "h": 3, "a": 2}]) == 1                    # 5 buts : perdu
    b = suivi.bilan(suivi._lire(j))["dc_moins_4_5"]
    assert b["matchs"] == 1 and b["gagnes"] == 0


def test_carte_analyse_verdict_jointe(tmp_path):
    j = tmp_path / "journal.jsonl"
    pari = {"marche": "1", "libelle": "Fort gagne", "cote": 1.25, "reussite_dom": [8, 8], "reussite_ext": [8, 8], "taux": 1.0, "verdict": "TIENT", "lecture_xg": "le xG confirme"}
    cartes = {"m1": {"equipes": {"dom": {"n": 8}}, "buts_attendus": [2.1, 0.8], "xg_source": "réel", "derniers_matchs": {"h2h": []}, "paris": {"victoire_domicile": pari}}}
    suivi.geler(AVANT, j, [_match("m1")], plus15=({}, {}, cartes))
    f = suivi._lire(j)[0]["fiche"]
    assert f["pari"] == pari and f["vf"]["buts_attendus"] == [2.1, 0.8] and "paris" not in f["vf"]


def test_ancienne_ligne_sans_marche():
    assert suivi.marche_de({"match_id": "x"}) == "victoire_domicile" and suivi.cle_de({"match_id": "x"}) == "x|victoire_domicile"


def test_page(tmp_path):
    j, s = tmp_path / "journal.jsonl", tmp_path / "pronostics.json"
    suivi.geler(AVANT, j, [_match("m1"), _match("m2", ko="2026-12-07T18:00:00Z")], plus15=({"m2": _p15("m2", ko="2026-12-07T18:00:00Z")}, {"m2": 1.27}))
    suivi.resultats(j, [_match("m1", h=3, a=1)])
    out = suivi.page(APRES, j, s, tmp_path / "absent.json")
    assert [(f["match_id"], f["marche"]) for f in out["a_venir"]] == [("m2", "victoire_domicile"), ("m2", "plus_1_5")]
    assert out["reglees"][0]["resultat"] == "WIN" and out["etude"] is None
    assert [o["cle"] for o in out["onglets"]] == ["tout", "victoire_domicile", "plus_1_5", "dc_moins_4_5", "double_chance_1x"]
    assert json.loads(s.read_text(encoding="utf-8"))["bilan"]["victoire_domicile"]["matchs"] == 1


# ---------- étude ----------

def test_etude_sur_snapshot_minimal(tmp_path):
    raw = tmp_path / "2122" / "raw"
    raw.mkdir(parents=True)
    lignes = ["Div,Date,HomeTeam,AwayTeam,FTHG,FTAG,FTR,AvgH,Avg>2.5"]
    for i in range(6):                                         # 6 matchs d'historique : A fort chez lui, B faible dehors
        lignes.append(f"T1,0{i + 1}/08/2021,A,X{i},3,0,H,1.2,1.5")
        lignes.append(f"T1,0{i + 1}/08/2021,Y{i},B,2,1,H,1.5,1.7")
    lignes.append("T1,20/08/2021,A,B,2,0,H,1.20,1.55")        # retenu (victoire domicile), gagné
    lignes.append("T1,21/08/2021,A,Z,1,1,D,1.20")             # Z sans historique : non jugeable
    (raw / "T1.csv").write_text("\n".join(lignes), encoding="latin1")
    ms = etude.matchs_evalues(P, tmp_path, ["2122"])
    ret = [m for m in ms if m["retenu"]]
    assert len(ret) == 1 and ret[0]["domicile"] == "A" and ret[0]["exterieur"] == "B" and ret[0]["gagne"]
    assert ret[0]["gagne_1x45"] and "un_x_plus15" not in etude.etude(P, tmp_path)
    assert ret[0]["mes"]["dom_marques"] == pytest.approx(3.0) and ret[0]["mes"]["n_ext"] == 6
    r = etude.etude_regle(ms, P, "double_chance_1x")
    assert r["etapes"][0]["n"] == len(ms) and r["etapes"][-1]["n"] == 0       # A ne fait jamais nul chez lui
    assert "un_x_moins45" in P and etude.etude_1x45(ms, P)["etapes"][0]["n"] == len(ms)
    assert all(m["date"] != "2021-08-21" for m in ms)


def test_carte_qui_arrive_apres_le_gel(tmp_path):
    j = tmp_path / "journal.jsonl"
    cartes = {"m1": {"equipes": {}, "buts_attendus": None, "xg_source": None, "derniers_matchs": {}, "paris": {}}}
    assert suivi.geler(AVANT, j, [_match("m1")], plus15=RIEN) == 1
    assert suivi.geler(AVANT, j, [_match("m1")], plus15=({}, {}, cartes)) == 1     # même décision, la carte d'Analyse Verdict s'ajoute
    assert suivi.geler(AVANT, j, [_match("m1")], plus15=({}, {}, cartes)) == 0
    assert suivi.geler(AVANT, j, [_match("m1")], plus15=RIEN) == 0                 # carte momentanément absente : rien de plus


def test_cote_estimee_des_combines():
    from moteur_elites import cotes_estimees as CE
    c45 = CE.cote_estimee("dc_moins_4_5", 1.5, 4.0, 6.5, 1.8, 2.0)
    c15 = CE.cote_estimee("dc_plus_1_5", 1.5, 4.0, 6.5, 1.8, 2.0)
    assert 1.15 < c45 < 1.40 and 1.15 < c15 < 1.45
    assert CE.cote_estimee("dc_plus_1_5", 1.2, 6.5, 13, 1.5, 2.5) < c15          # favori plus net : combiné moins payé
    assert CE.cote_estimee("dc_plus_1_5", None, 4.0, 5.0) is None


# ---------- marché à règle de conditions : 1X (X2 et moins de 3,5 retirés le 07/12/2026) ----------

def test_mesures():
    dom = _serie([(1, 1)] * 6 + [(2, 0)] * 2 + [(0, 1)] * 2, True)          # 10 matchs : 6 nuls, 2 victoires 2-0, 2 défaites
    ext = _serie([(2, 1)] * 4 + [(0, 0)] * 4, False)
    m = regle.mesures(dom, ext, JOUR, 12, [1.5, 4.0, 6.0], [1.8, 2.0])
    assert m["n_dom"] == 10 and m["n_ext"] == 8
    assert m["dom_nuls"] == pytest.approx(0.6) and m["dom_2_buts_marques"] == pytest.approx(0.2) and m["dom_sans_marquer"] == pytest.approx(0.2)
    assert m["ext_marques"] == pytest.approx(1.0) and m["ext_victoires"] == pytest.approx(0.5) and m["ext_cages_inviolees"] == pytest.approx(0.5)
    s = 1 / 1.5 + 1 / 4.0 + 1 / 6.0
    assert m["proba_nul"] == pytest.approx(0.25 / s) and m["proba_plus_2_5"] == pytest.approx((1 / 1.8) / (1 / 1.8 + 1 / 2.0))
    assert regle.mesures(dom, ext, JOUR, 12)["proba_nul"] is None


def test_regle_1x_bornes():
    q = P["marches_regles"]["double_chance_1x"]
    assert q["cote"] == ["handicap_0.5", "domicile"] and q["cote_min"] == 1.26
    nuls = _serie([(1, 1)] * 5 + [(1, 0)] * 5, True)                         # 50 % de nuls chez elle
    peu = _serie([(1, 1)] * 4 + [(1, 0)] * 6, True)                          # 40 % : sous 43 %
    mes = lambda d: regle.mesures(d, EXT_FAIBLE, JOUR, 12, [1.6, 3.8, 5.0], [2.0, 1.8])
    assert regle.evaluer_regle(mes(nuls), 1.26, q, P)["statut"] == "retenu"           # bornes de cote incluses
    assert regle.evaluer_regle(mes(nuls), 1.29, q, P)["statut"] == "retenu"
    for c in (1.25, 1.30, None):
        e = regle.evaluer_regle(mes(nuls), c, q, P)
        assert e["statut"] == "ecarte" and not e["conditions"]["cote"]
    e = regle.evaluer_regle(mes(peu), 1.27, q, P)
    assert e["statut"] == "ecarte" and not e["conditions"]["dom_nuls"] and "43 % ou plus" in e["raisons"][0]
    assert regle.evaluer_regle(mes(nuls[:4]), 1.27, q, P)["statut"] == "donnees_insuffisantes"


def test_regles_gelees_et_reglees(tmp_path):
    j = tmp_path / "journal.jsonl"
    nuls = _serie([(1, 1)] * 3 + [(2, 2)] * 2 + [(2, 0)] * 2 + [(1, 0)] * 3, True)   # 50 % de nuls, 2 buts ou plus marqués dans 40 %
    ext35 = _serie([(2, 2)] * 6 + [(1, 0)] * 2, False)                      # marque 1,75 dehors, y gagne 25 %
    m = _match("m1", cote=1.9, dom=nuls, ext=ext35)
    m["cotes"].update({"handicap_0.5": {"domicile": 1.27, "exterieur": 3.4}, "over_under_3.5": {"moins": 1.28, "plus": 3.5},
                       "double_chance": {"N2": 1.30, "1N": 1.28, "12": 1.3}, "1x2": {"1": 1.9, "N": 3.0, "2": 4.5}})
    sans = _match("m2", cote=1.9, dom=nuls, ext=ext35)                       # aucune de ces cotes : rien n'est retenu
    assert suivi.geler(AVANT, j, [m, sans], plus15=RIEN) == 1                 # X2 et moins de 3,5 retirés : leurs cotes ne font plus rien geler
    f = {suivi.cle_de(l): l for l in suivi._lire(j)}
    assert set(f) == {"m1|double_chance_1x"}
    assert f["m1|double_chance_1x"]["fiche"]["cote"] == 1.27 and f["m1|double_chance_1x"]["version"] == P["marches_regles"]["double_chance_1x"]["version"]
    assert suivi.geler(AVANT, j, [m, sans], plus15=RIEN) == 0
    retire = {**f["m1|double_chance_1x"], "marche": "moins_3_5"}            # ligne gelée d'un marché retiré depuis : écrite, mais ignorée
    with j.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(retire, ensure_ascii=False) + "\n")
    assert [suivi.cle_de(l) for l in suivi._lire(j)] == ["m1|double_chance_1x"]
    assert suivi.resultats(j, [{**m, "h": 2, "a": 2}]) == 1                   # 2-2 : 1X gagné
    b = suivi.bilan(suivi._lire(j))
    assert b["double_chance_1x"]["gagnes"] == 1 and "moins_3_5" not in b and "double_chance_x2" not in b
    out = suivi.page(AVANT, j, tmp_path / "page.json", tmp_path / "etude.json")
    assert [x["marche"] for x in out["a_venir"] + out["en_cours"] + out["reglees"]] == ["double_chance_1x"]   # la page ne montre que le 1X


def test_cote_estimee_des_marches_regles():
    from moteur_elites import cotes_estimees as CE
    c1x = CE.cote_estimee("double_chance_1x", 1.9, 3.6, 4.2, 1.9, 1.95)
    assert 1.15 < c1x < 1.40 and c1x < CE.cote_estimee("double_chance_1x", 4.2, 3.6, 1.9, 1.9, 1.95)   # plus bas quand l'équipe qui reçoit est favorite
    assert set(CE.CALAGE) == {"double_chance_1x"}
