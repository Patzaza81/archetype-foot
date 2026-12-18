"""Filtre du championnat sur le moins de 3,5 buts (Patrick, 14/12/2026, mode mesure) : filtre_championnat.py."""
import json

import filtre_championnat as FC

CFG = {"mode": "mesure", "seuil_buts": 3.0, "matchs_min": 3}
FLUX = "flux-de-test"


def fiche(mid, comp, date, ko):
    return {"match_id": mid, "competition": comp, "date": date, "coup_d_envoi_utc": ko, "domicile": "A", "exterieur": "B"}


def installer(monkeypatch, fiches, totaux):
    monkeypatch.setitem(FC._CACHE, FLUX, ({f["match_id"]: f for f in fiches}, totaux))


TOTAUX = {"Calme": [("2026-12-01", 1), ("2026-12-02", 2), ("2026-12-03", 3), ("2026-12-20", 9)],
          "Fou": [("2026-12-01", 4), ("2026-12-02", 3), ("2026-12-03", 2)],
          "Court": [("2026-12-01", 1)]}


def test_type_marche():
    assert FC.type_marche("total_moins_3.5") == FC.SEUL and FC.type_marche("moins35") == FC.SEUL and FC.type_marche("over_under_3.5|moins") == FC.SEUL
    assert FC.type_marche("1N&total_moins_3.5") == FC.COMBINE and FC.type_marche("dc_total_3.5|1N|moins") == FC.COMBINE
    assert FC.type_marche("total_moins_2.5") is None and FC.type_marche("total_plus_3.5") is None and FC.type_marche("1N&total_moins_4.5") is None


def test_moyenne_avec_les_seuls_matchs_joues_avant():
    x = fiche("m1", "Calme", "2026-12-10", "2026-12-10T18:00:00Z")
    r = FC.evaluer(x, TOTAUX, CFG)
    assert r["matchs"] == 3 and r["moyenne"] == 2.0 and r["garde"] is True          # le 9 buts du 20/12 n'est pas compté


def test_ecarte_a_trois_buts_ou_plus_et_non_evaluable_sans_assez_de_matchs():
    assert FC.evaluer(fiche("m2", "Fou", "2026-12-10", None), TOTAUX, CFG)["garde"] is False         # 3,0 exactement : écarté
    r = FC.evaluer(fiche("m3", "Court", "2026-12-10", None), TOTAUX, CFG)
    assert r["garde"] is None and r["moyenne"] is None and r["matchs"] == 1


def page_verdict():
    return {"matchs": [
        {"match_id": "m1", "statut": "a_venir", "date": "2026-12-10", "coup_d_envoi_utc": "2026-12-10T18:00:00Z",
         "paris": {"buts": [{"marche": "total_moins_3.5", "cote": 1.4}, {"marche": "total_plus_1.5", "cote": 1.3}], "combos": [{"marche": "1N&total_moins_3.5", "cote": 1.8}]},
         "categories": {"paris": [{"marche": "total_moins_3.5", "cote": 1.4}]}},
        {"match_id": "m2", "statut": "a_venir", "date": "2026-12-10", "coup_d_envoi_utc": None, "moins35": {"pari": {"marche": "total_moins_3.5", "cote": 1.5}}},
        {"match_id": "m4", "statut": "a_venir", "date": "2026-12-10", "coup_d_envoi_utc": "2026-12-10T18:00:00Z", "paris": {"buts": [{"marche": "total_plus_2.5", "cote": 1.9}]}},
    ]}


def test_annoter_verdict_marque_chaque_moins_de_35_partout_et_rien_d_autre(monkeypatch, tmp_path):
    installer(monkeypatch, [fiche("m1", "Calme", "2026-12-10", "2026-12-10T18:00:00Z"), fiche("m2", "Fou", "2026-12-10", "2026-12-10T20:00:00Z"),
                            fiche("m4", "Calme", "2026-12-10", "2026-12-10T18:00:00Z")], TOTAUX)
    monkeypatch.setattr(FC, "BILAN", str(tmp_path / "absent.json"))
    d = page_verdict()
    assert FC.annoter_verdict(d, FLUX, CFG) == 2
    m1, m2, m4 = d["matchs"]
    assert m1["paris"]["buts"][0]["filtre_championnat"]["garde"] is True and "filtre_championnat" not in m1["paris"]["buts"][1]
    assert m1["paris"]["combos"][0]["filtre_championnat"]["garde"] is True and m1["categories"]["paris"][0]["filtre_championnat"]["moyenne"] == 2.0
    assert m2["moins35"]["pari"]["filtre_championnat"]["garde"] is False
    assert "filtre_championnat" not in m4 and d["filtre_championnat"]["seuil"] == 3.0 and d["filtre_championnat"]["bilan"] is None


def test_annoter_pat(monkeypatch, tmp_path):
    installer(monkeypatch, [fiche("m2", "Fou", "2026-12-10", "2026-12-10T20:00:00Z")], TOTAUX)
    monkeypatch.setattr(FC, "BILAN", str(tmp_path / "absent.json"))
    out = {"a_venir": [{"match_id": "m2", "paris": [{"marche": "moins35", "cote": 1.3}, {"marche": "dc_x1", "cote": 1.4}]}], "en_cours": [], "reglees": []}
    assert FC.annoter_pat(out, FLUX, CFG) == 1
    assert out["a_venir"][0]["paris"][0]["filtre_championnat"]["garde"] is False and "filtre_championnat" not in out["a_venir"][0]["paris"][1]


def test_gel_avant_le_coup_d_envoi_seulement_une_fois_et_registre_intact(monkeypatch, tmp_path):
    installer(monkeypatch, [fiche("m1", "Calme", "2026-12-10", "2026-12-10T18:00:00Z"), fiche("m2", "Fou", "2026-12-10", "2026-12-10T20:00:00Z")], TOTAUX)
    j = str(tmp_path / "journal.jsonl")
    pat = {"a_venir": [{"match_id": "m1", "jour": "2026-12-10", "coup_d_envoi_utc": "2026-12-10T18:00:00Z", "paris": [{"marche": "moins35", "cote": 1.38}]}]}
    assert FC.geler("2026-12-10T10:00:00Z", page_verdict(), pat, j, FLUX, CFG) == 2         # m2 : heure lue dans la fiche du flux
    assert FC.geler("2026-12-10T11:00:00Z", page_verdict(), pat, j, FLUX, CFG) == 0         # rien n'a changé
    L = FC.lire_journal(j)
    m1 = next(l for l in L if l["match_id"] == "m1")
    assert [(q["page"], q["marche"]) for q in m1["paris"]] == [("pat", "moins35"), ("verdict", "1N&total_moins_3.5"), ("verdict", "total_moins_3.5")]
    assert next(q for q in m1["paris"] if q["marche"] == "total_moins_3.5")["onglets"] == ["tous", "categories"]
    assert FC.geler("2026-12-10T18:00:00Z", page_verdict(), pat, j, FLUX, CFG) == 0         # m1 commence : plus de gel
    assert FC.verifier_journal(j) == []
    lignes = open(j, encoding="utf-8").read().splitlines()
    r = json.loads(lignes[0]); r["garde"] = not r["garde"]; lignes[0] = json.dumps(r, ensure_ascii=False)
    open(j, "w", encoding="utf-8").write("\n".join(lignes) + "\n")
    assert FC.verifier_journal(j) == [0]                                         # la ligne modifiée est repérée


def test_bilan_garde_contre_ecarte(monkeypatch, tmp_path):
    installer(monkeypatch, [fiche("m1", "Calme", "2026-12-10", "2026-12-10T18:00:00Z"), fiche("m2", "Fou", "2026-12-10", "2026-12-10T20:00:00Z")], TOTAUX)
    j = str(tmp_path / "journal.jsonl")
    pat = {"a_venir": [{"match_id": "m1", "jour": "2026-12-10", "coup_d_envoi_utc": "2026-12-10T18:00:00Z", "paris": [{"marche": "moins35", "cote": 1.38}]}]}
    FC.geler("2026-12-10T10:00:00Z", page_verdict(), pat, j, FLUX, CFG)
    import p1_page_donnees as PD
    monkeypatch.setattr(PD, "scores", lambda flux: {"m1": {"buts_dom": 1, "buts_ext": 1}, "m2": {"buts_dom": 3, "buts_ext": 2}})
    G = FC.bilan(j, FLUX)["groupes"]
    assert G["toutes"]["seul"]["garde"]["paris"] == 1 and G["toutes"]["seul"]["garde"]["reussis"] == 1       # m1 compté une fois (Verdict et Pat)
    assert G["toutes"]["seul"]["ecarte"]["paris"] == 1 and G["toutes"]["seul"]["ecarte"]["reussis"] == 0
    assert G["pat"]["seul"]["garde"]["paris"] == 1 and G["verdict"]["seul"]["garde"]["paris"] == 1
    assert G["verdict/categories"]["seul"]["garde"]["paris"] == 1 and G["verdict/moins35"]["seul"]["ecarte"]["paris"] == 1
    assert G["verdict"]["combine"]["garde"]["paris"] == 1 and G["verdict"]["combine"]["garde"]["taux"] == 1.0
    assert G["toutes"]["seul"]["garde"]["rapport"] == round(1.38 - 1, 4)          # première page dans l ordre du registre (pat)


def test_reglages_du_depot():
    """Mode ACTIF depuis le 18/12/2026 (Patrick) ; seuil 3,0 vérifié sur les vrais paris gelés d'Analyse Verdict."""
    c = FC.config()
    assert c["mode"] == "actif" and c["seuil_buts"] == 3.0 and c["matchs_min"] >= 1


# ---------- mode actif (Patrick, 18/12/2026) : les moins de 3,5 écartés sont retirés de tous les onglets ----------
def _fm():
    m35 = lambda: {"marche": "total_moins_3.5", "cote": 1.30}
    return {"match_id": "m", "paris": {"buts": [m35(), {"marche": "total_plus_1.5", "cote": 1.30}], "combos": [{"marche": "1N&total_moins_3.5", "cote": 1.8}, {"marche": "1N&total_moins_4.5", "cote": 1.4}]},
            "categories": {"paris": [m35(), {"marche": "1N", "cote": 1.3}]}, "etude_paris": [m35()], "moins35": {"pari": m35()},
            "plus15": {"pari": {"marche": "total_plus_1.5", "cote": 1.25}}}


def test_actif_retire_les_moins35_ecartes_partout():
    fm = _fm(); out = FC.retirer_match(fm, {"garde": False})
    assert {o for o, _ in out} == {"tous", "categories", "etude", "moins35"} and len(out) == 5
    assert [p["marche"] for p in fm["paris"]["buts"]] == ["total_plus_1.5"]
    assert [p["marche"] for p in fm["paris"]["combos"]] == ["1N&total_moins_4.5"]          # le combiné avec moins de 3,5 part, le −4,5 reste
    assert [p["marche"] for p in fm["categories"]["paris"]] == ["1N"] and fm["etude_paris"] == [] and fm["moins35"] is None
    assert fm["plus15"]["pari"]["marche"] == "total_plus_1.5"                                   # autres marchés intacts


def test_actif_garde_ou_non_evaluable_ne_retire_rien():
    for info in ({"garde": True}, {"garde": None}, None):
        fm = _fm(); assert FC.retirer_match(fm, info) == [] and fm == _fm()


def test_actif_selon_le_reglage():
    assert FC.actif({"mode": "actif"}) and not FC.actif({"mode": "mesure"})


def test_retires_comptes_dans_le_registre():
    page = {"matchs": [], "filtre_championnat_retires": [{"match_id": "m", "date": "2026-12-20", "coup_d_envoi_utc": "2026-12-20T15:00:00Z", "statut": "a_venir",
                                                          "onglet": "categories", "pari": {"marche": "total_moins_3.5", "cote": 1.3}},
                                                         {"match_id": "n", "statut": "termine", "onglet": "tous", "pari": {"marche": "total_moins_3.5", "cote": 1.3}}]}
    C = FC.candidats(page)
    assert list(C) == ["m"] and C["m"]["paris"][("verdict", "total_moins_3.5")]["onglets"] == ["categories"]
