"""Ticket Accord de l'accueil (accueil_tickets.py, 09/12/2026) : chaque moteur garde son pari, les paris donnés par plusieurs moteurs
(mêmes scores gagnants) passent d'abord, puis la cote la plus basse ; cote 5 au moins, gel dès le premier match, bilan réglé sur les scores."""
from __future__ import annotations

import json
from datetime import datetime, timezone

import accueil_tickets as T

MAINTENANT = datetime(2026, 12, 8, 6, 0, tzinfo=timezone.utc)        # 7 h à Douala


def _hist(scores):
    """Matchs passés, le plus récent d'abord (30/11, 29/11…) : (marqués, encaissés) du point de vue de l'équipe."""
    return [{"date": f"2026-11-{30 - i:02d}", "adversaire": "Z", "marques": a, "encaisses": b} for i, (a, b) in enumerate(scores)]


def _match(mid, ko, dom, ext, paris=(), cats=(), xg=(1.5, 1.2), statut="a_venir", resultat=None):
    return {"match_id": mid, "date": ko[:10], "coup_d_envoi_utc": ko, "competition": "Italie : Série B", "domicile": "D" + mid, "exterieur": "E" + mid,
            "statut": statut, "resultat": resultat, "buts_attendus": list(xg), "derniers_matchs": {"dom": _hist(dom), "ext": _hist(ext)},
            "paris": {"buts": [{"marche": k, "libelle": "lib " + k, "cote": c} for k, c in paris]},
            "categories": {"paris": [{"marche": k, "libelle": "cat " + k, "cote": c, "categorie": {"taux_vu": t}, "matrice": {"note": n}}
                                     for k, c, t, n in cats]}}


BUTS = [(2, 1), (1, 1), (3, 0), (2, 2), (1, 2), (2, 0), (3, 1)]           # 7 matchs, tous à 2 buts ou plus, aucun à 5 ou plus
SERRES = [(1, 0), (0, 0), (1, 1), (0, 1), (1, 0), (0, 0), (1, 1)]          # 7 matchs à 2 buts ou moins
PLUS15 = {"source": "verdict", "marche_cle": "total_plus_1.5", "cote": 1.3}
KO = "2026-12-08T19:00:00Z"


def test_predicats_de_toutes_les_sources():
    assert T.predicat("elites", "plus_1_5")(1, 1) and not T.predicat("elites", "plus_1_5")(1, 0)
    assert T.predicat("elites", "victoire_domicile")(2, 1) and not T.predicat("elites", "victoire_domicile")(1, 1)
    assert T.predicat("sigma", "over_under_2.5|plus")(2, 1) and T.predicat("sigma_europe", "double_chance|12")(0, 1)
    assert T.predicat("verdict", "N2&total_moins_4.5")(1, 1) and not T.predicat("verdict", "N2&total_moins_4.5")(3, 2)
    assert T.predicat("verdict", "inconnu") is None and T.predicat("sigma", "inconnu|x") is None


def test_victoire_seche():
    for k in ("1", "2", "12", "1&total_plus_1.5"):
        assert T.victoire_seche(T.predicat("verdict", k)), k
    for k in ("N2", "1N&total_moins_4.5", "total_plus_1.5", "cage_dom_non"):
        assert not T.victoire_seche(T.predicat("verdict", k)), k


def test_verifier_compte_les_vrais_matchs_des_deux_equipes():
    v = T.verifier(PLUS15, _match("a", KO, BUTS, BUTS))
    assert v["forme"] == [6, 6, 6, 6] and v["saison"] == [7, 7, 7, 7] and v["ok"]
    # côté extérieur, le pari se lit à l'envers : « le domicile marque » = l'équipe à l'extérieur a encaissé
    v = T.verifier({"source": "verdict", "marche_cle": "dom_plus_0.5", "cote": 1.3}, _match("b", KO, BUTS, [(0, 1)] * 7))
    assert v["forme"][2:] == [6, 6]
    v = T.verifier({"source": "verdict", "marche_cle": "dom_plus_0.5", "cote": 1.3}, _match("b", KO, BUTS, [(1, 0)] * 7))
    assert v["forme"][2:] == [0, 6] and not v["ok"]
    # seuls les matchs AVANT le jour du match sont lus (match du 25/11 : seul le 24/11 compte) ; moins de 6 matchs : pas de pari
    v = T.verifier(PLUS15, _match("c", "2026-11-25T19:00:00Z", BUTS, BUTS))
    assert v["saison"] == [1, 1, 1, 1] and not v["ok"]


def test_seuils_de_la_verification():
    assert not T.verifier(PLUS15, _match("a", KO, BUTS, BUTS[:3] + SERRES[:4]))["ok"]                 # 3 sur 6 dehors : refusé
    v = T.verifier(PLUS15, _match("a", KO, BUTS, BUTS[:4] + [(1, 0), (0, 0), (0, 1)]))                      # 4/6 et 10/12, mais saison 4/7 = 57 %
    assert v["forme"] == [6, 6, 4, 6] and not v["ok"]
    v = T.verifier(PLUS15, _match("a", KO, BUTS, BUTS[:4] + [(1, 0)] + BUTS[4:6]))
    assert v["forme"] == [6, 6, 5, 6] and v["ok"]
    seche = {"source": "verdict", "marche_cle": "1", "cote": 1.4}
    assert not T.verifier(seche, _match("a", KO, [(2, 0)] * 7, [(0, 2)] * 7))["ok"]                    # victoire sèche : jamais
    douze = {"source": "verdict", "marche_cle": "12", "cote": 1.3}
    assert T.verifier(douze, _match("a", KO, [(2, 0)] * 7, [(0, 2)] * 7, xg=(2.0, 1.0)))["ok"]
    assert not T.verifier(douze, _match("a", KO, [(2, 0)] * 7, [(0, 2)] * 7, xg=(1.4, 1.2)))["ok"]      # match serré : le nul guette
    assert T.verifier(PLUS15, None) is None and T.verifier({**PLUS15, "marche_cle": "inconnu"}, _match("a", KO, BUTS, BUTS)) is None


def _pages(matchs, sigma=(), elites=()):
    return {"verdict": {"matchs": matchs}, "sigma": {"a_venir": list(sigma)}, "elites": {"a_venir": list(elites)}, "sigma_europe": {"a_venir": []}}


def _sg(mid, marche, cote, ko="2026-12-08T18:00:00Z"):
    return {"match_id": mid, "coup_d_envoi_utc": ko, "marche": marche, "cote": cote, "domicile": "D" + mid, "exterieur": "E" + mid,
            "competition": "Italie : Série B", "libelle": "sigma " + marche, "etude": [77, 100]}


def _el(mid, marche, cote, ko="2026-12-08T18:00:00Z"):
    return {"match_id": mid, "coup_d_envoi_utc": ko, "marche": marche, "cote": cote, "domicile": "D" + mid, "exterieur": "E" + mid,
            "competition": "Italie : Série B"}


def test_signature_meme_pari_sous_des_noms_differents():
    assert T.signature("sigma", "over_under_1.5|plus") == T.signature("elites", "plus_1_5") == T.signature("verdict", "total_plus_1.5")
    assert T.signature("sigma", "double_chance|1N") == T.signature("verdict", "1N") != T.signature("verdict", "N2")
    assert T.signature("verdict", "inconnu") is None


def test_ticket_accord_garde_le_pari_du_moteur_et_met_l_accord_devant():
    ko = "2026-12-08T18:00:00Z"
    M = [_match(f"m{i}", ko, BUTS, BUTS, paris=[("total_plus_1.5", 1.30)]) for i in range(8)]
    M[3]["paris"]["buts"][0]["verdict"] = "TIENT"                                     # Verdict tient le même +1,5 sur m3
    S = [_sg(f"m{i}", "over_under_2.5|plus", 1.30) for i in range(8)]                # Sigma propose +2,5 : gardé tel quel
    S[3] = _sg("m3", "over_under_1.5|plus", 1.40)                                    # m3 : Sigma +1,5 ...
    E = [_el("m3", "plus_1_5", 1.40)]                                                 # ... et Élites le même pari : accord à 3
    S.append(_sg("cl", "double_chance|12", 1.27))                                     # pas de fiche Verdict : le pari de Sigma compte quand même
    t1 = T.construire(_pages(M, sigma=S, elites=E), MAINTENANT)["tickets"][0]
    ids = [c["match_id"] for c in t1["selection"]]
    assert ids[0] == "m3" and ids[1] == "cl" and t1["cle"] == "accueil_1"                # accord d'abord, puis la cote la plus basse
    c = t1["selection"][0]
    assert c["moteur"] == "Élites + Sigma + Verdict (tient)" and c["accord"] == 3 and c["heure"] == "19:00"
    assert c["preuve"].startswith("Accord de Élites + Sigma + Verdict (tient) ; pour info, 6 derniers : 6/6")
    assert all(x["marche_cle"] == "over_under_2.5|plus" for x in t1["selection"][2:])      # aucun pari remplacé
    assert t1["selection"][1]["preuve"] == "Pari de Sigma"
    assert t1["cote_totale"] >= 5 > T._cote_totale(t1["selection"][:-1])


def test_ticket_accord_sous_la_cote_5_rien():
    M = [_match(f"m{i}", "2026-12-08T18:00:00Z", BUTS, BUTS) for i in range(3)]
    assert T.construire(_pages(M, sigma=[_sg(f"m{i}", "1x2|1", 1.3) for i in range(3)]), MAINTENANT)["tickets"][0]["selection"] == []


def test_categories_ne_designe_plus_rien_et_un_seul_ticket():
    M = [_match(f"p{i}", KO, BUTS, BUTS, cats=[("total_plus_1.5", 1.40, 0.81, None)], paris=[("total_plus_1.5", 1.40)]) for i in range(8)]
    d = T.construire(_pages(M), MAINTENANT)
    assert T.designations(_pages(M)) == [] and [t["cle"] for t in d["tickets"]] == ["accueil_1"] and d["tickets"][0]["selection"] == []
    assert "max_categories" not in d and not hasattr(T, "ticket_categories") and d["methode"] == "accord"


def test_jour_suivant_quand_plus_rien_aujourd_hui():
    M = [_match(f"m{i}", "2026-12-09T18:00:00Z", BUTS, BUTS, paris=[("total_plus_1.5", 1.4)]) for i in range(6)]
    d = T.construire(_pages(M, sigma=[_sg(f"m{i}", "over_under_1.5|plus", 1.4, "2026-12-09T18:00:00Z") for i in range(6)]), MAINTENANT)
    assert d["jour"] == "2026-12-09" and len(d["tickets"][0]["selection"]) == 5


def _ecrire(base, pages):
    S = {}
    for k, v in pages.items():
        (base / k).mkdir(parents=True)
        (base / k / T.FICHIER.get(k, "pronostics.json")).write_text(json.dumps(v))
        S[k] = base / k
    return S


def test_gel_scores_et_bilan(tmp_path):
    M = [_match(f"m{i}", "2026-12-08T12:00:00Z", BUTS, BUTS, paris=[("total_plus_1.5", 1.4)]) for i in range(5)]
    S = [_sg(f"m{i}", "over_under_1.5|plus", 1.4, "2026-12-08T12:00:00Z") for i in range(5)]
    acc = tmp_path / "accueil"
    d = T.pipeline(MAINTENANT, _ecrire(tmp_path / "a", _pages(M, sigma=S)), acc)
    assert not d["gele"] and len(d["tickets"][0]["selection"]) == 5 and d["methode"] == "accord"
    d2 = T.pipeline(datetime(2026, 12, 8, 12, 30, tzinfo=timezone.utc), _ecrire(tmp_path / "b", _pages([])), acc)
    assert d2["gele"] and len(d2["tickets"][0]["selection"]) == 5                 # premier match commencé : rien ne change
    fini = [{**m, "statut": "termine", "resultat": {"buts_dom": 2, "buts_ext": 1 if i else 0}} for i, m in enumerate(M)]
    lendemain = datetime(2026, 12, 9, 6, 0, tzinfo=timezone.utc)
    d3 = T.pipeline(lendemain, _ecrire(tmp_path / "c", _pages(fini)), acc)
    assert d3["tickets"][0]["bilan"] == {"tickets": 1, "gagnes": 1, "paris": 5, "paris_gagnes": 5, "rendement_par_ticket": round(1.4 ** 5 - 1, 4)}
    assert json.loads((acc / "scores.json").read_text())["m0"] == [2, 0]
    d4 = T.pipeline(lendemain, _ecrire(tmp_path / "d", _pages([])), acc)            # la page Verdict a oublié les matchs : scores gardés
    assert d4["tickets"][0]["bilan"]["gagnes"] == 1


def test_bilan_ignore_les_jours_d_avant_la_methode(tmp_path):
    h = tmp_path / "historique"
    h.mkdir()
    ancien = {"jour": "2026-12-07", "recommande": {"cle": "accueil_recommande", "selection": []},
              "tickets": [{"cle": "accueil_1", "cote_totale": 2.0, "selection": [{"match_id": "q", "source": "verdict", "marche_cle": "N2", "cote": 2.0}]}]}
    (h / "2026-12-07.json").write_text(json.dumps(ancien))
    assert T.bilan(h, "2026-12-09", {"q": [0, 0]}) == {}
