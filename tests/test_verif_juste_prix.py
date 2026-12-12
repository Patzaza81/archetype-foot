"""Tests de verif_juste_prix.py (onglet « −3,5 buts » d'Analyse Verdict, Patrick, 12/12/2026) : juste prix Betfair du moins de 3,5,
lecture du fichier de Football-Data, rapprochement des équipes, registre en ajout seulement (avant le coup d'envoi), contrôle de qualité,
onglet seulement si la cote BetPawa (>= 1,26) est au-dessus du juste prix, sélection gelée « moins35 », autres onglets inchangés."""
import json, os, sys
import unittest.mock as mk
import pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import verif_juste_prix as VJ
import verif_pronostic as v

P = VJ.charger()
EN_TETE = "Div,Date,Time,HomeTeam,AwayTeam,BFEH,BFED,BFEA,BFE>2.5,BFE<2.5\n"
CORR = {"divisions": {"E0": {"equipes": {"Arsenal": {"matchendirect": "Arsenal FC"}, "Chelsea": {"matchendirect": "Chelsea FC"}, "Spurs": {"matchendirect": "Tottenham"}}}}}
REF = {"moins25": 2.0, "plus25": 2.0, "1": 2.5, "N": 3.4, "2": 3.0}         # match équilibré, 2,5 buts à 50/50


def ligne(dom="Arsenal", ext="Chelsea", date="21/11/2026", c=REF, div="E0"):
    return f"{div},{date},15:00,{dom},{ext},{c['1']},{c['N']},{c['2']},{c['plus25']},{c['moins25']}\n"


def match(mid="m1", jour="2026-11-21", ko=None, dom="Arsenal FC", ext="Chelsea FC", x12=None):
    return {"match_id": mid, "date": jour, "coup_d_envoi_utc": ko or f"{jour}T15:00:00Z", "domicile": dom, "exterieur": ext,
            "cotes_betpawa": {"1x2": x12 or {"1": 2.4, "N": 3.3, "2": 2.9}}}


# ---------------------------------------------------------------- le modèle figé
def test_modele_du_depot_present_et_calibre():
    assert P and len(P["modele"]["coefficients"]) == 6 and P["modele"]["calibrage"]["matchs"] > 100000
    for t in P["modele"]["calibrage"]["controle"]: assert abs(t["annonce"] - t["observe"]) < 0.01     # annoncé = observé à 1 point près

@pytest.mark.parametrize("pu, attendu", [(0.30, (0.45, 0.62)), (0.50, (0.68, 0.80)), (0.70, (0.84, 0.94))])
def test_probabilite_plausible(pu, attendu):
    c = {"moins25": 1 / pu, "plus25": 1 / (1 - pu), "1": 2.5, "N": 3.4, "2": 3.0}
    assert attendu[0] < VJ.probabilite(c, P) < attendu[1]

def test_probabilite_monte_avec_le_moins_de_2_5():
    L = [VJ.probabilite({**REF, "moins25": 1 / p, "plus25": 1 / (1 - p)}, P) for p in (0.3, 0.4, 0.5, 0.6, 0.7)]
    assert L == sorted(L) and len(set(L)) == 5

@pytest.mark.parametrize("cle", ["moins25", "plus25", "1", "N", "2"])
def test_probabilite_sans_une_cote(cle):
    assert VJ.probabilite({**REF, cle: None}, P) is None

def test_marge_retiree():             # mêmes chances, marges différentes : même juste prix
    a = VJ.probabilite(REF, P); b = VJ.probabilite({k: x / 1.06 for k, x in REF.items()}, P)
    assert abs(a - b) < 1e-9


# ---------------------------------------------------------------- le fichier de Football-Data
@pytest.mark.parametrize("bom", ["", "﻿", "ï»¿"])          # sans marque, marque lue en UTF-8, marque lue en latin-1
def test_lire_fixtures_avec_ou_sans_bom(bom):
    L = VJ.lire_fixtures(bom + EN_TETE + ligne())
    assert len(L) == 1 and L[0]["div"] == "E0" and L[0]["date"] == "2026-11-21" and L[0]["cotes"] == REF

@pytest.mark.parametrize("mauvaise", [ligne(c={**REF, "N": ""}), ligne(c={**REF, "moins25": "1.0"}), ligne(date="2026-11-21"), ligne(dom="")])
def test_lire_fixtures_ligne_incomplete_ignoree(mauvaise):
    assert VJ.lire_fixtures(EN_TETE + mauvaise) == []

def test_annee_sur_deux_chiffres():
    assert VJ.lire_fixtures(EN_TETE + ligne(date="21/11/26"))[0]["date"] == "2026-11-21"


# ---------------------------------------------------------------- rapprochement des équipes
@pytest.mark.parametrize("jour", ["2026-11-20", "2026-11-21", "2026-11-22"])      # un jour près : heure anglaise contre jour du match
def test_relier_meme_match(jour):
    I = VJ.index_fixtures(VJ.lire_fixtures(EN_TETE + ligne()), CORR)
    assert VJ.relier(match(jour=jour), I)["domicile_fd"] == "Arsenal"

@pytest.mark.parametrize("x", [match(jour="2026-11-23"), match(dom="Chelsea FC", ext="Arsenal FC"), match(ext="Tottenham")])
def test_relier_autre_match(x):
    I = VJ.index_fixtures(VJ.lire_fixtures(EN_TETE + ligne()), CORR)
    assert VJ.relier(x, I) is None

def test_equipe_non_reliee_ou_division_inconnue_ignoree():
    assert VJ.index_fixtures(VJ.lire_fixtures(EN_TETE + ligne(ext="Inconnu") + ligne(div="X9")), CORR) == {}

def test_deux_lignes_sur_la_meme_cle_retirees():               # le doute n'est jamais tranché au hasard
    assert VJ.index_fixtures(VJ.lire_fixtures(EN_TETE + ligne() + ligne(c={**REF, "N": 3.6})), CORR) == {}


# ---------------------------------------------------------------- registre en ajout seulement
def test_releve_avant_le_coup_d_envoi_seulement(tmp_path):
    j = str(tmp_path / "r.jsonl"); t = EN_TETE + ligne() + ligne("Spurs", "Arsenal")
    M = [match(), match("m2", dom="Tottenham", ext="Arsenal FC", ko="2026-11-21T09:00:00Z")]
    assert VJ.actualiser(M, "2026-11-21T10:00:00Z", texte=t, P=P, corr=CORR, chemin=j) == 1                  # m2 a commencé : aucun relevé
    R = VJ.lire_registre(j); assert [r["match_id"] for r in R] == ["m1"] and R[0]["p_juste"] == round(VJ.probabilite(REF, P), 4)
    assert VJ.verifier_registre(j) == []

def test_releve_seulement_si_le_juste_prix_change(tmp_path):
    j = str(tmp_path / "r.jsonl"); t = EN_TETE + ligne()
    assert VJ.actualiser([match()], "2026-11-20T10:00:00Z", texte=t, P=P, corr=CORR, chemin=j) == 1
    assert VJ.actualiser([match()], "2026-11-20T22:00:00Z", texte=t, P=P, corr=CORR, chemin=j) == 0
    assert VJ.actualiser([match()], "2026-11-21T08:00:00Z", texte=EN_TETE + ligne(c={**REF, "moins25": 1.8, "plus25": 2.2}), P=P, corr=CORR, chemin=j) == 1
    assert len(VJ.lire_registre(j)) == 2 and VJ.verifier_registre(j) == []

@pytest.mark.parametrize("texte", ["", None])
def test_sans_fichier_rien_n_est_ecrit(tmp_path, texte):
    j = str(tmp_path / "r.jsonl")
    with mk.patch.object(VJ, "telecharger", return_value=None):
        assert VJ.actualiser([match()], "2026-11-20T10:00:00Z", texte=texte, P=P, corr=CORR, chemin=j) == 0
    assert not os.path.exists(j)

def test_registre_altere_detecte(tmp_path):
    j = str(tmp_path / "r.jsonl"); VJ.actualiser([match()], "2026-11-20T10:00:00Z", texte=EN_TETE + ligne(), P=P, corr=CORR, chemin=j)
    texte = open(j, encoding="utf-8").read(); assert '"p_juste":0.' in texte
    open(j, "w", encoding="utf-8").write(texte.replace('"p_juste":0.', '"p_juste":0.9', 1))
    assert VJ.verifier_registre(j) == [0]

def test_releve_ecrit_apres_le_coup_d_envoi_ignore(tmp_path):        # même écrit à la main dans le fichier, un relevé tardif ne compte pas
    j = tmp_path / "r.jsonl"
    j.write_text(json.dumps({"match_id": "m1", "coup_d_envoi_utc": "2026-11-21T15:00:00Z", "releve_le": "2026-11-21T16:00:00Z", "p_juste": 0.7}) + "\n", encoding="utf-8")
    assert VJ.releves(str(j)) == {}


# ---------------------------------------------------------------- évaluation face à la cote BetPawa
def _registre(tmp_path, c=REF):
    j = str(tmp_path / "r.jsonl"); VJ.actualiser([match()], "2026-11-20T10:00:00Z", texte=EN_TETE + ligne(c=c), P=P, corr=CORR, chemin=j); return j

@pytest.mark.parametrize("marge", [0.01, 0.05, 0.20])
def test_au_dessus_du_juste_prix(tmp_path, marge):
    j = _registre(tmp_path); cj = 1 / VJ.probabilite(REF, P)
    r = VJ.evaluer(match(), round(cj * (1 + marge), 2), chemin=j)
    assert r["au_dessus"] and r["ecart"] > 0 and abs(r["cote_juste"] - cj) < 0.01

@pytest.mark.parametrize("marge", [-0.01, -0.05, -0.20])
def test_au_dessous_du_juste_prix(tmp_path, marge):
    j = _registre(tmp_path); cj = 1 / VJ.probabilite(REF, P)
    r = VJ.evaluer(match(), round(cj * (1 + marge), 2), chemin=j)
    assert not r["au_dessus"] and r["ecart"] < 0

@pytest.mark.parametrize("x12", [{"1": 1.02, "N": 18.0, "2": 70.0}, {"1": 1.3, "N": 5.0, "2": 9.0}, {"1": 9.0, "N": 5.0, "2": 1.3}])
def test_cote_prise_en_direct_ou_autre_match_ecartee(tmp_path, x12):        # contrôle de qualité : 1X2 trop loin de la référence
    assert VJ.evaluer(match(x12=x12), 1.80, chemin=_registre(tmp_path)) is None

@pytest.mark.parametrize("x12", [{"1": 2.4, "N": 3.3, "2": 2.9}, {"1": 2.1, "N": 3.4, "2": 3.4}, {"1": 2.8, "N": 3.3, "2": 2.5}])
def test_1x2_proche_accepte(tmp_path, x12):
    assert VJ.evaluer(match(x12=x12), 1.80, chemin=_registre(tmp_path)) is not None

def test_sans_releve_ou_sans_cote(tmp_path):
    j = _registre(tmp_path)
    assert VJ.evaluer(match("autre"), 1.8, chemin=j) is None and VJ.evaluer(match(), None, chemin=j) is None


# ---------------------------------------------------------------- l'onglet dans la fiche du match
def _x(cote35):
    L = lambda dom, d0: [{"domicile": dom, "date": f"2026-{d0}-{i + 1:02d}", "saison": "2627", "buts_marques": 1, "buts_encaisses": 1} for i in range(6)]
    return {"match_id": "m1", "date": "2026-11-21", "coup_d_envoi_utc": "2026-11-21T15:00:00Z", "domicile": "Arsenal FC", "exterieur": "Chelsea FC", "competition": "Ch",
            "cotes_betpawa": {"1x2": {"1": 2.4, "N": 3.3, "2": 2.9}, **({"over_under_3.5": {"moins": cote35, "plus": 2.6}} if cote35 else {})},
            "assemblage": {"saison_football_data": "2627", "equipe_dom": {"matchs": L(True, "10")}, "equipe_ext": {"matchs": L(False, "10")}}}

def _fiche(tmp_path, cote35, registre=True):
    j = _registre(tmp_path) if registre else str(tmp_path / "vide.jsonl")
    with mk.patch.object(VJ, "REGISTRE", j):
        return v.fiche_match(_x(cote35), "2026-11-21T06:00:00Z", {"cote_min": 1.26, "sans_regles": True}, {"Ch": [("2026-10-01", 3)] * 40})

@pytest.mark.parametrize("cote", [1.60, 1.75, 2.10])                           # juste prix de REF : environ 1,35
def test_fiche_cote_au_dessus_du_juste_prix(tmp_path, cote):
    p = _fiche(tmp_path, cote)["moins35"]["pari"]
    assert p["marche"] == "total_moins_3.5" and p["cote"] == cote and p["juste_prix"]["au_dessus"] and p["juste_prix"]["ecart"] > 0 and "reussite_dom" in p

@pytest.mark.parametrize("cote", [1.10, 1.20, None])                           # au-dessous du juste prix, ou pas de cote
def test_fiche_cote_au_dessous_pas_d_onglet(tmp_path, cote):
    assert "moins35" not in _fiche(tmp_path, cote)

@pytest.mark.parametrize("cote", [1.25, 1.20, 1.10])                           # au-dessus d'un juste prix bas, mais sous la cote minimale de la page
def test_fiche_sous_la_cote_minimale_pas_d_onglet(tmp_path, cote):
    c = {**REF, "moins25": 1.2, "plus25": 5.5}                                   # match très fermé : juste prix vers 1,08
    j = _registre(tmp_path, c)
    with mk.patch.object(VJ, "REGISTRE", j):
        f = v.fiche_match(_x(cote), "2026-11-21T06:00:00Z", {"cote_min": 1.26, "sans_regles": True}, {"Ch": [("2026-10-01", 3)] * 40})
    assert VJ.evaluer(_x(cote), cote, chemin=j)["au_dessus"] and "moins35" not in f

def test_fiche_sans_releve_pas_d_onglet(tmp_path):
    assert "moins35" not in _fiche(tmp_path, 1.80, registre=False)

def test_fiche_les_autres_onglets_ne_changent_pas(tmp_path):
    a, b = _fiche(tmp_path, 1.80), _fiche(tmp_path, 1.80, registre=False)
    assert "moins35" in a and {k: a[k] for k in a if k != "moins35"} == b


# ---------------------------------------------------------------- sélection gelée « moins35 » et bilan réel
def test_selection_moins35_gelee_avec_son_juste_prix(tmp_path, monkeypatch):
    j = str(tmp_path / "sel.jsonl")
    pari = {"marche": "total_moins_3.5", "cote": 1.8, "taux": 0.7, "verdict": "TIENT", "juste_prix": {"p_juste": 0.62, "cote_juste": 1.613, "ecart": 0.116, "releve_le": "2026-11-20T10:00:00Z", "au_dessus": True}}
    m1 = {"match_id": "m1", "date": "2026-11-20", "coup_d_envoi_utc": "2026-11-20T18:00:00Z", "statut": "a_venir", "paris": {}, "moins35": {"pari": pari}}
    m2 = {**m1, "match_id": "m2", "moins35": None}
    assert v.geler_selections({"genere_le": "2026-11-20T10:00:00Z", "matchs": [m1, m2]}, chemin=j) == 1
    r = v.lire_journal(j)[0]
    assert r["selection"] == "moins35" and r["paris"] == [{"marche": "total_moins_3.5", "cote": 1.8, "verdict": "TIENT", "taux": 0.7, "p_juste": 0.62, "cote_juste": 1.613, "ecart": 0.116, "releve_le": "2026-11-20T10:00:00Z"}]
    import p1_page_donnees
    monkeypatch.setattr(p1_page_donnees, "scores", lambda flux: {"m1": {"buts_dom": 2, "buts_ext": 1}})
    b = v.bilan_selections(j)["moins35"]; assert b["paris"] == 1 and b["reussis"] == 1 and b["rapport"] == 0.8
    monkeypatch.setattr(p1_page_donnees, "scores", lambda flux: {"m1": {"buts_dom": 3, "buts_ext": 1}})
    assert v.bilan_selections(j)["moins35"]["rapport"] == -1.0


def test_page_web_a_l_onglet():
    js = open(os.path.join(os.path.dirname(VJ.__file__), "archetype_verif.js"), encoding="utf-8").read()
    assert '["moins35", "−3,5 buts"]' in js and "function noteMoins35" in js and '["moins35", "Onglet −3,5 buts"]' in js
