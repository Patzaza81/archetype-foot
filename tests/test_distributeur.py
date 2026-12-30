"""Distributeur central : un pari par match, liste fixe, gel avant le coup d'envoi, rien de réservé dans le fichier public."""
import json
from datetime import datetime, timedelta, timezone

import pytest

from distributeur import regle as R
from distributeur import suivi as S

T0 = datetime(2026, 12, 30, 8, 0, tzinfo=timezone.utc)
KO = "2026-12-30T17:00:00Z"
P = R.charger()
SIG, CAT, ELI = "Sigma", "Analyse Verdict – onglet Catégories", "Élites"


def match(mid="m1", dom=((2, 0),) * 6, ext=((0, 1),) * 6, ko=KO, **plus):
    def L(scores, domicile):
        return [{"date": f"2026-10-{i + 1:02d}", "adversaire": f"A{i}", "domicile": domicile, "buts_marques": m, "buts_encaisses": e, "saison": "2627"} for i, (m, e) in enumerate(scores)]
    return {"match_id": mid, "date": ko[:10], "heure_cameroun": "18:00", "coup_d_envoi_utc": ko, "competition": "Test : D1", "domicile": "Alpha", "exterieur": "Beta",
            "equipe_dom": {"matchs": L(dom, True)}, "equipe_ext": {"matchs": L(ext, False)}, **plus}


def pari(source=SIG, marche="dom_plus_0.5", cote=1.3, mid="m1", ko=KO):
    return {"source": source, "match_id": mid, "coup_d_envoi_utc": ko, "gele_le": "2026-12-30T04:00:00+00:00", "marche": marche, "cote": cote}


def commercial(tmp, acces="ouvert", gratuits=1):
    f = tmp / "commercial.json"
    f.write_text(json.dumps({"acces": acces, "gratuits_par_jour": gratuits, "offres": [], "paiements": [], "contact": ""}))
    return f


# ------------------------------------------------ règle
def test_liste_fixe_sans_marche_ecarte_ni_doublon():
    k = [(s["source"], s["marche"]) for s in P["specialistes"]]
    assert len(k) == len(set(k)) and {s for s, _ in k} == set(S.SOURCES)
    assert not any(R.exclu(m, P) for _, m in k)
    assert all(g / n > P["reussite_min"] for g, n in (s["histoire"] for s in P["specialistes"]))


def test_liste_egale_a_l_etude():
    E = json.loads((R.RACINE / "etudes" / "distributeur_2026_12" / "resultats.json").read_text(encoding="utf-8"))
    assert [(s["source"], s["marche"], s["histoire"]) for s in P["specialistes"]] == [
        (t["source"], t["marche"], [t["ensemble"]["gagnes"], t["ensemble"]["paris"]]) for t in E["specialistes"] if t["admis"]]


def test_un_seul_pari_le_mieux_classe():
    C = R.candidats([pari(CAT, "total_moins_3.5", 1.3), pari(SIG, "dom_plus_0.5", 1.3), pari(SIG, "N2", 1.3)], P)["m1"]
    c = R.choisir(match(), C, P)
    assert c["marche"] == "dom_plus_0.5" and c["lieu"]["dom"] == {"passe": 6, "joues": 6, "marques": 2.0, "encaisses": 0.0}


@pytest.mark.parametrize("p,garde", [
    (pari(cote=1.26), True), (pari(CAT, "total_plus_1.5", 1.24), True), (pari(ELI, "1N", 1.27), True),
    (pari(cote=1.25), False), (pari(cote=None), False), (pari(SIG, "12", 1.3), False), (pari(SIG, "hcp_ext_+1.5", 1.3), False), (pari("Trident – palier Fort"), False),
    (pari(CAT, "1N&total_moins_4.5", 1.3), False)])
def test_admission(p, garde):
    assert bool(R.candidats([p], P)) is garde


def test_la_raison_ne_contredit_jamais_le_pari():
    C = R.candidats([pari()], P)["m1"]
    assert R.choisir(match(dom=((1, 0),) * 3 + ((0, 0),) * 3), C, P) is None          # 3 sur 6 : pas la majorité
    assert R.choisir(match(dom=((1, 0),) * 3), C, P) is None                           # moins de 4 matchs
    assert R.choisir(match(dom=((1, 0),) * 4 + ((0, 0),) * 2), C, P)["marche"] == "dom_plus_0.5"


def test_pari_refuse_laisse_la_place_au_suivant():
    C = R.candidats([pari(), pari(CAT, "total_moins_3.5", 1.3)], P)["m1"]
    assert R.choisir(match(dom=((0, 0),) * 6), C, P)["marche"] == "total_moins_3.5"


def test_suspension_seulement_si_prouvee():
    r = lambda g, n: [{"source": SIG, "marche": "N2", "gagne": i < g} for i in range(n)]
    assert R.suspendus(r(2, 6), P) == set()                       # mauvaise série courte
    assert R.suspendus(r(100, 200), P) == {(SIG, "N2")}
    assert R.suspendus(r(150, 200), P) == set()
    assert R.candidats([pari(SIG, "N2", 1.3)], P, {(SIG, "N2")}) == {}


# ------------------------------------------------ journal
def test_gel_relance_changement_retrait(tmp_path):
    A = {"m1": match()}
    assert S.geler(A, [pari()], P, T0, tmp_path) == 1
    assert S.geler(A, [pari()], P, T0 + timedelta(hours=1), tmp_path) == 0
    assert S.geler(A, [pari(cote=1.28)], P, T0 + timedelta(hours=2), tmp_path) == 1
    assert S.geler(A, [], P, T0 + timedelta(hours=3), tmp_path) == 1
    assert S.effectifs(S.lire(tmp_path))["m1"]["type"] == "retrait" and S.verifier(tmp_path) is None


def test_rien_apres_le_coup_d_envoi(tmp_path):
    assert S.geler({"m1": match()}, [pari()], P, datetime(2026, 12, 30, 17, 0, tzinfo=timezone.utc), tmp_path) == 0
    S.geler({"m1": match()}, [pari()], P, T0, tmp_path)
    assert S.geler({"m1": match()}, [], P, datetime(2026, 12, 30, 18, 0, tzinfo=timezone.utc), tmp_path) == 0
    assert S.effectifs(S.lire(tmp_path))["m1"]["type"] == "pari"


def test_resultat_une_fois_et_journal_infalsifiable(tmp_path):
    S.geler({"m1": match()}, [pari()], P, T0, tmp_path)
    soir = T0 + timedelta(hours=14)
    assert S.resultats({"m1": (0, 2)}, soir, tmp_path) == 1 and S.resultats({"m1": (0, 2)}, soir, tmp_path) == 0
    assert S.lire(tmp_path)[-1]["gagne"] is False
    f = S.fichiers(tmp_path)[0]
    f.write_text(f.read_text().replace('"gagne":false', '"gagne":true'))
    assert S.verifier(tmp_path) == 2
    with pytest.raises(ValueError):
        S.geler({"m2": match("m2")}, [pari(mid="m2")], P, T0, tmp_path)


def test_chaine_continue_d_un_mois_a_l_autre(tmp_path):
    S.geler({"m1": match()}, [pari()], P, T0, tmp_path)
    ko = "2027-01-05T17:00:00Z"
    S.geler({"m2": match("m2", ko=ko)}, [pari(mid="m2", ko=ko)], P, datetime(2027, 1, 2, tzinfo=timezone.utc), tmp_path)
    assert len(S.fichiers(tmp_path)) == 2 and S.verifier(tmp_path) is None


# ------------------------------------------------ publication
def test_acces_abonnes_ne_laisse_rien_fuir(tmp_path):
    A = {m: match(m) for m in ("m1", "m2", "m3")}
    S.geler(A, [pari(mid=m) for m in A], P, T0, tmp_path / "j")
    S.publier(A, P, T0, tmp_path / "j", tmp_path / "s", commercial(tmp_path, "abonnes", 1))
    pub = json.loads((tmp_path / "s" / "pronostics.json").read_text())["paris"]
    assert [bool(p.get("reserve")) for p in pub] == [False, True, True]
    for p in pub[1:]:
        assert set(p) == {"id", "jour", "heure", "ko", "competition", "domicile", "exterieur", "reserve"}
    prive = json.loads((tmp_path / "j" / "abonnes.json").read_text())["paris"]
    assert len(prive) == 3 and all("pari" in p for p in prive)


def test_acces_inconnu_refuse(tmp_path):
    with pytest.raises(ValueError):
        S.publier({}, P, T0, tmp_path / "j", tmp_path / "s", commercial(tmp_path, "autre"))


def test_la_source_reste_interne(tmp_path):
    S.geler({"m1": match()}, [pari()], P, T0, tmp_path / "j")
    S.publier({"m1": match()}, P, T0, tmp_path / "j", tmp_path / "s", commercial(tmp_path))
    for f in (tmp_path / "s").glob("*.json"):
        assert not any(n in f.read_text(encoding="utf-8") for n in ("Sigma", "Élites", "Verdict", "Robustes"))


def test_resultats_perdus_comptes(tmp_path):
    A = {m: match(m) for m in ("m1", "m2")}
    S.geler(A, [pari(mid=m) for m in A], P, T0, tmp_path / "j")
    soir = T0 + timedelta(hours=14)
    S.resultats({"m1": (1, 0), "m2": (0, 0)}, soir, tmp_path / "j")
    S.publier(A, P, soir, tmp_path / "j", tmp_path / "s", commercial(tmp_path))
    r = json.loads((tmp_path / "s" / "resultats.json").read_text())["depuis"]
    assert r["bilan"]["paris"] == 2 and r["bilan"]["gagnes"] == 1 and r["bilan"]["solde_pour_100"] == -35.0 and len(r["paris"]) == 2


def test_reconstitution_une_seule_fois(tmp_path):
    ko = "2026-12-01T17:00:00Z"
    a = ({"m1": match(ko=ko)}, [pari(ko=ko)], {"m1": (1, 0)}, P, tmp_path)
    assert S.reconstituer(*a) == 1
    with pytest.raises(SystemExit):
        S.reconstituer(*a)


def test_un_taux_est_toujours_montre_avec_son_nombre_et_sa_periode():
    P, etude = R.charger(), json.loads((R.RACINE / "etudes" / "distributeur_2026_12" / "resultats.json").read_text(encoding="utf-8"))["specialistes"]
    T = {(t["source"], t["marche"]): [t["periodes"][0][0], t["periodes"][1][1]] for t in etude}
    assert all(s["saisons"] == T[(s["source"], s["marche"])] for s in P["specialistes"])
    publies = json.loads((R.RACINE / "site" / "donnees" / "pronostics.json").read_text(encoding="utf-8"))["paris"]
    assert all(len(p["histoire"]) == 4 for p in publies if not p.get("reserve"))
