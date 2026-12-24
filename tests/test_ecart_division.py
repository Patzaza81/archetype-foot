"""Écart de division en coupe (Patrick, 23/12/2026)."""
import copy
import json

import pytest

import classements_matchs as CM
import ecart_division as ED
import verif_pronostic as V
from pat_selection import deux_marquent as DM, matrice as M


@pytest.mark.parametrize("titre,n", [("Turquie : Super Ligue", 1), ("Turquie : TFF 1. Ligue", 2), ("Turquie : 2. Ligue Groupe Rouge", 3), ("Turquie : 3. Ligue Groupe 2", 4),
    ("Angleterre : Premier League", 1), ("Angleterre : Ligue Nationale", 5), ("Angleterre : Ligue Nationale N/S Nord", 6), ("Israël : Ligat Al", 1), ("Israël : Leumit Ligue", 2),
    ("Israël : Liga Alef Nord", 3), ("Écosse : Première Division", 2), ("Écosse : 1. Ligue", 3), ("Italie : Série B", 2), ("Italie : Serie D Groupe A", 4), ("Etats-Unis : USL Ligue 1", 3),
    ("Espagne : Segunda Division", 2), ("Espagne : Segunda Ligue RFEF Groupe 1", 4), ("France : Ligue 1 McDonald's", 1), ("Croatie : Prva NL", 2), ("Hongrie : NB I", 1), ("Hongrie : NB II", 2)])
def test_niveau_des_divisions(titre, n):
    assert ED.niveau(titre) == n


@pytest.mark.parametrize("titre", ["Turquie : Ligue Inventée", "Europe : Ligue Europa", "", None])
def test_niveau_inconnu(titre):
    assert ED.niveau(titre) is None


C = "Turquie : Coupe 5e tour"


@pytest.mark.parametrize("a,b,e", [("Turquie : Super Ligue", "Turquie : 3. Ligue Groupe 2", 3), ("Turquie : 2. Ligue", "Turquie : Super Ligue", -2), ("Turquie : Super Ligue", "Turquie : Super Ligue", 0),
    ("Turquie : Inconnue Groupe 1", "Turquie : Inconnue Groupe 2", 0), ("Turquie : Super Ligue", "Turquie : Inconnue", None)])
def test_ecart(a, b, e):
    assert ED.ecart(C, a, b)["ecart"] == e


@pytest.mark.parametrize("comp", ["Turquie : Super Ligue", "Afrique : Ligue des Champions CAF Groupe A", "Europe : Ligue Europa Phase de Ligue"])
def test_sans_objet_hors_coupe_nationale(comp):
    assert ED.ecart(comp, "Turquie : Super Ligue", "Turquie : 2. Ligue") is None


def test_total_ramene_et_ordre_garde():
    L = [2, 0, 3, 4, 5, 2, 3, 1, 3]
    for f in (ED.facteur() ** -3, 1, ED.facteur() ** 2):
        R = ED.remet(L, f)
        assert sum(R) == int(sum(L) * f + .5) and min(R) >= 0
        assert all(R[i] <= R[j] + 1 for i in range(9) for j in range(9) if L[i] < L[j])
    assert ED.remet(L, 1) == L


def _m(dom, b, e, i): return {"date": f"2026-10-{i + 1:02d}", "domicile": dom, "adversaire": f"X{i}", "buts_marques": b, "buts_encaisses": e}


def _x(comp=C):
    q = lambda: {"statut": "OK", "matchs": [_m(i % 2 == 0, 2, 1, i) for i in range(12)]}
    return {"match_id": "z", "date": "2026-12-24", "coup_d_envoi_utc": "2026-12-24T18:00:00Z", "competition": comp, "domicile": "Grand", "exterieur": "Petit", "testable": True,
            "equipe_dom": q(), "equipe_ext": q(), "assemblage": {"statut": "OK", "equipe_dom": q(), "equipe_ext": q()}}


def test_archive_corrigee_vrais_scores_affiches():
    x = ED.applique(_x(), "Turquie : Super Ligue", "Turquie : 2. Ligue")
    somme = lambda q, k: sum(m[k] for m in q["matchs"])
    for bloc in (x, x["assemblage"]):
        assert somme(bloc["equipe_dom"], "buts_marques") > 24 > somme(bloc["equipe_ext"], "buts_marques")
        assert somme(bloc["equipe_dom"], "buts_encaisses") < 12 < somme(bloc["equipe_ext"], "buts_encaisses")
    assert all(m["marques"] == 2 and m["encaisses"] == 1 for m in V.derniers_matchs(x)["ext"])
    assert M.listes_carte(x)[1] == [(m["marques"], m["encaisses"]) for m in V.derniers_matchs(x, calcul=True)["ext"]] != [(2, 1)] * 6
    assert ED.applique(copy.deepcopy(x), "Turquie : Super Ligue", "Turquie : 2. Ligue") == x          # refait : même résultat, jamais corrigé deux fois


def test_meme_division_ou_championnat_inchange():
    a = ED.applique(_x(), "Turquie : Super Ligue", "Turquie : Super Ligue"); a.pop("ecart_division")
    assert a == _x() and ED.applique(_x("Turquie : Super Ligue"), None, None) == _x("Turquie : Super Ligue")


def test_division_inconnue_match_non_evalue():
    x = ED.applique(_x(), "Turquie : Super Ligue", "Turquie : Inconnue")
    assert not x["testable"] and all(not b[k]["matchs"] for b in (x, x["assemblage"]) for k in ("equipe_dom", "equipe_ext"))


def test_moteur_du_pipeline_corrige_sans_toucher_l_original():
    st = lambda t: {"competition_lue": t, "gf_domicile": 2.0, "ga_domicile": 1.0, "matchs_domicile_bruts": [_m(True, 2, 1, i) for i in range(6)], "matchs_exterieur_bruts": [_m(False, 2, 1, i) for i in range(6)]}
    S = {("G", C): st("Turquie : Super Ligue"), ("P", C): st("Turquie : 2. Ligue"), ("Z", "Turquie : Super Ligue"): {"a": 1}}
    avant = copy.deepcopy(S)
    R = ED.stats_corrigees([{"domicile": "G", "exterieur": "P", "competition": C}], S)
    assert S == avant and R[("Z", "Turquie : Super Ligue")] == {"a": 1}
    assert R[("G", C)]["gf_domicile"] > 2 > R[("P", C)]["gf_domicile"] and R[("G", C)]["ga_domicile"] < 1 < R[("P", C)]["ga_domicile"]


def test_bande_de_la_carte_et_regle_btts(tmp_path):
    x = ED.applique(_x(), "Turquie : Super Ligue", "Turquie : 2. Ligue")
    d = CM.construire([x], {}, aujourdhui="2026-12-23")["matchs"]
    assert d["z"]["div"] == [1, 3] and "dom" not in d["z"]
    p = tmp_path / "c.json"; p.write_text(json.dumps({"matchs": d}))
    assert DM.tableaux(str(p)) == {} and DM.ecart(x, {})["source"] == "calcul"
