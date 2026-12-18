"""Onglet « Trident + Sigma » (moteur_trident/sigma.py) : favori, scénarios A et B, cote minimale, règlement côté extérieur."""
from moteur_trident import regle as R, sigma as TS

P = R.charger()["trident_sigma"]


def _x(cotes, dom="Alpha", ext="Beta"):
    return {"match_id": "m1", "date": "2026-12-20", "domicile": dom, "exterieur": ext, "cotes_betpawa": cotes}


def _mes(hGF=2.2, hGA=0.8, aGF=1.0, aGA=1.6):
    return {"h_GF": hGF, "h_GA": hGA, "a_GF": aGF, "a_GA": aGA}


COTES = {"over_under_domicile_1.5": {"plus": 1.40}, "over_under_exterieur_1.5": {"plus": 1.55},
         "dc_total_4.5": {"1N|moins": 1.35, "N2|moins": 1.45}}
VICTOIRE_DOM = ("Sigma", "Alpha gagne", TS.ensemble_sigma("1x2|1"))
VICTOIRE_EXT = ("Sigma", "Beta gagne", TS.ensemble_sigma("1x2|2"))
DC_U45_DOM = ("Trident", "Domicile ou nul + moins de 4,5 buts", TS.ensemble_trident("1N_u45"))
MOINS35 = ("Trident", "Moins de 3,5 buts", TS.ensemble_trident("u35"))


def _sc(paris):
    return sorted(p["scenario"] for p in paris)


# ---------- favori ----------
def test_favori_domicile_exterieur_et_desaccord():
    assert TS.favori([("S", VICTOIRE_DOM[2])]) == "dom"
    assert TS.favori([("S", VICTOIRE_EXT[2])]) == "ext"
    assert TS.favori([("S", DC_U45_DOM[2])]) == "dom"
    assert TS.favori([("S", VICTOIRE_DOM[2]), ("T", VICTOIRE_EXT[2])]) is None      # désaccord : aucun favori
    assert TS.favori([("T", MOINS35[2])]) is None                                  # un pari de buts seul ne désigne personne
    assert TS.favori([]) is None


# ---------- scénario A : doit passer ----------
def test_A_victoire_et_favori_a_2_buts():
    r = TS.evaluer(_x(COTES), [VICTOIRE_DOM], _mes(hGF=2.0), P)
    assert [p["scenario"] for p in r] == ["A"] and r[0]["cote"] == 1.40 and r[0]["libelle"] == "Alpha marque 2 buts ou plus"


def test_A_cote_exterieur():
    r = TS.evaluer(_x(COTES), [VICTOIRE_EXT], _mes(aGF=2.5, hGF=1.0), P)
    assert _sc(r) == ["A"] and r[0]["groupe"] == "over_under_exterieur_1.5" and r[0]["cote"] == 1.55


def test_A_avec_les_deux_moteurs():
    assert "A" in _sc(TS.evaluer(_x(COTES), [VICTOIRE_DOM, MOINS35], _mes(hGF=2.3), P))


# ---------- scénario A : doit échouer ----------
def test_A_favori_sous_2_buts():
    assert "A" not in _sc(TS.evaluer(_x(COTES), [VICTOIRE_DOM], _mes(hGF=1.99), P))


def test_A_sans_signal_de_buts():                                                   # double chance + moins de 4,5 : aucun « plus de »
    assert "A" not in _sc(TS.evaluer(_x(COTES), [DC_U45_DOM], _mes(hGF=3.0), P))


def test_A_cote_trop_basse():
    c = {**COTES, "over_under_domicile_1.5": {"plus": 1.25}}
    assert "A" not in _sc(TS.evaluer(_x(c), [VICTOIRE_DOM], _mes(hGF=2.5), P))


# ---------- scénario B : doit passer ----------
def test_B_adversaire_faible():
    r = TS.evaluer(_x(COTES), [DC_U45_DOM], _mes(aGF=1.4, hGA=0.862), P)            # 1,4 + 0,862 = 2,262 : limite incluse
    assert _sc(r) == ["B"] and r[0]["cote"] == 1.35 and r[0]["libelle"] == "Alpha ou nul + moins de 4,5 buts"


def test_B_cote_exterieur():
    n2 = ("Sigma", "Beta ou nul et moins de 4,5 buts", TS.ensemble_sigma("dc_total_4.5|N2|moins"))
    r = TS.evaluer(_x(COTES), [n2], _mes(hGF=1.0, aGA=1.0), P)
    assert _sc(r) == ["B"] and r[0]["issue"] == "N2|moins" and r[0]["cote"] == 1.45


def test_B_avec_victoire():
    assert "B" in _sc(TS.evaluer(_x(COTES), [VICTOIRE_DOM, DC_U45_DOM], _mes(aGF=0.9, hGA=0.9, hGF=1.5), P))


# ---------- scénario B : doit échouer ----------
def test_B_adversaire_trop_fort():
    assert "B" not in _sc(TS.evaluer(_x(COTES), [DC_U45_DOM], _mes(aGF=1.5, hGA=0.8), P))       # 2,3 > 2,262


def test_B_sans_signal_adversaire():                                                # une victoire seule ne dit rien des buts de l'adversaire
    assert "B" not in _sc(TS.evaluer(_x(COTES), [VICTOIRE_DOM], _mes(aGF=0.5, hGA=0.5, hGF=1.0), P))


def test_B_moteurs_en_desaccord():
    assert TS.evaluer(_x(COTES), [VICTOIRE_EXT, DC_U45_DOM], _mes(aGF=0.5, hGA=0.5), P) == []


# ---------- règlement ----------
def test_reglement_des_deux_cotes():
    a_dom = {"marche": "fav_2plus", "lieu_favori": "dom"}; a_ext = {"marche": "fav_2plus", "lieu_favori": "ext"}
    b_ext = {"marche": "fav_dc_u45", "lieu_favori": "ext"}
    assert TS.gagne(a_dom, 2, 0) and not TS.gagne(a_dom, 1, 3)
    assert TS.gagne(a_ext, 0, 2) and not TS.gagne(a_ext, 3, 1)
    assert TS.gagne(b_ext, 1, 1) and TS.gagne(b_ext, 0, 4) and not TS.gagne(b_ext, 2, 1) and not TS.gagne(b_ext, 2, 3)
