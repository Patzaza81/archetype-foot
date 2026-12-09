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


# ------------------------------------------------------------------ sources réelles, horodatage, empreintes
import datetime as dt
import shutil
import subprocess

from archetype_selector import best as BEST
from archetype_selector import journal as JO

MAINTENANT = dt.datetime(2026, 12, 10, 8, 0, tzinfo=dt.timezone.utc)
KO = "2026-12-10T18:00:00Z"


def _flux(tmp_path, cotes, pris_le="2026-12-10T07:00:00Z", ko=KO, score=(2, 0)):
    d = tmp_path / "data" / "archive_test"; d.mkdir(parents=True)
    x = {"m1": {"match_id": "m1", "date": "2026-12-10", "competition": "Test", "domicile": "A", "exterieur": "B", "coup_d_envoi_utc": ko,
                "score": {"buts_dom": score[0], "buts_ext": score[1]} if score else None, "cotes_betpawa": cotes, "run": {"pris_le": pris_le}}}
    with gzip.open(d / "2026-12-10.json.gz", "wt") as f:
        json.dump(x, f)
    return str(d)


def _chaine(lignes):
    out, prec = [], ""
    for c in lignes:
        e = S.empreinte_chainee(prec, c); out.append(json.dumps({**c, "empreinte": e}, ensure_ascii=False)); prec = e
    return "\n".join(out) + "\n"


def test_controle_horodatage():
    assert S.controle_horodatage("2026-12-10T07:00:00Z", KO) is None
    assert S.controle_horodatage(None, KO) == "sans heure de gel"
    assert S.controle_horodatage("2026-12-10T07:00:00Z", None) == "sans heure de coup d'envoi"
    assert S.controle_horodatage(KO, KO) == "gelée au coup d'envoi ou après"
    assert S.controle_horodatage("2026-12-10T19:00:00+00:00", KO) == "gelée au coup d'envoi ou après"


def test_journaux_horodatage_versions_et_empreintes(tmp_path):
    F = S.flux(_flux(tmp_path, {"double_chance": {"1N": 1.22}, "handicap_0.5": {"domicile": 1.27}}))
    assert F["m1"]["score"] == (2, 0) and F["m1"]["cotes_prises_le"] == "2026-12-10T07:00:00Z"
    assert S.meilleure_cote(F["m1"]["cotes"], M.sig_de("1N")) == 1.27
    v = tmp_path / "data" / "verif_pronostics"; v.mkdir(parents=True)
    base = {"match_id": "m1", "marche": "1N", "verdict": "TIENT", "coup_d_envoi_utc": KO}
    (v / "journal.jsonl").write_text(_chaine([{**base, "cote": 1.22, "gele_le": "2026-12-09T07:00:00Z"},
                                              {**base, "cote": 1.27, "gele_le": "2026-12-10T07:00:00Z"},
                                              {**base, "cote": 1.40, "gele_le": "2026-12-10T18:30:00Z"},        # gelée après le coup d'envoi
                                              {**base, "marche": "2", "cote": 3.0}]), encoding="utf-8")        # non horodatée
    s = tmp_path / "data" / "sigma"; s.mkdir()
    (s / "journal.jsonl").write_text(json.dumps({"type": "pronostic", "match_id": "m1", "gele_le": "2026-12-10T06:00:00Z",
                                                 "fiche": {"statut": "retenu", "marche": "handicap_0.5|domicile", "cote": 1.27, "coup_d_envoi_utc": KO}}) + "\n",
                                     encoding="utf-8")
    L, R = S.journaux(F, racine=str(tmp_path))
    assert len(L) == 2 and all(r["gagne"] for r in L)
    ver = [r for r in L if r["moteur"] == "Verdict"][0]
    assert ver["cote"] == 1.27 and ver["versions"] == 2 and len(ver["empreinte"]) == 64   # dernière version gelée avant le coup d'envoi
    sig = [r for r in L if r["moteur"] == "Sigma"][0]
    assert sig["empreinte"] == S.sha256((s / "journal.jsonl").read_text(encoding="utf-8").strip()) and sig["source"].endswith(":1")
    assert sorted(r["motif"] for r in R) == ["gelée au coup d'envoi ou après", "sans heure de gel"]
    # journal altéré : à partir de la ligne modifiée, plus rien n'est accepté
    t = (v / "journal.jsonl").read_text(encoding="utf-8").replace('"cote": 1.27', '"cote": 1.29')
    (v / "journal.jsonl").write_text(t, encoding="utf-8")
    L, R = S.journaux(F, racine=str(tmp_path))
    assert [r["cote"] for r in L if r["moteur"] == "Verdict"] == [1.22]
    assert "après une rupture de la chaîne d'empreintes" in {r["motif"] for r in R}


# ------------------------------------------------------------------ neutralisation des moteurs sans historique
def test_moteurs_non_calibres_neutralises():
    C = K.table([_c("Sigma", "1N", 1.27), _c("Omega", "handicap_0.5|domicile", 1.35), _c("Sigma Europe", "1N", 1.40),
                 _c("Omega", "2", 3.0, gagne=False), _c("Sigma Europe", "total_plus_1.5", 1.30, match="b")])
    cal = ["Sigma", "Élites", "Verdict", "Catégories", "Best sélection"]
    P = K.regrouper(C, cal)
    x = P[(P.match == "a") & (P.canon == "1N")].iloc[0]
    assert x.moteurs == "Sigma" and x.n_moteurs == 1 and x.cote == 1.27 and x.n_opposes == 0 and bool(x.eligible)   # ni accord, ni cote, ni désaccord
    assert x.non_calibres == "Omega+Sigma Europe"
    seuls = P[~P.eligible.astype(bool)]
    assert set(zip(seuls.match, seuls.canon)) == {("a", "2"), ("b", "total_plus_1.5")} and (seuls.code == 0).all()
    assert K.regrouper(C).query("canon == '1N'").cote.max() == 1.40          # sans neutralisation : la cote d'Omega/SE comptait
    from archetype_selector.apprentissage import moteurs_calibres
    Q = K.regrouper(C).assign(saison=2020)
    assert moteurs_calibres(Q, [2020]) == ["Sigma", "Omega", "Sigma Europe"]


# ------------------------------------------------------------------ Best sélection
def _page_best():
    def p(marche, taux, score=None, verdict="TIENT", exclu=False, vu=0.8, seuil=0.7, cote=1.3):
        return {"marche": marche, "taux": taux, "cote": cote, "verdict": verdict, "matrice": {"score": score, "exclu": exclu},
                "categorie": {"taux_vu": vu, "seuil": seuil, "marge": round(vu - seuil, 3), "vus": [10, int(taux * 100)]}}
    M_ = []
    for k in range(24):
        paris = [p("1N", 0.8 - k / 100), p("dom_plus_0.5", 0.75, exclu=(k % 2 == 0)),
                 p("total_moins_3.5", 0.72, vu=0.6 if k % 3 == 0 else 0.8), p("N2&total_plus_1.5", 0.71, verdict="NE TIENT PAS" if k == 4 else "TIENT")]
        paris = ([p("total_plus_1.5", 0.7 + k / 100, score=0.6 + k / 50)] if k % 4 == 0 else []) + (paris if k % 5 else paris[2:])
        M_.append({"match_id": f"m{k}", "statut": "a_venir" if k != 7 else "termine", "coup_d_envoi_utc": f"2026-12-1{k % 2}T{18 + k % 5}:00:00Z",
                   "categories": {"paris": paris}})
    return {"matchs": M_}


def test_best_selection_regles():
    B = BEST.calculer(_page_best())
    assert "m7" not in B                                                          # match terminé : pas candidat
    par = {}
    for mid, b in B.items():
        par.setdefault((b["marche"], b["jour"]), []).append(b["rang"])
    assert all(len(v) <= BEST.PAR_JOUR for v in par.values())
    assert BEST.jour_cameroun("2026-12-10T23:30:00Z") == "2026-12-11"
    assert len(set(B)) == len(B)                                                  # un pari par match


@pytest.mark.skipif(shutil.which("node") is None, reason="Node absent : équivalence avec le JavaScript non vérifiable ici")
def test_best_selection_identique_au_javascript(tmp_path):
    racine = os.path.join(os.path.dirname(__file__), "..")
    page = _page_best(); f = tmp_path / "page.json"; f.write_text(json.dumps(page), encoding="utf-8")
    r = subprocess.run(["node", os.path.join(os.path.dirname(__file__), "outils", "best_selection.js"), os.path.join(racine, "archetype_verif.js"), str(f)],
                       capture_output=True, text=True, check=True)
    js = json.loads(r.stdout); py = BEST.calculer(page)
    assert len({v["marche"] for v in py.values()}) >= 3                          # plusieurs marchés de Best sélection en jeu
    assert {k: (v["pari"]["marche"], v["rang"], v["jour"]) for k, v in py.items()} == {k: (v["marche"], v["rang"], v["jour"]) for k, v in js.items()}


# ------------------------------------------------------------------ classement du jour, cotes vérifiées, journal immuable
def _modele(tmp_path, seuil, calibres=("Sigma", "Élites", "Verdict", "Catégories", "Best sélection")):
    m = Modele(30, marches=["1N"]); m.noms = ["constante", "prix (logit 1/cote)", "marché 1N"] + [f"moteur {e}" for e in
         ["Sigma", "Élites", "Verdict TIENT", "Verdict RÉSERVE", "Catégories", "Best sélection", "Omega", "Sigma Europe"]] + \
        ["accord (moteurs en plus)", "désaccord (moteurs opposés)", "Verdict : ne tient pas"]
    m.coef = np.zeros(len(m.noms)); m.coef[1] = 1.0
    chemin = tmp_path / "modele.json"
    chemin.write_text(json.dumps({"origine": "test", "seuil": seuil, "reference": "Sigma", "reference_reussite": 0.74, "moteurs_calibres": list(calibres),
                                  "modele": m.vers_json()}), encoding="utf-8")
    return str(chemin)


def _sorties(tmp_path, sigma=None, omega=None, genere_le="2026-12-10T07:30:00Z"):
    for dossier, a_venir in (("sigma", sigma or []), ("omega", omega or [])):
        D = tmp_path / "data" / dossier; D.mkdir(parents=True, exist_ok=True)
        (D / "pronostics.json").write_text(json.dumps({"genere_le": genere_le, "a_venir": a_venir}), encoding="utf-8")


SIGMA_1N = [{"match_id": "m1", "statut": "retenu", "marche": "double_chance|1N", "cote": 1.26, "coup_d_envoi_utc": KO}]


def test_classement_jour_bout_en_bout(tmp_path):
    from archetype_selector.__main__ import classement_jour
    F = S.flux(_flux(tmp_path, {"handicap_0.5": {"domicile": 1.30}}))
    _sorties(tmp_path, sigma=SIGMA_1N)
    for seuil, retenus in ((0.5, 1), (0.99, 0)):
        out = classement_jour("2026-12-10", F, _modele(tmp_path, seuil), racine=str(tmp_path), maintenant=MAINTENANT)
        assert out["retenus"] == retenus and (out["message"] == AUCUNE) == (retenus == 0)
        r = out["classement"][0]
        assert r["cote"] == 1.30 and r["cote_betpawa"]["marche"] == "handicap_0.5|domicile"          # meilleure cote BetPawa vérifiée
        assert r["cote_betpawa"]["prise_le"] == "2026-12-10T07:00:00Z" and r["entrees"][0]["moteur"] == "Sigma"
        assert out["sources"]["Sigma"]["statut"] == "présent" and out["sources"]["Best sélection"]["statut"] == "absent"
    # match déjà commencé : écarté et signalé
    out = classement_jour("2026-12-10", F, _modele(tmp_path, 0.5), racine=str(tmp_path), maintenant=dt.datetime(2026, 12, 10, 18, 5, tzinfo=dt.timezone.utc))
    assert out["classement"] == [] and out["deja_commences"] == ["m1"]


def test_cote_non_verifiable_ou_trop_basse(tmp_path):
    from archetype_selector.__main__ import classement_jour
    F = S.flux(_flux(tmp_path, {"handicap_0.5": {"domicile": 1.30}}, pris_le="2026-12-10T09:00:00Z"))   # relevé postérieur à la sélection
    _sorties(tmp_path, sigma=SIGMA_1N)
    r = classement_jour("2026-12-10", F, _modele(tmp_path, 0.5), racine=str(tmp_path), maintenant=MAINTENANT)["classement"][0]
    assert not r["retenu"] and r["motif"] == "cote BetPawa non vérifiable au moment de la sélection" and r["probabilite"] is None
    F["m1"].update(cotes_prises_le="2026-12-10T07:00:00Z", cotes={"double_chance": {"1N": 1.21}})
    r = classement_jour("2026-12-10", F, _modele(tmp_path, 0.5), racine=str(tmp_path), maintenant=MAINTENANT)["classement"][0]
    assert not r["retenu"] and r["motif"].startswith("meilleure cote BetPawa vérifiée 1.21")


def test_omega_seul_affiche_jamais_retenu(tmp_path):
    from archetype_selector.__main__ import classement_jour
    F = S.flux(_flux(tmp_path, {"1x2": {"2": 3.0}, "double_chance": {"1N": 1.30}}))
    _sorties(tmp_path, omega=[{"match_id": "m1", "coup_d_envoi_utc": KO, "principal": {"cle": ["double_chance", "1N"], "cote": 1.30}}])
    out = classement_jour("2026-12-10", F, _modele(tmp_path, 0.01), racine=str(tmp_path), maintenant=MAINTENANT)
    r = out["classement"][0]
    assert out["retenus"] == 0 and not r["retenu"] and r["non_calibres"] == "Omega" and "sans historique de calibration" in r["motif"]
    assert out["sources"]["Omega"]["calibre"] is False


def test_journal_immuable_verifie_et_bilan(tmp_path):
    from archetype_selector.__main__ import classement_jour
    F = S.flux(_flux(tmp_path, {"handicap_0.5": {"domicile": 1.30}}))
    _sorties(tmp_path, sigma=SIGMA_1N)
    out = classement_jour("2026-12-10", F, _modele(tmp_path, 0.5), racine=str(tmp_path), maintenant=MAINTENANT)
    j = str(tmp_path / "journal.jsonl")
    corps = JO.lignes_du_gel(out, out["modele_sha256"], out["moteurs_calibres"])
    assert JO.doublon(corps, j) is None
    JO.ajouter(corps, j)
    assert JO.doublon(corps, j)["run"] == corps[0]["run"]                                    # relance identique : reconnue, geler n'écrit rien
    v = JO.verifier(j)
    assert v["valide"] and v["gels"] == 1 and v["pronostics"] == 1 and v["lignes"] == 2
    b = JO.bilan(F, j)
    assert b["retenus"] == {"regles": 1, "gagnes": 1, "reussite": 1.0, "cote_moyenne": 1.3}
    j2 = str(tmp_path / "journal2.jsonl"); JO.ajouter(corps, j2); JO.ajouter(corps, j2)        # écrit de force deux fois : détecté
    v2 = JO.verifier(j2)
    assert not v2["valide"] and v2["chaine_intacte"] and {a["motif"][:3] for a in v2["anomalies"]} == {"gel", "mat"}
    t = open(j, encoding="utf-8").read().replace('"retenu":true', '"retenu":false', 1)
    open(j, "w", encoding="utf-8").write(t)
    v = JO.verifier(j)
    assert not v["valide"] and v["rupture_ligne"] == 2
    with pytest.raises(ValueError):
        JO.ajouter([{"type": "run"}], j)


# ------------------------------------------------------------------ calibration et contrôle par marché
def test_calibration_par_marche_et_seuils_propres():
    from archetype_selector.selecteur import N_MIN_MARCHE, calibration_par_marche, n_min_calibration, seuils_lignes, taux_calibre
    assert N_MIN_MARCHE == n_min_calibration() == 1801                 # réussite d'un marché mesurée à ± 2 points (IC 95 %)
    rng = np.random.default_rng(0); n = 4000
    p = rng.uniform(0.6, 0.85, 2 * n)
    canon = np.array(["A"] * n + ["B"] * n + ["C"] * 0)
    g = rng.random(2 * n) < np.where(canon == "A", p, p - 0.05)     # B surestimé de 5 points
    canon = np.concatenate([canon, ["C"] * 50]); p = np.concatenate([p, np.full(50, 0.8)]); g = np.concatenate([g, np.ones(50, bool)])
    t = calibration_par_marche(canon, p, g, cible=0.74)
    assert t["A"]["statut"] == t["B"]["statut"] == "suffisante" and t["C"]["statut"] == "insuffisante" and "seuil" not in t["C"]
    assert t["B"]["seuil"] > t["A"]["seuil"] + 0.02                    # le marché surestimé doit monter plus haut pour la même fiabilité
    assert abs(taux_calibre(0.8, t["A"]["paliers"]) - 0.8) < 0.05
    s = seuils_lignes(np.array(["A", "B", "C", "D"]), t, 0.75, "exclure")
    assert s[0] == t["A"]["seuil"] and s[1] == t["B"]["seuil"] and np.isinf(s[2]) and np.isinf(s[3])
    assert seuils_lignes(np.array(["C"]), t, 0.75, "global")[0] == 0.75


def _historique(blocs):
    """blocs : [(marché, n, réussite, premier jour)] -> canon, p, gagné, jour (un pronostic par jour, réussite répartie uniformément)."""
    c, p, g, j = [], [], [], []
    for m, n, r, d0 in blocs:
        k = round(n * r); gg = np.zeros(n, bool); gg[np.linspace(0, n - 1, k).round().astype(int)] = True
        c += [m] * n; p += [0.76] * n; g += list(gg); j += list(pd.date_range(d0, periods=n).strftime("%Y-%m-%d"))
    return np.array(c), np.array(p), np.array(g), np.array(j)


def test_controle_marches_aucune_suspension_sur_petit_echantillon():
    from archetype_selector.selecteur import N_MIN_SUSPENSION, avis_marche, controle_marches
    assert N_MIN_SUSPENSION == 100
    # le cas réel 1N & total_moins_2.5 : 2 retenus, 2 perdus -> plus jamais suspendu
    c, p, g, j = _historique([("1N&total_moins_2.5", 2, 0.0, "2024-10-22")])
    t = controle_marches(c, p, g, seuil=0.74, cible=0.7422, jours=j)["1N&total_moins_2.5"]
    assert not t["suspendu"] and t["statut"] == "insuffisante" and "il en faut au moins 100" in t["controle"]
    assert avis_marche("1N&total_moins_2.5", {"1N&total_moins_2.5": t})[1] is None
    # 99 retenus à 40 % : toujours pas de suspension
    c, p, g, j = _historique([("faible", 99, 0.4, "2020-01-01")])
    assert not controle_marches(c, p, g, 0.74, 0.74, j)["faible"]["suspendu"]


def test_controle_marches_historique_insuffisant_reste_selectionnable():
    from archetype_selector.selecteur import avis_marche, controle_marches
    c, p, g, j = _historique([("court", 300, 0.75, "2020-01-01")])
    t = controle_marches(c, p, g, 0.74, 0.74, j)
    i, motif = avis_marche("court", t)
    assert t["court"]["statut"] == "insuffisante" and not t["court"]["suspendu"] and motif is None and "pas un jugement" in i["note"]
    i, motif = avis_marche("jamais_vu", t)                       # aucun historique : sélectionnable, pas « mauvais »
    assert motif is None and i["statut"] == "sans historique"


def test_controle_marches_suspend_un_marche_reellement_faible_et_confirme():
    from archetype_selector.selecteur import avis_marche, controle_marches
    c, p, g, j = _historique([("bon", 2000, 0.75, "2015-01-01"), ("faible", 400, 0.60, "2015-01-01")])
    t = controle_marches(c, p, g, seuil=0.74, cible=0.74, jours=j)
    assert t["bon"]["statut"] == "suffisante" and not t["bon"]["suspendu"]
    f = t["faible"]
    assert f["suspendu"] and f["borne_haute_retenus"] < 0.74 and len(f["periodes_retenus"]) == 2
    assert all(q["reussite"] < 0.74 for q in f["periodes_retenus"]) and f["periodes_retenus"][0]["au"] < f["periodes_retenus"][1]["du"]
    assert "suspendu" in avis_marche("faible", t)[1]
    i, motif = avis_marche("faible", t, suspension_active=False)   # suspension désactivée : alerte, reste sélectionnable
    assert motif is None and "déficit significatif et répété" in i["alerte"]
    assert not controle_marches(c, p, g, 0.74, 0.74)["faible"]["suspendu"]          # sans dates : pas de confirmation possible


def test_controle_marches_deficit_non_repete_pas_de_suspension():
    from archetype_selector.selecteur import controle_marches
    # 400 retenus : 200 à 50 % puis 200 à 80 % -> déficit global significatif, mais la seconde période atteint la cible
    c1, p1, g1, j1 = _historique([("m", 200, 0.50, "2015-01-01")]); c2, p2, g2, j2 = _historique([("m", 200, 0.80, "2016-01-01")])
    t = controle_marches(np.r_[c1, c2], np.r_[p1, p2], np.r_[g1, g2], 0.74, 0.70, np.r_[j1, j2])["m"]
    assert t["borne_haute_retenus"] < 0.70 and not t["suspendu"] and "non confirmé" in t["controle"]


def test_un_par_match_prefere_le_pari_au_dessus_du_seuil_de_son_marche():
    P = pd.DataFrame({"match": ["a", "a"], "canon": ["X", "Y"], "cote": [1.3, 1.3]})
    assert un_par_match(P, np.array([0.76, 0.75])).iloc[0].canon == "X"
    assert un_par_match(P, np.array([0.76, 0.75]), np.array([0.80, 0.74])).iloc[0].canon == "Y"


def test_classement_jour_controle_par_marche(tmp_path):
    from archetype_selector.__main__ import classement_jour
    F = S.flux(_flux(tmp_path, {"handicap_0.5": {"domicile": 1.30}}))
    _sorties(tmp_path, sigma=SIGMA_1N)
    chemin = _modele(tmp_path, 0.5); d = json.loads(open(chemin, encoding="utf-8").read())
    base = {"n": 500, "reussite": 0.75, "wilson": 0.71, "retenus": 400, "reussite_retenus": 0.75, "borne_haute_retenus": 0.79, "periodes_retenus": []}
    faible = {**base, "statut": "suffisante", "reussite_retenus": 0.6, "borne_haute_retenus": 0.65, "suspendu": True,
              "periodes_retenus": [{"du": "2015-01-01", "au": "2016-01-01", "n": 200, "reussite": 0.6}, {"du": "2016-01-02", "au": "2017-01-01", "n": 200, "reussite": 0.6}]}
    for table, active, retenu, attendu in (({"1N": {**base, "statut": "insuffisante", "suspendu": False}}, True, True, None),
                                           ({}, True, True, None),                                   # sans historique : sélectionnable
                                           ({"1N": faible}, True, False, "marché suspendu"),
                                           ({"1N": faible}, False, True, None)):                     # suspension désactivée : alerte
        d["controle_marches"] = table; d["suspension_marches_active"] = active; open(chemin, "w", encoding="utf-8").write(json.dumps(d))
        r = classement_jour("2026-12-10", F, chemin, racine=str(tmp_path), maintenant=MAINTENANT)["classement"][0]
        assert r["retenu"] == retenu and (attendu is None or r["motif"].startswith(attendu)) and (attendu or not r.get("motif"))
        assert r["calibration_marche"]["statut"] == (table["1N"]["statut"] if table else "sans historique")
        if table and not active:
            assert "suspension désactivée" in r["calibration_marche"]["alerte"]


# ------------------------------------------------------------------ productivité : le plus de gagnants sans dégrader la fiabilité
def test_seuil_ensemble_maximise_le_volume_a_reussite_d_ensemble_tenue():
    from archetype_selector.selecteur import seuil_ensemble
    p = np.array([0.90, 0.85, 0.80, 0.75, 0.70, 0.65]); g = np.array([1, 1, 1, 1, 0, 0])
    assert seuil_ensemble(p, g, 0.80) == 0.70            # 4 gagnants sur 5 = 80 % : on garde 5 pronostics, pas seulement les 4 sûrs
    assert seuil_ensemble(p, g, 1.0) == 0.75
    assert seuil_ensemble(p, g, 0.5) == 0.65 and seuil_ensemble(np.array([0.7]), np.array([0]), 0.5) == 1.0
    assert seuil_ensemble(np.array([0.8, 0.7, 0.7]), np.array([1, 1, 0]), 0.9) == 0.8     # jamais de coupure entre deux probabilités égales


def test_seuil_productif_respecte_le_plancher():
    from archetype_selector.selecteur import plancher_moteurs, seuil_productif
    det = {"Sigma": {"n": 9000, "reussite": 0.74}, "Élites": {"n": 300, "reussite": 0.80}, "Catégories": {"n": 12000, "reussite": 0.70},
           "Verdict TIENT": {"n": 70000, "reussite": 0.68}}
    assert plancher_moteurs(det, "Sigma") == 0.70        # Élites, trop rare, ne fixe pas le plancher
    assert plancher_moteurs({"Verdict TIENT": {"n": 5000, "reussite": 0.68}}, "Verdict TIENT") == 0.68   # seul moteur : règle unitaire
    rng = np.random.default_rng(1); p = rng.uniform(0.5, 0.9, 20000); g = rng.random(20000) < p
    s0 = seuil_productif(p, g, cible=0.70, plancher=0.0); s1 = seuil_productif(p, g, cible=0.70, plancher=0.68)
    assert s1 >= s0 and abs(s1 - 0.68) < 0.03            # aucun pronostic dont la réussite réelle est sous le plancher
    assert g[p >= s1].mean() >= 0.70 - 1e-9


def test_geler_ecrit_avant_d_afficher(tmp_path, monkeypatch):
    import archetype_selector.__main__ as CLI
    out = {"jour": "2026-12-10", "gele_le": "2026-12-10T07:00:00Z", "modele_sha256": "0" * 64, "moteurs_calibres": [], "sources": {},
           "deja_commences": [], "seuil": 0.7, "reference": "x", "retenus": 0, "message": AUCUNE, "classement": []}
    monkeypatch.setattr(CLI, "classement_jour", lambda jour: out)
    monkeypatch.setattr(CLI, "_afficher", lambda o: (_ for _ in ()).throw(BrokenPipeError()))
    sortie, journal = tmp_path / "c" / "classement.json", tmp_path / "journal.jsonl"
    with pytest.raises(BrokenPipeError):
        CLI.main(["geler", "--jour", "2026-12-10", "--sortie", str(sortie), "--journal", str(journal)])
    assert sortie.exists() and JO.verifier(str(journal))["valide"] and JO.verifier(str(journal))["gels"] == 1


def _workflow():
    return open(os.path.join(os.path.dirname(__file__), "..", ".github", "workflows", "selector.yml"), encoding="utf-8").read()


def test_workflow_automatique_n_ecrit_que_dans_data_selector():
    y = _workflow()
    assert 'workflows: ["Calibration P1 (mode parallèle)"]' in y and "branches: [main]" in y and "workflow_dispatch" in y
    assert "python -m archetype_selector geler" in y and "python -m archetype_selector verifier" in y and "python -m archetype_selector bilan" in y
    adds = [l.strip() for l in y.splitlines() if "git add" in l]
    assert adds == ["git add data/selector"]
    assert "TZ=Africa/Douala" in y and 'for K in 3 2 1 0; do' in y and 'date -d "+$K day"' in y    # aujourd'hui + 3 jours, à chaque passage
    # garde testée + double barrière ; groupe de concurrence propre (ne peut pas annuler un pipeline en attente) ; contrôles avant push
    assert "automatisation.py declenchement" in y and "needs.garde.outputs.lancer == 'true'" in y
    assert "github.event.workflow_run.conclusion == 'success'" in y and "github.event.workflow_run.head_branch == 'main'" in y
    assert "group: archetype-selector" in y and "pipeline-archetype-foot" not in y
    assert "automatisation.py perimetre origin/main" in y and "git rebase --abort" in y
    assert y.index("verifier > /dev/null || {") > y.index("git pull --rebase") and y.index("perimetre origin/main") < y.index("git push origin HEAD:main")


# Passages réels de l'API GitHub (Patzaza81/archetype-foot, branche main), réduits aux champs lus par la garde.
_PIPELINES = [{"id": i, "head_branch": "main", "status": "completed", "conclusion": c, "updated_at": u} for i, c, u in [
    (48235919066, "success", "2026-12-09T07:25:08Z"), (48007033448, "success", "2026-12-08T07:54:36Z"),
    (47993352613, "success", "2026-12-08T06:35:37Z"), (47989786928, "cancelled", "2026-12-08T04:59:56Z"),
    (47735210171, "success", "2026-12-07T04:06:04Z"), (47444659649, "success", "2026-12-05T01:25:53Z"),
    (47438978831, "failure", "2026-12-04T23:04:33Z"), (47317313381, "success", "2026-12-04T13:10:18Z")]]
_DEPOT = "Patzaza81/archetype-foot"


def _calibration(id_, cree, conclusion="success", branche="main", depot=_DEPOT, event="workflow_run"):
    return {"workflow_run": {"id": id_, "name": "Calibration P1 (mode parallèle)", "conclusion": conclusion, "head_branch": branche,
                             "event": event, "created_at": cree, "head_repository": {"full_name": depot}}}


def test_declenchement_quatre_cas_et_pipeline_amont():
    from archetype_selector.automatisation import decision
    d = lambda ev, ch, ref="refs/heads/main", pip=_PIPELINES: decision(ev, ch, _DEPOT, ref, pip)
    # 1. calibration réussie sur main (passage réel 48251844984 du 09/12, après le pipeline réussi 48235919066) : gel
    ok, motif = d("workflow_run", _calibration(48251844984, "2026-12-09T07:25:14Z"))
    assert ok and "48235919066" in motif
    # 2. calibration échouée, annulée (réel : 47443703181), hors délai : jamais de gel
    for c in ("failure", "cancelled", "timed_out", "skipped", None):
        ok, motif = d("workflow_run", _calibration(47443703181, "2026-12-04T23:04:37Z", conclusion=c))
        assert not ok and "aucun gel" in motif
    # 3. calibration réussie sur une autre branche, ou depuis un fork, ou lancée par une pull request : pas de gel
    assert not d("workflow_run", _calibration(1, "2026-12-09T07:25:14Z", branche="selector/archetype-selector"))[0]
    assert not d("workflow_run", _calibration(1, "2026-12-09T07:25:14Z", depot="autre/archetype-foot"))[0]
    assert not d("workflow_run", _calibration(1, "2026-12-09T07:25:14Z", event="pull_request"))[0]
    # 4. lancement manuel : autorisé depuis main seulement
    assert d("workflow_dispatch", {})[0] and not d("workflow_dispatch", {}, ref="refs/heads/selector/archetype-selector")[0]
    # pipeline amont : la calibration part après CHAQUE fin du pipeline, même en échec. Cas réels :
    ok, motif = d("workflow_run", _calibration(47990779846, "2026-12-08T05:00:00Z"))       # 08/12 05:00, réussie après un pipeline annulé
    assert not ok and "47989786928" in motif and "'cancelled'" in motif
    ok, motif = d("workflow_run", _calibration(48003509413, "2026-12-08T06:35:39Z"))       # 06:35, après la relance réussie : gel
    assert ok and "47993352613" in motif
    ok, motif = d("workflow_run", _calibration(47443703181, "2026-12-04T23:04:37Z"))       # 04/12, après le pipeline en échec
    assert not ok and "47438978831" in motif and "'failure'" in motif
    # API injoignable ou aucun pipeline connu : refus ; autre workflow ou autre événement : refus
    assert not d("workflow_run", _calibration(48251844984, "2026-12-09T07:25:14Z"), pip=None)[0]
    assert not d("workflow_run", _calibration(48251844984, "2026-12-09T07:25:14Z"), pip=[])[0]
    autre = _calibration(1, "2026-12-09T07:25:14Z"); autre["workflow_run"]["name"] = "Pipeline quotidien Archetype Foot"
    assert not d("workflow_run", autre)[0] and not d("push", {})[0] and not d("schedule", {})[0]


def test_declenchement_ligne_de_commande_ecrit_la_sortie_github(tmp_path, monkeypatch):
    import archetype_selector.automatisation as A
    ev = tmp_path / "event.json"; ev.write_text(json.dumps(_calibration(48251844984, "2026-12-09T07:25:14Z", conclusion="failure")), encoding="utf-8")
    out, res = tmp_path / "out", tmp_path / "resume"
    for k, v in {"GITHUB_EVENT_NAME": "workflow_run", "GITHUB_EVENT_PATH": str(ev), "GITHUB_REPOSITORY": _DEPOT, "GITHUB_REF": "refs/heads/main",
                 "GITHUB_OUTPUT": str(out), "GITHUB_STEP_SUMMARY": str(res)}.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(A, "_pipelines", lambda depot, jeton: _PIPELINES)
    assert A.main(["declenchement"]) == 0 and out.read_text() == "lancer=false\n" and "refusé" in res.read_text()
    ev.write_text(json.dumps(_calibration(48251844984, "2026-12-09T07:25:14Z")), encoding="utf-8")
    assert A.main(["declenchement"]) == 0 and out.read_text().endswith("lancer=true\n")


def test_perimetre_du_push():
    from archetype_selector.automatisation import PERIMETRE, hors_perimetre
    assert hors_perimetre([PERIMETRE + "journal.jsonl", PERIMETRE + "classements/2026-12-10.json", ""]) == []
    assert hors_perimetre([PERIMETRE + "bilan.json", "index.html", PERIMETRE.rstrip("/") + "_autre/x.json"]) == sorted(["index.html", PERIMETRE.rstrip("/") + "_autre/x.json"])


def _sortie_gel(jour, cote=1.30, gele_le="2026-12-10T07:00:00Z"):
    return {"jour": jour, "gele_le": gele_le, "modele_sha256": "0" * 64, "moteurs_calibres": ["Verdict"], "sources": {}, "deja_commences": [],
            "seuil": 0.7, "reference": "x", "retenus": 1, "message": None,
            "classement": [{"rang": 1, "match": "m1", "sig": "3", "marche": "1N", "cote": cote, "probabilite": 0.8, "retenu": True, "motif": None,
                            "coup_d_envoi_utc": f"{jour}T20:00:00Z", "domicile": "A", "exterieur": "B", "moteurs": "Verdict"}]}


def test_relance_du_workflow_sans_doublon_ni_corruption(tmp_path, monkeypatch):
    """Relances du même jour : une relance identique n'ajoute rien ; un vrai changement (cote) ajoute un gel ; la chaîne reste
    valide et le bilan règle chaque match une seule fois, avec le dernier gel avant le coup d'envoi."""
    import archetype_selector.__main__ as CLI
    sortie, journal = tmp_path / "classements" / "2026-12-10.json", tmp_path / "journal.jsonl"
    etat = {"out": _sortie_gel("2026-12-10")}
    monkeypatch.setattr(CLI, "classement_jour", lambda jour: json.loads(json.dumps(etat["out"])))
    monkeypatch.setattr(CLI, "_afficher", lambda o: None)
    gel = lambda: CLI.main(["geler", "--jour", "2026-12-10", "--sortie", str(sortie), "--journal", str(journal)])
    gel(); premier = sortie.read_bytes(); taille = journal.stat().st_size
    etat["out"]["gele_le"] = "2026-12-10T09:00:00Z"; gel()                    # relance deux heures plus tard, rien n'a changé
    assert journal.stat().st_size == taille and sortie.read_bytes() == premier
    etat["out"] = _sortie_gel("2026-12-10", cote=1.33, gele_le="2026-12-10T11:00:00Z"); gel()   # la cote a bougé : nouveau gel
    v = JO.verifier(str(journal))
    assert v["valide"] and v["gels"] == 2 and v["pronostics"] == 2
    assert json.loads(sortie.read_text(encoding="utf-8"))["gele_le"] == "2026-12-10T11:00:00Z"
    b = JO.bilan({"m1": {"score": [1, 0]}}, str(journal))
    assert len(b["pronostics"]) == 1 and b["pronostics"][0]["cote"] == 1.33 and b["retenus"]["regles"] == 1


def test_etape_de_publication_du_workflow(tmp_path):
    """Exécute le vrai script de l'étape « Commit et push » de selector.yml dans un dépôt jetable : seul data/selector part sur
    main, même si un autre fichier suivi a été modifié ; un push concurrent sur main (autre workflow) est intégré par rebase ;
    un journal altéré bloque la publication."""
    racine = os.path.join(os.path.dirname(__file__), "..")
    L = _workflow().splitlines(); i = next(k for k, l in enumerate(L) if l.strip().startswith("- name: Commit et push"))
    assert L[i + 1].strip() == "run: |"
    ind = len(L[i + 2]) - len(L[i + 2].lstrip()); bloc = []
    for l in L[i + 2:]:                                   # bloc « run: | » : lignes indentées jusqu'à l'étape suivante
        if l.strip() and len(l) - len(l.lstrip()) < ind:
            break
        bloc.append(l[ind:])
    pas = "\n".join(bloc)
    pas = pas.replace("sleep $((i * 15))", "sleep 0")
    sh = lambda cmd, cwd: subprocess.run(cmd, cwd=cwd, shell=True, capture_output=True, text=True)
    origine, a, b = tmp_path / "origine.git", tmp_path / "a", tmp_path / "b"
    sh(f"git init -q --bare -b main {origine}", tmp_path)
    sh(f"git clone -q {origine} a", tmp_path); shutil.copytree(os.path.join(racine, "archetype_selector"), a / "archetype_selector",
                                                             ignore=shutil.ignore_patterns("__pycache__"))
    dossier = a / "data" / "selector"; dossier.mkdir(parents=True)
    JO.ajouter(JO.lignes_du_gel(_sortie_gel("2026-12-10"), "0" * 64, ["Verdict"]), str(dossier / "journal.jsonl"))
    (a / "index.html").write_text("page\n")
    sh("git config user.name t && git config user.email t@t && git add -A && git commit -qm init && git push -q origin main", a)
    sh(f"git clone -q {origine} b && cd b && git config user.name t && git config user.email t@t", tmp_path)
    # gel du jour dans a ; pendant ce temps un autre workflow publie sur main (dans b)
    JO.ajouter(JO.lignes_du_gel(_sortie_gel("2026-12-11"), "0" * 64, ["Verdict"]), str(dossier / "journal.jsonl"))
    (a / "index.html").write_text("modifié par erreur\n")
    (b / "autre.json").write_text("{}"); sh("git add autre.json && git commit -qm autre && git push -q origin main", b)
    r = sh(pas, a)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "::warning::" in r.stdout and "index.html" in r.stdout and (a / "index.html").read_text() == "modifié par erreur\n"
    publie = sh("git fetch -q origin && git diff --name-only HEAD~1 origin/main && git log --format=%s origin/main", a).stdout.split()
    assert "data/selector/journal.jsonl" in publie and "index.html" not in publie and "autre" in publie
    assert sh("git show origin/main:index.html", a).stdout == "page\n"
    # journal altéré : rien n'est publié
    t = (dossier / "journal.jsonl").read_text(encoding="utf-8").replace('"cote":1.3', '"cote":1.4', 1)
    (dossier / "journal.jsonl").write_text(t, encoding="utf-8")
    avant = sh("git rev-parse origin/main", a).stdout
    r = sh(pas, a)
    assert r.returncode != 0 and "journal invalide" in r.stdout and sh("git fetch -q origin && git rev-parse origin/main", a).stdout == avant


def test_modele_de_production_present_et_lisible():
    from archetype_selector.__main__ import MODELE, charger_modele
    if not os.path.exists(MODELE):
        pytest.skip("modèle non appris")
    m, d, sha = charger_modele()
    assert 0.5 < d["seuil"] < 1 and d["reference"] and m.coef is not None and len(sha) == 64
    assert "Omega" not in d["moteurs_calibres"] and "Sigma Europe" not in d["moteurs_calibres"]
    t = d["controle_marches"]
    assert {"12", "1N", "total_plus_1.5"} <= {m for m, v in t.items() if v["statut"] == "suffisante"}
    assert not t["1N&total_moins_2.5"]["suspendu"] and t["1N&total_moins_2.5"]["retenus"] < 100       # 2 pertes : plus suspendu
    assert all(v["retenus"] >= 100 and len(v["periodes_retenus"]) == 2 for v in t.values() if v["suspendu"])
    assert d["suspension_marches_active"] is False
    assert d["regle_seuil"] == "ensemble+plancher" and d["plancher"] < d["seuil"] < d["seuil_unitaire"]
    assert d["historique_seuil"]["reussite"] >= d["reference_reussite"]


def test_page_selector_libelles_et_donnees(tmp_path):
    """La page selector.html lit les fichiers du sélecteur et écrit chaque marché en mots simples (même sens que marches.py)."""
    racine = os.path.join(os.path.dirname(__file__), "..")
    html = open(os.path.join(racine, "selector.html"), encoding="utf-8").read()
    js = open(os.path.join(racine, "af-selector.js"), encoding="utf-8").read()
    assert 'href="selector.html" aria-current="page"' in html and "af-selector.js" in html and "af-selector.css" in html
    assert "classements/" in js and "bilan.json" in js and "modele.json" in js
    if not shutil.which("node"):
        pytest.skip("node absent")
    i, j = js.index("  function buts(n)"), js.index("  // ------------------------------------------------------------------ données d'un jour")
    f = tmp_path / "libelles.js"
    f.write_text(js[i:j] + "\nconsole.log(JSON.stringify(process.argv.slice(2).map(m => libelle(m, 'A', 'B'))));\n", encoding="utf-8")
    cas = {"1N": "A ou nul", "N2": "B ou nul", "12": "Pas de match nul", "1": "A gagne",
           "total_moins_3.5": "3 buts au maximum dans le match", "total_plus_1.5": "Au moins 2 buts dans le match",
           "cage_dom_non": "B marque", "cage_ext_non": "A marque", "dom_moins_1.5": "A marque 1 but au maximum", "ext_moins_0.5": "B ne marque pas",
           "N2&total_plus_1.5": "B ou nul et au moins 2 buts dans le match", "handicap_1.5|domicile": "A ne perd pas par 2 buts d'écart ou plus",
           "handicap_-1.5|exterieur": "B ne perd pas par 2 buts d'écart ou plus", "handicap_-1.5|domicile": "A gagne par 2 buts d'écart ou plus",
           "handicap_0.5|exterieur": "B gagne", "handicap_3issues_-2|2": "B ne perd pas par 2 buts d'écart ou plus", "handicap_3issues_-1|1": "A gagne par 2 buts d'écart ou plus"}
    r = subprocess.run(["node", str(f)] + list(cas), capture_output=True, text=True, check=True)
    assert dict(zip(cas, json.loads(r.stdout))) == cas
    # noms affichés comme sur BetPawa, à partir du marché exact du relevé de cote (ou du nom canonique à défaut)
    i2, j2 = js.index("  function ligneBP(x)"), js.index("  function marcheBP(l)")
    g = tmp_path / "noms.js"
    g.write_text(js[i2:j2] + "\nconsole.log(JSON.stringify(JSON.parse(process.argv[2]).map(([c, m]) => nomBetpawa(c, m, 'A', 'B'))));\n", encoding="utf-8")
    noms = {("over_under_3.5|moins", "total_moins_3.5"): "Total buts : -3.5", ("over_under_1.5|plus", "total_plus_1.5"): "Total buts : +1.5",
            ("double_chance|1N", "1N"): "Double chance : 1X", ("double_chance|N2", "N2"): "Double chance : X2", ("double_chance|12", "12"): "Double chance : 12",
            ("1x2|1", "1"): "1X2 : 1", ("over_under_domicile_2.5|moins", "dom_moins_2.5"): "A marque -2.5 buts",
            ("over_under_exterieur_0.5|plus", "cage_dom_non"): "B marque +0.5 buts", ("cages_inviolees_domicile|non", "cage_dom_non"): "Cage inviolée A : Non",
            ("btts|Oui", "btts_oui"): "Les deux équipes marquent : Oui", ("handicap_-1.5|exterieur", "handicap_-1.5|exterieur"): "Handicap : B +1.5",
            ("handicap_1.5|domicile", "handicap_1.5|domicile"): "Handicap : A +1.5", ("dc_total_4.5|1N|moins", "1N&total_moins_4.5"): "Double chance : 1X & Total buts : -4.5",
            ("1x2_total_1.5|1|plus", "1&total_plus_1.5"): "1X2 : 1 & Total buts : +1.5",
            (None, "ext_moins_1.5"): "B marque -1.5 buts", (None, "N2&total_plus_1.5"): "Double chance : X2 & Total buts : +1.5", (None, "cage_ext_non"): "Cage inviolée B : Non"}
    r = subprocess.run(["node", str(g), json.dumps(list(noms))], capture_output=True, text=True, check=True)
    assert dict(zip(noms, json.loads(r.stdout))) == noms
    # même sens que la définition Python des marchés, sur tous les scores de 0-0 à 5-5
    sens = {"cage_dom_non": lambda h, a: a > 0, "cage_ext_non": lambda h, a: h > 0, "handicap_1.5|domicile": lambda h, a: h - a > -2,
            "handicap_-1.5|exterieur": lambda h, a: a - h >= -1, "handicap_-1.5|domicile": lambda h, a: h - a >= 2,
            "handicap_0.5|exterieur": lambda h, a: a > h, "handicap_3issues_-2|2": lambda h, a: a - h >= -1, "handicap_3issues_-1|1": lambda h, a: h - a >= 2}
    for m, f_ in sens.items():
        s = M.sig_de(m)
        assert all(M.gagne_sig(s, h, a) == f_(h, a) for h in range(6) for a in range(6)), m


def test_onglet_selector_juste_apres_accueil_sur_toutes_les_pages():
    """L'onglet Selector est sur chaque page de la barre commune, juste après Accueil, et reste collé au bord quand la barre défile."""
    import glob
    import re
    racine = os.path.join(os.path.dirname(__file__), "..")
    pages = [p for p in sorted(glob.glob(os.path.join(racine, "*.html"))) if 'class="af-nav"' in open(p, encoding="utf-8").read()]
    assert len(pages) >= 10
    for p in pages:
        liens = re.findall(r'<a href="([^"]+\.html)"', re.search(r'<nav class="af-nav".*?</nav>', open(p, encoding="utf-8").read(), re.S).group(0))
        assert liens[:2] == ["index.html", "selector.html"], os.path.basename(p)
    css = open(os.path.join(racine, "af-barre.css"), encoding="utf-8").read()
    assert ".af-nav a.af-nav-selector{position:sticky;left:0" in css
