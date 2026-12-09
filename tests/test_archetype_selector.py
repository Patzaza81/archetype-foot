# -*- coding: utf-8 -*-
"""ARCHETYPE Selector (expérimental) : normalisation des marchés, regroupement, modèle, seuil, absence de fuite, sources réelles, classement du jour."""
import gzip
import json
import os

import numpy as np
import pandas as pd
import pytest

from archetype_selector import candidats as K
from archetype_selector import marches as M
from archetype_selector import sources as S
from archetype_selector.modele import Modele, choisir_lambda, validation_chronologique, wilson
from archetype_selector.selecteur import AUCUNE, apprendre_seuil, classement, isotone, reference, sortie_jour, un_par_match


# ------------------------------------------------------------------ normalisation
def test_marches_verdict_identiques_au_moteur():
    import verif_pronostic as V
    for m, k in V.IDX.items():
        s = M.sig_de(m)
        assert s is not None, m
        for h in range(11):
            for a in range(11):
                assert M.gagne_sig(s, h, a) == bool(V.TABLE[h, a, k]), (m, h, a)


def test_marches_sigma_identiques_au_moteur():
    import moteur_sigma.regle as SR
    cles = ["1x2|1", "double_chance|N2", "handicap_-1.5|exterieur", "handicap_3issues_-2|2", "over_under_domicile_2.5|moins",
            "cages_inviolees_exterieur|non", "dc_total_4.5|1N|moins", "handicap_0.5|domicile", "over_under_1.5|plus"]
    for c in cles:
        k, i = c.split("|", 1)
        for h in range(8):
            for a in range(8):
                assert M.gagne_sig(M.sig_de(c), h, a) == SR.gagne(k, i, h, a), (c, h, a)


def test_marches_elites_identiques_au_moteur():
    import moteur_elites.suivi as ES
    for m, d in ES.MARCHES.items():
        assert all(M.gagne_sig(M.sig_de(m), h, a) == bool(d["gagne"](h, a)) for h in range(8) for a in range(8)), m


def test_memes_paris_sous_des_noms_differents():
    un_x = {M.sig_de(x) for x in ("1N", "double_chance|1N", "handicap_0.5|domicile", "double_chance_1x")}
    assert len(un_x) == 1
    assert M.sig_de("cage_dom_non") == M.sig_de("over_under_exterieur_0.5|plus") == M.sig_de("cages_inviolees_domicile|non")
    assert M.sig_de("1N&total_moins_4.5") == M.sig_de("dc_total_4.5|1N|moins") == M.sig_de("dc_moins_4_5")
    assert M.canonique(M.sig_de("handicap_0.5|domicile"), "?") == "1N"
    assert M.sig_de("marche_inconnu") is None


def test_paris_incompatibles():
    assert M.disjoints(M.sig_de("1"), M.sig_de("N2"))
    assert not M.disjoints(M.sig_de("1N"), M.sig_de("total_moins_2.5"))


# ------------------------------------------------------------------ regroupement
def _c(moteur, marche, cote, avis="propose", match="a", jour="2020-01-01", gagne=True):
    return dict(match=match, jour=jour, competition="E0", moteur=moteur, marche=marche, cote=cote, avis=avis, gagne=gagne)


def test_regroupement_par_pari_identique():
    C = K.table([_c("Sigma", "handicap_0.5|domicile", 1.30), _c("Élites", "double_chance_1x", 1.28),
                 _c("Verdict", "2", 3.1, "TIENT", gagne=False), _c("Verdict", "1N", 1.27, "CONTRE"), _c("Omega", "1x2|2", 1.20, gagne=False)])
    P = K.regrouper(C).set_index("canon")
    assert set(P.index) == {"1N", "2"}                       # le 1x2|2 d'Omega à 1,20 n'est pas jouable : pas un pronostic
    x = P.loc["1N"]
    assert x.moteurs == "Sigma+Élites" and x.n_moteurs == 2 and x.cote == 1.30   # meilleure cote des marchés équivalents
    assert bool(x.contre_verdict)                             # l'avis « ne tient pas » est gardé, rien n'est éliminé
    assert x.n_opposes == 2                                   # Verdict (2) et Omega (2, même non jouable) proposent l'inverse
    assert P.loc["2"].n_opposes == 2                          # Sigma et Élites s'y opposent


def test_saison_europeenne():
    assert K.saison_de("2021-08-14") == 2021 and K.saison_de("2022-05-20") == 2021


# ------------------------------------------------------------------ modèle
def _donnees(n_saisons=8, par=3000, effet_sigma=0.0, graine=0):
    rng = np.random.default_rng(graine); L = []
    for s in range(2010, 2010 + n_saisons):
        cote = rng.choice([1.26, 1.3, 1.35, 1.4, 1.5, 1.6], par)
        sig = rng.random(par) < 0.4
        p = 1 / cote * 0.95 + np.where(sig, effet_sigma, 0.0)
        g = rng.random(par) < p
        for k in range(par):
            L.append({"match": f"{s}-{k}", "jour": f"{s}-09-01", "saison": s, "competition": "E0", "sig": M.sig_de("1N"), "canon": "1N",
                      "cote": cote[k], "moteurs": "Sigma" if sig[k] else "Verdict", "n_moteurs": 1, "code": 1 if sig[k] else 4,
                      "contre_verdict": False, "n_opposes": 0, "gagne": bool(g[k])})
    return pd.DataFrame(L)


def test_effet_repete_reconnu_et_bruit_efface():
    P = _donnees(effet_sigma=0.08)
    m = Modele(30).ajuster(P)
    assert m.effets()["moteur Sigma"] > 0.2
    Q = _donnees(effet_sigma=0.0, graine=1)
    lam, pertes, _ = choisir_lambda(Q, [2015, 2016, 2017])
    assert abs(Modele(lam).ajuster(Q).effets()["moteur Sigma"]) < 0.1


def test_modele_suit_la_cote_et_se_sauvegarde():
    P = _donnees()
    m = Modele(30).ajuster(P)
    p = m.proba(P)
    assert p[P.cote.values == 1.26].mean() > p[P.cote.values == 1.6].mean()
    m2 = Modele.depuis_json(json.loads(json.dumps(m.vers_json())))
    assert np.allclose(m2.proba(P), p, atol=1e-3)


def test_validation_sans_fuite():
    """Les prédictions d'une saison ne dépendent que des saisons d'avant : changer le futur ne les change pas."""
    P = _donnees()
    q1 = validation_chronologique(P, [2014], 30)
    P2 = P.copy(); fut = P2.saison > 2014
    P2.loc[fut, "gagne"] = ~P2.loc[fut, "gagne"].astype(bool)
    q2 = validation_chronologique(P2, [2014], 30)
    assert np.allclose(q1.dropna().values, q2.dropna().values)


# ------------------------------------------------------------------ seuil et sélection
def test_isotone_et_seuil():
    p = np.array([0.5, 0.6, 0.7, 0.8, 0.9]); y = np.array([0, 1, 0, 1, 1])
    x, cal = isotone(p, y)
    assert list(cal) == [0, 0.5, 0.5, 1, 1] and np.all(np.diff(cal) >= 0)
    assert apprendre_seuil(p, y, 0.9) == 0.8
    assert apprendre_seuil(p, y, 1.01) == 1.0                 # rien n'atteint la cible : rien ne sera retenu


def test_reference_prefere_le_moteur_sur_au_petit_echantillon_chanceux():
    L = [{"match": f"s{k}", "jour": "2020-01-01", "code": 1, "gagne": k % 4 != 0, "cote": 1.3} for k in range(400)]   # Sigma 75 % sur 400
    L += [{"match": f"e{k}", "jour": "2020-01-01", "code": 2, "gagne": k != 0, "cote": 1.3} for k in range(5)]         # Élites 80 % sur 5
    nom, taux, det = reference(pd.DataFrame(L))
    assert nom == "Sigma" and abs(taux - 0.75) < 1e-9 and det["Élites"]["reussite"] == 0.8


def test_un_par_match_et_jour_sans_selection():
    P = pd.DataFrame([{"match": "a", "jour": "2026-12-10", "competition": "X", "canon": "1N", "cote": 1.3, "moteurs": "Sigma", "n_moteurs": 1,
                       "n_opposes": 0, "contre_verdict": False, "code": 1, "sig": M.sig_de("1N")},
                      {"match": "a", "jour": "2026-12-10", "competition": "X", "canon": "total_plus_1.5", "cote": 1.27, "moteurs": "Verdict", "n_moteurs": 1,
                       "n_opposes": 0, "contre_verdict": False, "code": 4, "sig": M.sig_de("total_plus_1.5")}])
    u = un_par_match(P, np.array([0.70, 0.74]))
    assert len(u) == 1 and u.iloc[0].canon == "total_plus_1.5"
    m = Modele(30, marches=[]); m.noms, _, _ = m.variables(P)[1], None, None
    m.coef = np.zeros(len(m.noms)); m.coef[1] = 1.0
    Q = classement(P, m, seuil=0.99)
    out = sortie_jour(Q, "2026-12-10", 0.99, "Sigma seul")
    assert out["retenus"] == 0 and out["message"] == AUCUNE and len(out["classement"]) == 1


def test_wilson():
    assert wilson(0, 0) == 0.0 and 0.65 < wilson(75, 100) < 0.75


# ------------------------------------------------------------------ sources réelles et classement du jour
def _flux(tmp_path, cotes):
    d = tmp_path / "data" / "archive_test"; d.mkdir(parents=True)
    x = {"m1": {"match_id": "m1", "date": "2026-12-10", "competition": "Test", "domicile": "A", "exterieur": "B", "score": {"buts_dom": 2, "buts_ext": 0},
                "cotes_betpawa": cotes}}
    with gzip.open(d / "2026-12-10.json.gz", "wt") as f:
        json.dump(x, f)
    return str(d)


def test_flux_journaux_et_meilleure_cote(tmp_path):
    F = S.flux(_flux(tmp_path, {"double_chance": {"1N": 1.22}, "handicap_0.5": {"domicile": 1.27}}))
    assert F["m1"]["score"] == (2, 0)
    assert S.meilleure_cote(F["m1"]["cotes"], M.sig_de("1N")) == 1.27
    v = tmp_path / "data" / "verif_pronostics"; v.mkdir(parents=True)
    (v / "journal.jsonl").write_text(json.dumps({"match_id": "m1", "marche": "1N", "cote": 1.22, "verdict": "TIENT"}) + "\n"
                                     + json.dumps({"match_id": "m1", "marche": "1N", "cote": 1.27, "verdict": "TIENT"}) + "\n", encoding="utf-8")
    s = tmp_path / "data" / "sigma"; s.mkdir()
    (s / "journal.jsonl").write_text(json.dumps({"type": "pronostic", "match_id": "m1", "fiche": {"statut": "retenu", "marche": "handicap_0.5|domicile", "cote": 1.27}}) + "\n", encoding="utf-8")
    L = S.journaux(F, racine=str(tmp_path))
    assert len(L) == 2 and all(r["gagne"] for r in L)
    assert [r["cote"] for r in L if r["moteur"] == "Verdict"] == [1.27]   # dernière version gelée


def test_classement_jour_bout_en_bout(tmp_path):
    from archetype_selector.__main__ import classement_jour
    F = S.flux(_flux(tmp_path, {"handicap_0.5": {"domicile": 1.30}}))
    D = tmp_path / "data" / "sigma"; D.mkdir()
    (D / "pronostics.json").write_text(json.dumps({"a_venir": [{"match_id": "m1", "statut": "retenu", "marche": "double_chance|1N", "cote": 1.26}]}), encoding="utf-8")
    m = Modele(30, marches=["1N"]); m.noms = ["constante", "prix (logit 1/cote)", "marché 1N"] + [f"moteur {e}" for e in
         ["Sigma", "Élites", "Verdict TIENT", "Verdict RÉSERVE", "Catégories", "Best sélection", "Omega", "Sigma Europe"]] + \
        ["accord (moteurs en plus)", "désaccord (moteurs opposés)", "Verdict : ne tient pas"]
    m.coef = np.zeros(len(m.noms)); m.coef[1] = 1.0
    chemin = tmp_path / "modele.json"
    for seuil, retenus in ((0.5, 1), (0.99, 0)):
        chemin.write_text(json.dumps({"origine": "test", "seuil": seuil, "reference": "Sigma", "reference_reussite": 0.74, "modele": m.vers_json()}), encoding="utf-8")
        out = classement_jour("2026-12-10", F, str(chemin), racine=str(tmp_path))
        assert out["retenus"] == retenus
        assert out["classement"][0]["cote"] == 1.30           # meilleure cote des marchés équivalents du flux
        assert (out["message"] == AUCUNE) == (retenus == 0)


def test_modele_de_production_present_et_lisible():
    from archetype_selector.__main__ import MODELE, charger_modele
    if not os.path.exists(MODELE):
        pytest.skip("modèle non appris")
    m, d = charger_modele()
    assert 0.5 < d["seuil"] < 1 and d["reference"] and m.coef is not None
