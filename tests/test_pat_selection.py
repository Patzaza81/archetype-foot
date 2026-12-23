"""Tests de Pat sélection (matrice des profils de Patrick, 12/12/2026) : profil de la carte, matchs du même profil, seuil de 70 %,
cote d'admission 1,26, anti-fuite (matchs passés seulement, même jour exclu), journal gelé avant le coup d'envoi, résultats, bilan, page."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pytest

from pat_selection import matrice as M, suivi as S

P = {**M.charger(), "medianes": {"dom_marque": 1.4, "dom_encaisse": 1.1, "ext_marque": 1.1, "ext_encaisse": 1.4, "dom_points": 1.6, "ext_points": 1.1}}
MAINTENANT = datetime(2026, 12, 12, 7, 0, tzinfo=timezone.utc)


def _ligne(date, nh, hbm, hbe, na, abm, abe, bd, be, div="D2", hpts=18, apts=0):
    return [date, div, f"H{date}", f"A{date}", nh, hbm, hbe, na, abm, abe, bd, be, hpts, apts]


def _serie(scores, domicile, debut="2026-09-01"):
    d0 = datetime.fromisoformat(debut)
    return [{"date": (d0 + timedelta(days=7 * i)).strftime("%Y-%m-%d"), "domicile": domicile, "buts_marques": m, "buts_encaisses": e,
             "adversaire": f"Adv {i}", "saison": "2627"} for i, (m, e) in enumerate(scores)]


def _match(mid="m1", dom=((3, 0),) * 6, ext=((0, 3),) * 6, ko="2026-12-12T12:00:00Z", score=None, cotes=None):
    return {"match_id": mid, "date": ko[:10], "heure_cameroun": "13:00", "coup_d_envoi_utc": ko, "competition": "Allemagne : 2. Bundesliga",
            "domicile": "Hertha BSC", "exterieur": "Darmstadt", "score": score,
            "assemblage": {"saison_football_data": "2627", "equipe_dom": {"matchs": _serie(dom, True)}, "equipe_ext": {"matchs": _serie(ext, False)}},
            "cotes_betpawa": cotes if cotes is not None else {"1x2": {"1": 1.31, "N": 5.8, "2": 8.0}, "dc_total_4.5": {"1N|moins": 1.52, "1N|plus": 3.6},
                                                              "double_chance": {"1N": 1.11, "N2": 3.0, "12": 1.16}, "over_under_1.5": {"plus": 1.10}}}


# ---------- profil ----------
def test_arrondi_comme_la_carte():
    assert M.arrondi(21, 8) == 2.6 and M.arrondi(17, 6) == 2.8 and M.arrondi(4, 6) == 0.7 and M.arrondi(15, 7) == 2.1
    assert M.arrondi(5, 4) == 1.3 and M.arrondi(1, 4) == 0.3          # demi supérieur, comme toFixed(1) : 1,25 -> 1,3


def test_conditions_suivent_la_mediane():
    C = M.conditions({"dom_marque": 2.5, "dom_encaisse": 0.7, "ext_marque": 0.2, "ext_encaisse": 2.8, "dom_points": 3.0, "ext_points": 0.0}, P["medianes"])
    assert [(c["mesure"], c["sens"], c["valeur"]) for c in C] == [("dom_marque", ">=", 2.5), ("dom_encaisse", "<=", 0.7),
                                                                ("ext_marque", "<=", 0.2), ("ext_encaisse", ">=", 2.8),
                                                                ("dom_points", ">=", 3.0), ("ext_points", "<=", 0.0)]
    C = M.conditions({"dom_marque": 1.0, "dom_encaisse": 1.5, "ext_marque": 1.4, "ext_encaisse": 1.0, "dom_points": 0.8, "ext_points": 1.9}, P["medianes"])
    assert [c["sens"] for c in C] == ["<=", ">=", ">=", "<=", "<=", ">="]


def test_points_par_match():
    assert M.points([(2, 0), (1, 1), (0, 3)]) == 4
    assert M.profil(7, 15, 6, 7, 5, 18, M.points([(1, 0)] * 5 + [(1, 1)] * 2), M.points([(1, 0)] * 2 + [(0, 2)] * 5))["dom_points"] == 2.4   # Madura
    assert M.profil(7, 15, 6, 7, 5, 18, 17, 6)["ext_points"] == 0.9                                                                   # Isenmulang


def test_lignes_saison_fenetre_et_meme_jour():
    ms = [{"date": f"2026-08-{j:02d}", "domicile": "X", "exterieur": f"Y{j}", "h": 2, "a": 0} for j in range(1, 14)]
    ms.insert(1, {"date": "2026-08-01", "domicile": "X", "exterieur": "Z", "h": 9, "a": 9})          # même jour que le premier match
    L = M.lignes_saison(ms, "D2", fenetre=10)
    assert L[0][4:7] == [0, 0, 0] and L[1][4:7] == [0, 0, 0]          # les matchs du même jour ne se voient pas
    assert L[2][4:7] == [2, 11, 9] and L[2][12] == 4                   # les deux matchs du 1er août, vus le 2 (victoire 3 + nul 1)
    assert L[-1][4:7] == [10, 20, 0] and L[-1][12] == 30               # 10 derniers seulement (le 9-9 du 1er août est sorti)


# ---------- étude ----------
def _lignes(j):
    """Lignes du journal, quel que soit son fichier (un fichier par mois depuis le 14/12/2026)."""
    return S._lire(j)


def _hist(lignes):
    return M.Historique(lignes, P["n_min"])


def test_etude_seuil_strict_et_anti_fuite():
    L = [_ligne(f"2025-0{i % 9 + 1}-01", 6, 15, 3, 6, 1, 17, *sc) for i, sc in enumerate([(1, 0)] * 7 + [(0, 1)] * 3)]  # 70 % de victoires
    L.append(_ligne("2026-12-12", 6, 15, 3, 6, 1, 17, 0, 5))          # le jour même : jamais compté
    L.append(_ligne("2025-01-01", 4, 10, 2, 6, 1, 17, 0, 5))          # moins de 5 matchs au même lieu : hors base
    L.append(_ligne("2025-01-01", 6, 6, 3, 6, 1, 17, 0, 5))           # domicile qui marque 1,0 : hors profil (>= 2,5)
    L.append(_ligne("2025-01-01", 6, 15, 3, 6, 1, 17, 0, 5, hpts=12))  # domicile à 2,0 points par match : hors profil (>= 3,0)
    E = M.etude({"dom_marque": 2.5, "dom_encaisse": 0.5, "ext_marque": 0.2, "ext_encaisse": 2.8, "dom_points": 3.0, "ext_points": 0.0}, _hist(L), "2026-12-12", P)
    assert E["matchs"] == 10
    v = next(r for r in E["marches"] if r["marche"] == "victoire_dom")
    assert (v["reussis"], v["taux"], v["retenu"]) == (7, 0.7, False)  # 70 % ne DÉPASSE pas 70 %
    x1 = next(r for r in E["marches"] if r["marche"] == "x1_moins45")
    assert x1["retenu"] is False and next(r for r in E["marches"] if r["marche"] == "dc_x2")["taux"] == 0.3


def test_evaluer_profil_de_la_carte_et_admission():
    L = [_ligne("2025-03-01", 6, 18, 0, 6, 0, 18, 1, 0)]               # Trabzonspor–Eyüpspor : 1-0
    e = M.evaluer(_match(), _hist(L), P)
    assert e["profil"] == {"dom_marque": 3.0, "dom_encaisse": 0.0, "ext_marque": 0.0, "ext_encaisse": 3.0, "dom_points": 3.0, "ext_points": 0.0} and e["matchs"] == 1
    assert e["paris"] == ["victoire_dom", "x1_moins45"]               # X1 retenu (100 %) mais coté 1,11 : non admis
    dc = next(r for r in e["marches"] if r["marche"] == "dc_x1")
    assert dc["retenu"] and not dc["admis"] and dc["cote"] == 1.11
    assert next(r for r in e["marches"] if r["marche"] == "plus15")["taux"] == 0.0


def test_evaluer_trop_peu_de_matchs():
    assert M.evaluer(_match(dom=((3, 0),) * 4), _hist([]), P) is None


def test_libelles_et_resultats_des_marches():
    assert len(M.MARCHES) == 10 and len({k for k, _, _, _ in M.MARCHES}) == 10
    cas = {"victoire_dom": (1, 0), "x1_plus15": (1, 1), "x1_moins45": (2, 2), "plus25": (2, 1), "plus15": (0, 2), "dc_x1": (0, 0),
           "dc_x2": (0, 1), "btts": (1, 1), "dom_plus15": (2, 3), "ext_plus15": (0, 2)}
    for k, (h, a) in cas.items():
        assert M.gagne(k, h, a), k
    assert not M.gagne("x1_moins45", 3, 2) and not M.gagne("x1_plus15", 1, 0) and not M.gagne("btts", 2, 0)


def test_base_figee_lisible():
    L = M.lire_base()
    assert len(L) > 150000 and all(len(l) == 14 for l in L[:100])
    assert P["base"]["premier"].startswith("2005") and set(P["medianes"]) == {k for k, _ in M.MESURES}


# ---------- journal gelé, résultats, bilan, page ----------
def _arch(**kw):
    x = _match(**kw)
    return {x["match_id"]: x}


def test_geler_resultats_bilan_page(tmp_path):
    j = tmp_path / "journal.jsonl"
    H = _hist([_ligne("2025-03-01", 6, 18, 0, 6, 0, 18, 1, 0)])
    assert S.geler(MAINTENANT, j, _arch(), P, H, cartes={}) == 1
    assert S.geler(MAINTENANT, j, _arch(), P, H, cartes={}) == 0      # même décision : rien de nouveau
    l = _lignes(j)[0]
    assert [p["marche"] for p in l["fiche"]["paris"]] == ["victoire_dom", "x1_moins45"] and l["gele_le"] < l["fiche"]["coup_d_envoi_utc"]
    # la cote bouge avant le coup d'envoi : nouvelle ligne, la dernière compte
    c = _match()["cotes_betpawa"]; c["1x2"]["1"] = 1.35
    assert S.geler(MAINTENANT + timedelta(hours=1), j, _arch(cotes=c), P, H, cartes={}) == 1
    # après le coup d'envoi : plus rien n'est gelé
    assert S.geler(MAINTENANT + timedelta(hours=6), j, _arch(cotes={**c, "1x2": {"1": 1.5}}), P, H, cartes={}) == 0
    assert S.resultats(j, _arch(score={"buts_dom": 2, "buts_ext": 2})) == 1
    assert S.resultats(j, _arch(score={"buts_dom": 2, "buts_ext": 2})) == 0
    b = S.bilan(S._lire(j))
    assert b["tout"]["paris"] == 2 and b["tout"]["matchs"] == 1 and b["tout"]["gagnes"] == 1           # nul 2-2 : X1-4,5 gagné, victoire perdue
    assert b["par_marche"]["victoire_dom"]["gagnes"] == 0 and b["par_marche"]["x1_moins45"]["cote_moyenne"] == 1.52
    pg = S.page(MAINTENANT + timedelta(hours=8), j, tmp_path / "p.json")
    assert len(pg["reglees"]) == 1 and pg["reglees"][0]["score"] == [2, 2]
    assert [p["resultat"] for p in pg["reglees"][0]["paris"]] == ["LOSS", "WIN"] and pg["reglees"][0]["paris"][0]["cote"] == 1.35
    assert json.loads((tmp_path / "p.json").read_text())["parametres"]["cote_min"] == 1.26


def test_gel_apres_coup_d_envoi_ignore(tmp_path):
    j = tmp_path / "journal.jsonl"
    S._ajouter(j, [{"type": "pronostic", "match_id": "m1", "gele_le": "2026-12-12T12:30:00+00:00",
                    "fiche": {**S.fiche(_match(), {**M.evaluer(_match(), _hist([_ligne("2025-03-01", 6, 18, 0, 6, 0, 18, 1, 0)]), P)}), "jour": "2026-12-12"}}])
    assert S.derniers_pronostics(S._lire(j)) == {}
    assert S.resultats(j, _arch(score={"buts_dom": 1, "buts_ext": 0})) == 0


def test_match_jamais_retenu_pas_gele(tmp_path):
    j = tmp_path / "journal.jsonl"
    assert S.geler(MAINTENANT, j, _arch(), P, _hist([]), cartes={}) == 0        # aucun match passé au même profil : aucun pari
    assert not S.fichiers(j)


def test_page_html_et_js():
    import pathlib
    racine = pathlib.Path(M.RACINE)
    h = (racine / "pronostics_pat.html").read_text(encoding="utf-8")
    assert "archetype_pat.js" in h and 'id="pt-avenir"' in h and 'href="pronostics_pat.html" aria-current="page"' in h
    for page in ("index.html", "pronostics_verif.html", "pronostics_sigma.html", "selector.html"):
        assert 'href="pronostics_pat.html"' in (racine / page).read_text(encoding="utf-8"), page


def test_tous_les_matchs_et_marque_categories(tmp_path):
    """Patrick, 12/12/2026 : tous les matchs ; ceux de l'onglet Catégories sont marqués et ont leur propre bilan."""
    j = tmp_path / "journal.jsonl"
    H = _hist([_ligne("2025-03-01", 6, 18, 0, 6, 0, 18, 1, 0)])
    assert S.geler(MAINTENANT, j, _arch(), P, H, cartes={"m1": {"equipes": {"dom": {}}}}, categories=set()) == 1   # hors Catégories : gelé aussi
    f = _lignes(j)[0]["fiche"]
    assert f["categories"] is False and f["vf"] == {"equipes": {"dom": {}}}             # carte fournie reprise telle quelle
    assert S.geler(MAINTENANT + timedelta(hours=1), j, _arch(), P, H, cartes={}, categories={"m1"}) == 1     # entre dans Catégories : nouvelle ligne
    assert S.geler(MAINTENANT + timedelta(hours=2), j, _arch(), P, H, cartes={}, categories={"m1"}) == 0
    assert S.resultats(j, _arch(score={"buts_dom": 3, "buts_ext": 0})) == 1
    b = S.bilan(S._lire(j))
    assert b["tout"]["paris"] == 2 and b["categories"]["paris"] == 2 and b["par_marche_categories"]["victoire_dom"]["gagnes"] == 1
    j2 = tmp_path / "j2.jsonl"
    S.geler(MAINTENANT, j2, _arch(), P, H, cartes={})
    S.resultats(j2, _arch(score={"buts_dom": 3, "buts_ext": 0}))
    b2 = S.bilan(S._lire(j2))
    assert b2["tout"]["paris"] == 2 and b2["categories"] == {"paris": 0}


def test_changement_de_regle_regele(tmp_path):
    """Même paris mais règle changée (version des paramètres) : une nouvelle ligne, pour que la fiche affichée soit celle de la règle en vigueur."""
    j = tmp_path / "journal.jsonl"
    H = _hist([_ligne("2025-03-01", 6, 18, 0, 6, 0, 18, 1, 0)])
    assert S.geler(MAINTENANT, j, _arch(), {**P, "version": "a"}, H, cartes={}) == 1
    assert S.geler(MAINTENANT, j, _arch(), {**P, "version": "a"}, H, cartes={}) == 0
    assert S.geler(MAINTENANT, j, _arch(), {**P, "version": "b"}, H, cartes={}) == 1


# ---------- deux cas : « buts » (matrice d'origine) et « points » (Patrick, 12/12/2026) ----------
def test_deux_cas_reglages():
    assert M.variantes() == ["buts", "points", "robustes", "classement", "btts"]
    B, Pt = M.charger(variante="buts"), M.charger(variante="points")
    assert B["mesures"] == ["dom_marque", "dom_encaisse", "ext_marque", "ext_encaisse"] and B["variante"] == "buts"
    assert Pt["mesures"] == [k for k, _ in M.MESURES] and B["version"] != Pt["version"]
    assert B["seuil"] == Pt["seuil"] == 0.7 and B["cote_min"] == Pt["cote_min"] == 1.26 and "variantes" in M.charger(variante=None)


def test_cas_buts_ignore_les_points():
    """Le cas « buts » ne filtre que sur les quatre moyennes de buts : un match passé aux points différents reste dans le profil."""
    B = {**M.charger(variante="buts"), "medianes": P["medianes"]}
    L = [_ligne("2025-03-01", 6, 18, 0, 6, 0, 18, 1, 0), _ligne("2025-03-02", 6, 18, 0, 6, 0, 18, 0, 0, hpts=6, apts=12)]
    p = {"dom_marque": 3.0, "dom_encaisse": 0.0, "ext_marque": 0.0, "ext_encaisse": 3.0, "dom_points": 3.0, "ext_points": 0.0}
    eb, ep = M.etude(p, _hist(L), "2026-12-12", B), M.etude(p, _hist(L), "2026-12-12", P)
    assert len(eb["conditions"]) == 4 and eb["matchs"] == 2
    assert len(ep["conditions"]) == 6 and ep["matchs"] == 1


def test_deux_journaux_separes(tmp_path):
    H = _hist([_ligne("2025-03-01", 6, 18, 0, 6, 0, 18, 1, 0)])
    cartes = {}
    for v in ("buts", "points"):
        Pv = {**M.charger(variante=v), "medianes": P["medianes"]}
        assert S.geler(MAINTENANT, tmp_path / v / "journal.jsonl", _arch(), Pv, H, cartes=cartes) == 1
        f = _lignes(tmp_path / v / "journal.jsonl")[0]["fiche"]
        assert f["variante"] == v and len(f["conditions"]) == len(Pv["mesures"])
        pg = S.page(MAINTENANT, tmp_path / v / "journal.jsonl", tmp_path / v / "p.json", Pv)
        assert pg["variante"] == v and pg["parametres"]["mesures"] == Pv["mesures"] and len(pg["a_venir"]) == 1
    assert S.chemins("buts")[0].parts[-2:] == ("buts", "journal.jsonl")


@pytest.mark.donnees_du_jour
def test_journaux_du_passe_recopies():
    """Le travail passé n'est pas annulé : chaque ligne de l'ancien journal est dans le journal de sa règle, telle quelle."""
    import pathlib
    d = pathlib.Path(M.RACINE) / "data" / "pat_selection"
    ancien = (d / "journal.jsonl").read_text(encoding="utf-8").splitlines()
    buts = set((d / "buts" / "journal.jsonl").read_text(encoding="utf-8").splitlines())
    points = set((d / "points" / "journal.jsonl").read_text(encoding="utf-8").splitlines())
    for l in ancien:
        n = len(json.loads(l)["fiche"]["conditions"])
        assert l in (buts if n == 4 else points)
    for l in buts:                                                    # lignes « resultat » ajoutées depuis par la pipeline : sans fiche
        if json.loads(l).get("type") == "pronostic":
            assert len(json.loads(l)["fiche"]["conditions"]) == 4


# ---------- troisième onglet « Robustes » (Patrick, 12/12/2026) ----------
from pat_selection import robuste as RB

PR = {**M.charger(variante="robustes"), "medianes": P["medianes"]}
PR0 = {**PR, "avance_classement": None}            # sans l'épreuve 7 (avance au classement) : épreuves 1 à 6 seules


def _hist_robuste(n_gagnes, n_perdus, avant_2016=True, apres_2016=True):
    """Matchs passés au profil de _match() (domicile 3,0 marqués 0,0 encaissés 3,0 points ; extérieur l'inverse), partagés avant et depuis 2016."""
    L, i = [], 0
    for sc in [(1, 0)] * n_gagnes + [(0, 1)] * n_perdus:
        annee = 2010 if (i % 2 == 0 and avant_2016) or not apres_2016 else 2020
        L.append(_ligne(f"{annee}-0{i % 9 + 1}-{i % 27 + 1:02d}", 6, 18, 0, 6, 0, 18, *sc)); i += 1
    return _hist(L)


def test_robustes_un_seul_match_echoue():
    """Hertha (1 match passé, 1/1) : 100 % dans les deux onglets, mais le retrait d'un match le fait tomber."""
    e = RB.evaluer(_match(), _hist([_ligne("2025-03-01", 6, 18, 0, 6, 0, 18, 1, 0)]), PR)
    v = next(r for r in e["marches"] if r["marche"] == "victoire_dom")
    assert v["onglets"] == ["buts", "points"] and not v["retenu"] and e["paris"] == []
    assert any(x.startswith("Retrait d'un match gagnant") for x in v["echecs"])


def test_robustes_passe_toutes_les_epreuves():
    e = RB.evaluer(_match(), _hist_robuste(18, 2), PR0)                 # 90 %, constant avant et depuis 2016, cartes 6/6
    v = next(r for r in e["marches"] if r["marche"] == "victoire_dom")
    assert v["retenu"] and v["admis"] and e["paris"][0] == "victoire_dom" and not v["echecs"]
    noms = [x["epreuve"] for x in v["epreuves"]]
    assert "Onglet Buts" in noms and "Onglet Buts + points" in noms and "Avant 2016 (Buts)" in noms and "Depuis 2016 (Buts + points)" in noms
    assert "Hertha BSC à domicile (matchs de la carte)" in noms and "Darmstadt à l'extérieur (matchs de la carte)" in noms
    assert sum(x.startswith("Voisin") for x in noms) >= 4
    assert v["taux"] == min(x["taux"] for x in v["epreuves"] if x["taux"] is not None)       # affiché : la PIRE épreuve
    assert next(r for r in e["marches"] if r["marche"] == "dc_x1")["admis"] is False          # 100 % mais coté 1,11 : jamais candidat


def test_robustes_carte_qui_echoue():
    """Même historique, mais l'équipe qui reçoit n'a gagné que 4 de ses 6 matchs à domicile (67 %) : la victoire domicile tombe."""
    x = _match(dom=((3, 0),) * 4 + ((0, 1),) * 2)
    H = _hist_robuste(18, 2)
    e = RB.evaluer(x, H, PR)
    if e is not None:                                                  # profil différent : le test ne vaut que si le marché est candidat
        v = next(r for r in e["marches"] if r["marche"] == "victoire_dom")
        assert not v["retenu"] or v["onglets"] == []
    t = RB.epreuves(H, M.profil(6, 18, 0, 6, 0, 18, 18, 0), "2026-12-12", "victoire_dom", [(3, 0)] * 4 + [(0, 1)] * 2, [(0, 3)] * 6, PR, ("A", "B"))
    assert next(x for x in t if x["epreuve"] == "A à domicile (matchs de la carte)")["taux"] == round(4 / 6, 4)


def test_robustes_constance_dans_le_temps():
    """90 % au total mais tous les perdus avant 2016 : l'épreuve « Avant 2016 » tombe sous 70 %."""
    L = [_ligne(f"2010-0{i % 9 + 1}-{i + 1:02d}", 6, 18, 0, 6, 0, 18, *sc) for i, sc in enumerate([(1, 0)] * 2 + [(0, 1)] * 2)]
    L += [_ligne(f"2020-0{i % 9 + 1}-{i + 1:02d}", 6, 18, 0, 6, 0, 18, 1, 0) for i in range(16)]
    e = RB.evaluer(_match(), _hist(L), PR)
    v = next(r for r in e["marches"] if r["marche"] == "victoire_dom")
    assert "Avant 2016 (Buts)" in v["echecs"] and not v["admis"]


def test_robustes_journal(tmp_path):
    j = tmp_path / "journal.jsonl"
    assert S.geler(MAINTENANT, j, _arch(), PR, _hist_robuste(18, 2), cartes={}) == 1
    f = _lignes(j)[0]["fiche"]
    assert f["variante"] == "robustes" and f["paris"][0]["epreuves"] and f["paris"][0]["pire"]
    pg = S.page(MAINTENANT, j, tmp_path / "p.json", PR)
    assert pg["variante"] == "robustes" and pg["parametres"]["coupure"] == "2016-07-01" and len(pg["a_venir"]) == 1


def test_page_recherche_par_date_et_pays():
    """Même barre qu'Analyse Verdict (Patrick, 13/12/2026), chargée après le script de la page."""
    import re
    from pathlib import Path
    h = (Path(M.RACINE) / "pronostics_pat.html").read_text(encoding="utf-8")
    scripts = [re.sub(r"\?.*$", "", x) for x in re.findall(r'<script src="([^"]+)"', h)]
    assert "af-date-navigation.js" in scripts and scripts.index("archetype_pat.js") < scripts.index("af-date-navigation.js")
    assert "af-date-navigation.css" in h and 'class="ax-conteneur"' in h and 'class="ax-entete"' in h


# ---------- étoile en or : le plus de 1,5 de l'onglet Catégories dans Robustes (Patrick, 13/12/2026) ----------
Q15 = {"marche": "total_plus_1.5", "cote": 1.27, "taux": 0.9, "verdict": "TIENT"}


def test_etoile_reglage_robustes_seulement():
    assert PR.get("etoile_categories") is True and not P.get("etoile_categories")
    assert not M.charger(variante="buts").get("etoile_categories")


def test_etoile_entre_meme_sans_profil(tmp_path):
    """3 matchs à domicile seulement : pas de profil Pat sélection, l'étoile entre quand même, telle que l'onglet Catégories la donne."""
    j = tmp_path / "journal.jsonl"
    A = _arch(dom=((3, 0),) * 3)
    assert RB.evaluer(next(iter(A.values())), _hist([]), PR) is None
    assert S.geler(MAINTENANT, j, A, PR, _hist([]), cartes={}, etoiles={"m1": Q15}) == 1
    f = _lignes(j)[0]["fiche"]
    assert f["statut"] == "retenu" and f["profil"] is None
    assert f["paris"] == [{"marche": "plus15", "libelle": "Plus de 1,5 buts", "cote": 1.27, "taux": 0.9, "etoile": True,
                           "categories_plus15": {"cote": 1.27, "taux": 0.9, "verdict": "TIENT"}}]


def test_etoile_sur_un_pari_deja_robuste():
    f = {"statut": "retenu", "paris": [{"marche": "plus15", "cote": 1.27, "taux": 0.786, "pire": "Avant 2016 (Buts)", "epreuves": [{"epreuve": "x"}]}]}
    S.etoile(f, Q15)
    assert len(f["paris"]) == 1 and f["paris"][0]["etoile"] and f["paris"][0]["taux"] == 0.786 and f["paris"][0]["epreuves"]


def test_etoile_gardee_si_verdict_illisible_retiree_si_categories_la_retire(tmp_path):
    j = tmp_path / "journal.jsonl"
    A = _arch(dom=((3, 0),) * 3)
    assert S.geler(MAINTENANT, j, A, PR, _hist([]), cartes={}, etoiles={"m1": Q15}) == 1
    assert S.geler(MAINTENANT + timedelta(hours=1), j, A, PR, _hist([]), cartes={}, etoiles=None) == 0       # page non lue : rien ne change
    assert S.geler(MAINTENANT + timedelta(hours=2), j, A, PR, _hist([]), cartes={}, etoiles={}) == 1         # l'onglet Catégories l'a retirée
    assert _lignes(j)[-1]["fiche"]["statut"] == "ecarte"


def test_etoile_bilan_a_part(tmp_path):
    j = tmp_path / "journal.jsonl"
    assert S.geler(MAINTENANT, j, _arch(dom=((3, 0),) * 3), PR, _hist([]), cartes={}, etoiles={"m1": Q15}) == 1
    assert S.resultats(j, _arch(dom=((3, 0),) * 3, score={"buts_dom": 2, "buts_ext": 1})) == 1
    b = S.bilan(S._lire(j))
    assert b["etoiles"]["paris"] == 1 and b["etoiles"]["gagnes"] == 1 and b["tout"]["paris"] == 1


def test_etoile_ignoree_hors_robustes(tmp_path):
    j = tmp_path / "journal.jsonl"
    assert S.geler(MAINTENANT, j, _arch(dom=((3, 0),) * 3), P, _hist([]), cartes={}, etoiles={"m1": Q15}) == 0


# ---------- épreuve 6 : points de l'équipe qui se déplace pour les X1 (Patrick, 13/12/2026) ----------
def test_x1_points_exterieur_reglage():
    assert PR["marches_x1"] == ["victoire_dom", "dc_x1", "x1_plus15", "x1_moins45"] and PR["x1_points_ext_max"] == 0.8
    assert "x1_points_ext_max" not in M.charger(variante="buts") and "x1_points_ext_max" not in M.charger(variante="points")


def test_x1_passe_si_exterieur_faible():
    e = RB.evaluer(_match(), _hist_robuste(18, 2), PR0)                # Darmstadt : 0,0 point par match dehors
    v = next(r for r in e["marches"] if r["marche"] == "victoire_dom")
    t = next(x for x in v["epreuves"] if x.get("valeur") is not None)
    assert v["admis"] and t["valeur"] == 0.0 and t["passe"] and t["epreuve"] == "Points de Darmstadt à l'extérieur (X1 : 0,8 au plus)"


def test_x1_echoue_si_exterieur_prend_des_points():
    """Darmstadt fait 6 nuls dehors (1,0 point par match) : la double chance X1 réussit partout (100 %), mais l'épreuve 6 l'élimine."""
    cotes = {"1x2": {"1": 1.31, "N": 5.8, "2": 8.0}, "double_chance": {"1N": 1.30, "N2": 3.0, "12": 1.16}}
    L = [_ligne(f"{2010 if i % 2 else 2020}-0{i % 9 + 1}-{i % 27 + 1:02d}", 6, 18, 0, 6, 6, 6, 1, 0, apts=6) for i in range(20)]
    e = RB.evaluer(_match(ext=((1, 1),) * 6, cotes=cotes), _hist(L), PR)
    v = next(r for r in e["marches"] if r["marche"] == "dc_x1")
    assert v["onglets"] and v["taux"] == 1.0 and not v["admis"]
    assert v["echecs"] == ["Points de Darmstadt à l'extérieur (X1 : 0,8 au plus)"]
    assert next(x for x in v["epreuves"] if x.get("valeur") is not None)["valeur"] == 1.0


# ---------- épreuve 7 : avance au classement, règle de l'onglet Classement (Patrick, 16/12/2026) ----------
def test_robustes_avance_classement_reglage():
    assert PR["avance_classement"] == "classement"
    A = M.charger(variante="classement")["avance_min"]
    assert A == {"victoire_dom": None, "dc_x1": 1.0, "dc_x2": 1.0, "x1_plus15": 1.0, "x1_moins45": 1.0}
    assert "avance_classement" not in M.charger(variante="buts") and "avance_classement" not in M.charger(variante="points")
    assert PR["avance_classement_marches"] == ["dc_x1", "dc_x2", "x1_plus15", "x1_moins45"]                  # victoire domicile : inchangée


def test_robustes_victoire_domicile_inchangee():
    """Hertha 18 points en 6 matchs, Darmstadt 0 en 6 : avance +3,0. Le X1 + moins de 4,5 passe l'épreuve 7 ; la victoire domicile reste comme
    avant, sans cette épreuve (Patrick, 16/12/2026)."""
    e = RB.evaluer(_match(), _hist_robuste(18, 2), PR)
    r = {x["marche"]: x for x in e["marches"]}
    assert e["classement"]["avance"] == 3.0
    v, v0 = r["victoire_dom"], next(x for x in RB.evaluer(_match(), _hist_robuste(18, 2), PR0)["marches"] if x["marche"] == "victoire_dom")
    assert v["admis"] and "classement" not in v and v["epreuves"] == v0["epreuves"] and v["echecs"] == v0["echecs"] == []
    x = r["x1_moins45"]
    assert x["admis"] and x["classement"] == {"avance": 3.0, "avance_min": 1.0, "passe": True}
    t = next(t for t in x["epreuves"] if "avance_min" in t)
    assert t["epreuve"] == "Avance au classement de Hertha BSC (+1,0 au moins)" and t["passe"] and t["taux"] is None
    assert e["paris"] == ["victoire_dom", "x1_moins45"]
    assert not any("avance_min" in t for t in r["plus15"].get("epreuves") or [])              # marchés de buts : pas concernés


def test_robustes_avance_trop_petite():
    import copy
    Q = copy.deepcopy(PR)
    Q["variantes"]["classement"]["avance_min"]["x1_moins45"] = 3.1        # +3,0 < +3,1
    x = next(r for r in RB.evaluer(_match(), _hist_robuste(18, 2), Q)["marches"] if r["marche"] == "x1_moins45")
    assert not x["admis"] and x["echecs"] == ["Avance au classement de Hertha BSC (+3,1 au moins)"]
    assert x["classement"]["raison"] == "avance +3,0 < +3,1"


def test_robustes_classement_trop_jeune():
    x = next(r for r in RB.evaluer(_match(dom=((3, 0),) * 5, ext=((0, 3),) * 5), _hist_robuste(18, 2), PR)["marches"] if r["marche"] == "x1_moins45")
    assert not x["admis"] and x["classement"]["raison"] == "moins de 6 matchs joués"


def test_robustes_page_montre_la_regle(tmp_path):
    j = tmp_path / "journal.jsonl"
    assert S.geler(MAINTENANT, j, _arch(), PR, _hist_robuste(18, 2), cartes={}) == 1
    f = _lignes(j)[0]["fiche"]
    assert f["classement"]["avance"] == 3.0 and [p["marche"] for p in f["paris"]] == ["victoire_dom", "x1_moins45"]
    pg = S.page(MAINTENANT, j, tmp_path / "p.json", PR)
    assert pg["parametres"]["avance_classement"] == {"j_min": 6, "avance_min": M.charger(variante="classement")["avance_min"]}
    js = open(f"{M.RACINE}/archetype_pat.js", encoding="utf-8").read()
    assert "P.avance_classement" in js and "function ptTeteClassement" in js


# ---------- filtre du plus de 1,5 buts (Patrick, 13/12/2026, choix B) ----------
def _match15(division=None, **kw):
    x = _match(cotes={"over_under_1.5": {"plus": 1.30}}, **kw)
    if division:
        for c in ("equipe_dom", "equipe_ext"):
            x["assemblage"][c].update(couverte_par_football_data=True, division_football_data=division)
    return x


def _lignes15(n_champ=0, sc_champ=(1, 0)):
    """10 matchs passés au profil de _match() finis 2-1 (plus de 1,5 à 100 %) + n_champ matchs du même championnat (D2), hors profil."""
    L = [_ligne(f"2020-0{i % 9 + 1}-{i + 1:02d}", 6, 18, 0, 6, 0, 18, 2, 1) for i in range(10)]
    d0 = datetime(2025, 6, 1)
    L += [_ligne((d0 + timedelta(days=3 * i)).strftime("%Y-%m-%d"), 6, 6, 6, 6, 6, 6, *sc_champ) for i in range(n_champ)]
    return L


def test_plus15_filtre_reglage():
    F = M.charger(variante=None)["plus15_filtre"]
    assert (F["total_min"], F["championnat_min"], F["jours"], F["matchs_min"]) == (6, 0.76, 730, 100)
    assert all(M.charger(variante=v)["plus15_filtre"] == F for v in M.variantes())


def test_plus15_admis_si_total_atteint_et_championnat_inconnu():
    e = M.evaluer(_match15(), _hist(_lignes15()), P)                  # profil total 3,0 + 0,0 + 0,0 + 3,0 = 6,0
    r = next(r for r in e["marches"] if r["marche"] == "plus15")
    assert r["admis"] and "plus15" in e["paris"]
    assert r["filtre_plus15"]["total"] == 6.0 and r["filtre_plus15"]["championnat"] is None and r["filtre_plus15"]["passe"]


def test_plus15_refuse_si_profil_total_trop_bas():
    x = _match15(dom=((2, 0),) * 6, ext=((0, 3),) * 6)                # total 2,0 + 0,0 + 0,0 + 3,0 = 5,0
    L = [_ligne(f"2020-0{i % 9 + 1}-{i + 1:02d}", 6, 12, 0, 6, 0, 18, 2, 1) for i in range(10)]
    r = next(r for r in M.evaluer(x, _hist(L), P)["marches"] if r["marche"] == "plus15")
    assert r["retenu"] and not r["admis"] and r["filtre_plus15"]["raisons"] == ["Profil total 5,0 < 6"]


def test_plus15_refuse_si_championnat_pauvre_en_buts():
    """Championnat D2 relié à Football-Data : 120 matchs finis 1-0 en deux ans (0 % de plus de 1,5) : refusé malgré le profil."""
    e = M.evaluer(_match15(division="D2"), _hist(_lignes15(120)), P)
    r = next(r for r in e["marches"] if r["marche"] == "plus15")
    assert r["retenu"] and not r["admis"] and "plus15" not in e["paris"]
    assert r["filtre_plus15"]["championnat"] == 0.0 and r["filtre_plus15"]["championnat_matchs"] == 120
    assert r["filtre_plus15"]["raisons"] == ["Championnat 0,0 % de plus de 1,5 < 76 %"]


def test_plus15_admis_si_championnat_riche_en_buts():
    e = M.evaluer(_match15(division="D2"), _hist(_lignes15(120, (2, 1))), P)
    r = next(r for r in e["marches"] if r["marche"] == "plus15")
    assert r["admis"] and r["filtre_plus15"]["championnat"] == 1.0


def test_plus15_championnat_trop_peu_de_matchs_ignore():
    """Moins de 100 matchs du championnat sur deux ans : taux inconnu, seul le profil total compte."""
    r = next(r for r in M.evaluer(_match15(division="D2"), _hist(_lignes15(50)), P)["marches"] if r["marche"] == "plus15")
    assert r["admis"] and r["filtre_plus15"]["championnat"] is None


def test_plus15_filtre_aussi_dans_robustes():
    """Robustes ne prend que les paris admis des deux onglets : un plus de 1,5 refusé par le filtre n'y est jamais candidat."""
    L = _lignes15(120)
    L += [_ligne(f"2010-0{i % 9 + 1}-{i + 1:02d}", 6, 18, 0, 6, 0, 18, 2, 1) for i in range(10)]
    e = RB.evaluer(_match15(division="D2"), _hist(L), PR)
    r = next(r for r in e["marches"] if r["marche"] == "plus15")
    assert r["onglets"] == [] and not r["admis"]


# ---------- buts attendus d'après les matchs du même profil (Patrick, 13/12/2026) ----------
def test_buts_attendus_moyenne_des_matchs_du_profil():
    L = [_ligne("2025-03-01", 6, 18, 0, 6, 0, 18, 3, 0), _ligne("2025-04-01", 6, 18, 0, 6, 0, 18, 1, 1)]
    e = M.evaluer(_match(), _hist(L), P)
    assert e["attendus"] == {"dom": 2.0, "ext": 0.5, "total": 2.5}
    assert M.etude(e["profil"], _hist([]), "2026-12-12", P)["attendus"] is None          # aucun match passé : rien d'attendu


def test_buts_attendus_et_filtre_dans_la_fiche_gelee(tmp_path):
    j = tmp_path / "journal.jsonl"
    L = _lignes15() + [_ligne("2025-03-01", 6, 18, 0, 6, 0, 18, 1, 0)]
    assert S.geler(MAINTENANT, j, {"m1": _match15(dom=((3, 0),) * 6)}, P, _hist(L), cartes={}) == 1
    f = _lignes(j)[-1]["fiche"]
    assert f["attendus"]["total"] > 0 and next(r for r in f["marches"] if r["marche"] == "plus15")["filtre_plus15"]["total"] == 6.0


def test_buts_attendus_qui_arrivent_regelent_une_fois(tmp_path):
    """Fiche gelée avant les buts attendus : une seule nouvelle ligne (comme l'arrivée de la carte d'Analyse Verdict)."""
    j = tmp_path / "journal.jsonl"
    H = _hist([_ligne("2025-03-01", 6, 18, 0, 6, 0, 18, 1, 0)])
    assert S.geler(MAINTENANT, j, _arch(), P, H, cartes={}) == 1
    m, = S.fichiers(j); l = json.loads(m.read_text()); l["fiche"].pop("attendus"); m.write_text(json.dumps(l) + "\n")
    assert S.geler(MAINTENANT, j, _arch(), P, H, cartes={}) == 1
    assert S.geler(MAINTENANT, j, _arch(), P, H, cartes={}) == 0


# ---------- moins de 3,5 buts de l'onglet Catégories, passé aux épreuves de Robustes (Patrick, 14/12/2026) ----------
Q35 = {"marche": "total_moins_3.5", "cote": 1.35, "taux": 0.8, "verdict": "TIENT"}
PR35 = {**PR, "moins35_categories": True, "moins35_filtre": None}           # coupé en production le 14/12/2026 (Patrick) ; le mécanisme reste testé


def _hist_m35(n_gagnes, n_perdus):
    """Matchs passés au profil de _match(), avant et depuis 2016 : 1-0 (moins de 3,5 : gagné) ou 3-1 (perdu)."""
    L = []
    for i, sc in enumerate([(1, 0)] * n_gagnes + [(3, 1)] * n_perdus):
        L.append(_ligne(f"{2010 if i % 2 == 0 else 2020}-0{i % 9 + 1}-{i % 27 + 1:02d}", 6, 18, 0, 6, 0, 18, *sc))
    return _hist(L)


def test_moins35_reglage_coupe_en_production():
    assert PR.get("moins35_categories") is False                # Patrick, 14/12/2026 : ajout coupé
    assert not M.charger(variante="buts").get("moins35_categories") and not M.charger(variante="points").get("moins35_categories")
    assert S.gagne("moins35", 2, 1) and not S.gagne("moins35", 3, 1) and S.gagne("victoire_dom", 1, 0)


def test_moins35_entre_s_il_passe_toutes_les_epreuves(tmp_path):
    """Profil où le moins de 3,5 réussit 18 fois sur 20, constant, et les matchs de la carte (3-0, 0-3) font moins de 3,5 buts."""
    j = tmp_path / "journal.jsonl"
    assert S.geler(MAINTENANT, j, _arch(), PR35, _hist_m35(18, 2), cartes={}, moins35s={"m1": Q35}) == 1
    f = _lignes(j)[0]["fiche"]
    p = next(p for p in f["paris"] if p["marche"] == "moins35")
    assert p["cote"] == 1.35 and p["taux"] > 0.7 and p["epreuves"] and p["categories_moins35"] == {"cote": 1.35, "taux": 0.8, "verdict": "TIENT"}
    c = next(r for r in f["marches"] if r["marche"] == "moins35")
    assert c["onglets"] == ["categories"] and c["admis"] and not c["echecs"]
    pg = S.page(MAINTENANT, j, tmp_path / "p.json", PR35)
    assert {"cle": "moins35", "libelle": "Moins de 3,5 buts"} in pg["marches"] and pg["parametres"]["moins35_categories"] is True


def test_moins35_refuse_s_il_echoue_une_epreuve(tmp_path):
    """Seulement 60 % de moins de 3,5 au même profil : le test échoue, il est montré dans les candidats mais n'entre pas."""
    j = tmp_path / "journal.jsonl"
    S.geler(MAINTENANT, j, _arch(), PR35, _hist_m35(12, 8), cartes={}, moins35s={"m1": Q35})
    L = _lignes(j)
    assert L                                                           # le match est retenu pour d'autres marchés (victoire domicile)
    for l in L:
        f = l["fiche"]
        assert not any(p["marche"] == "moins35" for p in f["paris"])
        c = next(r for r in f["marches"] if r["marche"] == "moins35")
        assert not c["admis"] and "Onglet Buts" in c["echecs"]


def test_moins35_sans_profil_n_entre_pas(tmp_path):
    j = tmp_path / "journal.jsonl"
    assert S.geler(MAINTENANT, j, _arch(dom=((1, 0),) * 3), PR35, _hist_m35(18, 2), cartes={}, moins35s={"m1": Q35}) == 0


def test_moins35_ignore_hors_robustes(tmp_path):
    j = tmp_path / "journal.jsonl"
    S.geler(MAINTENANT, j, _arch(), P, _hist_m35(18, 2), cartes={}, moins35s={"m1": Q35})
    for l in _lignes(j):
        assert not any(p["marche"] == "moins35" for p in l["fiche"]["paris"])


def test_moins35_garde_si_verdict_illisible_et_bilan_a_part(tmp_path):
    j = tmp_path / "journal.jsonl"
    assert S.geler(MAINTENANT, j, _arch(), PR35, _hist_m35(18, 2), cartes={}, moins35s={"m1": Q35}) == 1
    assert S.geler(MAINTENANT + timedelta(hours=1), j, _arch(), PR35, _hist_m35(18, 2), cartes={}, moins35s=None) == 0   # page non lue : rien ne change
    assert S.resultats(j, _arch(score={"buts_dom": 2, "buts_ext": 1})) == 1
    b = S.bilan(S._lire(j))
    assert b["moins35_categories"]["paris"] == 1 and b["moins35_categories"]["gagnes"] == 1 and b["par_marche"]["moins35"]["gagnes"] == 1
    assert S.resultats(j, _arch(score={"buts_dom": 2, "buts_ext": 1})) == 0


def test_moins35_coupe_n_entre_plus(tmp_path):
    """Épreuves coupées le 14/12/2026 : sans le filtre, le moins de 3,5 de l'onglet Catégories n'est plus ni testé ni ajouté."""
    j = tmp_path / "journal.jsonl"
    S.geler(MAINTENANT, j, _arch(), {**PR, "moins35_filtre": None}, _hist_m35(18, 2), cartes={}, moins35s={"m1": Q35})
    for l in _lignes(j):
        f = l["fiche"]
        assert not any(p["marche"] == "moins35" for p in f["paris"]) and not any(r["marche"] == "moins35" for r in f["marches"])


# ---------- moins de 3,5 de l'onglet Catégories, FILTRÉ (Patrick, 14/12/2026) ----------
def test_moins35_filtre_reglage():
    F = PR["moins35_filtre"]
    assert F["dom_marque_max"] == 1.4 and F["ext_attendus_max"] == 1.3 and PR["moins35_categories"] is False
    assert "moins35_filtre" not in M.charger(variante="buts") and "moins35_filtre" not in M.charger(variante="points")


def _e35(ext_pts, ext_buts, ext_marque=0.8, dom_encaisse=0.8):
    return {"profil": {"ext_marque": ext_marque, "dom_encaisse": dom_encaisse}, "attendus": {"ext": ext_pts}, "attendus_buts": {"ext": ext_buts}}


def test_moins35_filtre_prend_le_plus_haut_des_trois_calculs():
    F = PR["moins35_filtre"]
    t = RB.filtre_moins35(_e35(0.9, 1.1), 1.2, F)
    assert t["passe"] and t["ext_attendus"] == 1.1
    t = RB.filtre_moins35(_e35(0.9, 1.0, ext_marque=1.6, dom_encaisse=1.2), 1.2, F)      # moyenne des deux équipes 1,4 : la marge fait tomber
    assert not t["passe"] and t["ext_attendus"] == 1.4 and t["echecs"][0].startswith("Extérieur")
    t = RB.filtre_moins35(_e35(0.9, 1.0), 1.5, F)                                         # domicile qui marque 1,5 chez lui
    assert not t["passe"] and t["echecs"][0].startswith("Domicile")
    assert RB.filtre_moins35(_e35(1.3, 1.3, 1.3, 1.3), 1.4, F)["passe"]                    # bornes comprises
    assert not RB.filtre_moins35(_e35(0.9, 1.0), None, F)["passe"]


def test_moins35_filtre_dans_robustes(tmp_path):
    """_match() : l'extérieur ne marque jamais (profils et cartes à 0) ; domicile à 1,2 but par match chez lui d'après la fiche Catégories."""
    j = tmp_path / "journal.jsonl"
    q = {**Q35, "hM": 1.2}
    assert S.geler(MAINTENANT, j, _arch(), PR, _hist_m35(18, 2), cartes={}, moins35s={"m1": q}) == 1
    f = _lignes(j)[0]["fiche"]
    p = next(p for p in f["paris"] if p["marche"] == "moins35")
    assert p["filtre_moins35"]["passe"] and p["categories_moins35"]["hM"] == 1.2 and p["cote"] == 1.35 and "epreuves" not in p
    assert S.resultats(j, _arch(score={"buts_dom": 3, "buts_ext": 1})) == 1
    b = S.bilan(S._lire(j))
    assert b["moins35_categories"] == {**b["moins35_categories"], "paris": 1, "gagnes": 0}
    pg = S.page(MAINTENANT, j, tmp_path / "p.json", PR)
    assert pg["parametres"]["moins35_filtre"]["ext_attendus_max"] == 1.3 and {"cle": "moins35", "libelle": "Moins de 3,5 buts"} in pg["marches"]


def test_moins35_filtre_refuse_domicile_trop_offensif(tmp_path):
    j = tmp_path / "journal.jsonl"
    S.geler(MAINTENANT, j, _arch(), PR, _hist_m35(18, 2), cartes={}, moins35s={"m1": {**Q35, "hM": 2.0}})
    for l in _lignes(j):
        f = l["fiche"]
        assert not any(p["marche"] == "moins35" for p in f["paris"])
        c = next(r for r in f["marches"] if r["marche"] == "moins35")
        assert not c["admis"] and c["echecs"][0].startswith("Domicile")


# ---------- journaux : un fichier par mois, carte d'Analyse Verdict écrite une seule fois par match (Patrick, 14/12/2026) ----------
def test_journal_un_fichier_par_mois_et_ancien_garde(tmp_path):
    j = tmp_path / "journal.jsonl"
    ancien = {"type": "pronostic", "match_id": "vieux", "gele_le": "2026-12-01T10:00:00+00:00", "commit": "x", "fiche": {"statut": "ecarte"}}
    j.write_text(json.dumps(ancien) + "\n", encoding="utf-8")         # l'ancien journal unique reste tel quel et reste lu
    H = _hist([_ligne("2025-03-01", 6, 18, 0, 6, 0, 18, 1, 0)])
    assert S.geler(MAINTENANT, j, _arch(), P, H, cartes={}) == 1
    mois = tmp_path / f"journal_{MAINTENANT:%Y-%m}.jsonl"
    assert mois.exists() and j.read_text(encoding="utf-8") == json.dumps(ancien) + "\n"
    assert S.fichiers(j) == [j, mois] and [l["match_id"] for l in _lignes(j)] == ["vieux", "m1"]
    # le règlement va dans le fichier du mois où il est écrit
    S._ajouter(j, [{"type": "resultat", "match_id": "m1", "regle_le": "2027-01-02T09:00:00+00:00"}])
    assert (tmp_path / "journal_2027-01.jsonl").exists() and _lignes(j)[-1]["type"] == "resultat"


def test_carte_ecrite_une_fois_par_match(tmp_path):
    j = tmp_path / "journal.jsonl"
    H = _hist([_ligne("2025-03-01", 6, 18, 0, 6, 0, 18, 1, 0)])
    carte = {"equipes": {"dom": {"buts": [1, 2]}}}
    assert S.geler(MAINTENANT, j, _arch(), P, H, cartes={"m1": carte}) == 1
    c = _match()["cotes_betpawa"]; c["1x2"]["1"] = 1.35                # la cote bouge : nouvelle ligne, même carte
    assert S.geler(MAINTENANT + timedelta(hours=1), j, _arch(cotes=c), P, H, cartes={"m1": carte}) == 1
    L = _lignes(j)
    assert L[0]["fiche"]["vf"] == carte and "vf" not in L[1]["fiche"]    # pas recopiée
    pg = S.page(MAINTENANT + timedelta(hours=2), j, tmp_path / "p.json")
    m, = pg["a_venir"] + pg["en_cours"]
    assert m["vf"] == carte and m["paris"][0]["cote"] == 1.35            # la page reprend la carte écrite plus tôt
    # la carte change : réécrite une fois
    c2 = {**c, "1x2": {**c["1x2"], "1": 1.4}}; carte2 = {"equipes": {"dom": {"buts": [2, 2]}}}
    assert S.geler(MAINTENANT + timedelta(hours=2), j, _arch(cotes=c2), P, H, cartes={"m1": carte2}) == 1
    assert _lignes(j)[-1]["fiche"]["vf"] == carte2
    assert S.geler(MAINTENANT + timedelta(hours=3), j, _arch(cotes=c2), P, H, cartes={"m1": carte2}) == 0
