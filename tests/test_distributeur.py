"""Distributeur central : liste fixe, tous les paris des spécialistes depuis le 01/01/2027 (un par match avant), gel avant le coup d'envoi, rien de réservé dans le fichier public."""
import json
from datetime import datetime, timedelta, timezone

import pytest

from distributeur import filtres as FI
from distributeur import regle as R
from distributeur import suivi as S

T0 = datetime(2026, 12, 30, 8, 0, tzinfo=timezone.utc)
KO = "2026-12-30T17:00:00Z"
NOUVELLE = R.charger()                                                            # configuration publiée (Patrick, 01/01/2027)
ANCIENNE_ETOILE = {**NOUVELLE, "filtres": False}                                       # étoile du 01/01/2027, avant les filtres par marché
P = R.charger(R.RACINE / "tests" / "fixtures" / "distributeur_2026_12_30.json")      # mécanique : liste figée du 30/12/2026
SIG, CAT, ELI, ROB, SEL = "Sigma", "Analyse Verdict – onglet Catégories", "Élites", "Pat sélection – Robustes", "Selector"


def match(mid="m1", dom=((2, 0),) * 6, ext=((0, 1),) * 6, ko=KO, **plus):
    def L(scores, domicile):
        return [{"date": f"2026-10-{i + 1:02d}", "adversaire": f"A{i}", "domicile": domicile, "buts_marques": m, "buts_encaisses": e, "saison": "2627"} for i, (m, e) in enumerate(scores)]
    return {"match_id": mid, "date": ko[:10], "heure_cameroun": "18:00", "coup_d_envoi_utc": ko, "competition": "Test : D1", "domicile": "Alpha" if mid == "m1" else f"Alpha {mid}", "exterieur": "Beta",
            "equipe_dom": {"matchs": L(dom, True)}, "equipe_ext": {"matchs": L(ext, False)}, **plus}


def pari(source=SIG, marche="dom_plus_0.5", cote=1.3, mid="m1", ko=KO):
    return {"source": source, "match_id": mid, "coup_d_envoi_utc": ko, "gele_le": "2026-12-30T04:00:00+00:00", "marche": marche, "cote": cote}


def commercial(tmp, acces="ouvert", gratuits=1):
    f = tmp / "commercial.json"
    f.write_text(json.dumps({"acces": acces, "gratuits_par_jour": gratuits, "offres": [], "paiements": [], "contact": ""}))
    return f


# ------------------------------------------------ règle
def test_liste_fixe_sans_marche_ecarte_ni_doublon():
    for Q in (P, NOUVELLE):
        k = [(s["source"], s["marche"], "cote_max_exclue" in s) for s in Q["specialistes"]]
        assert len(k) == len(set(k)) and {s for s, _, _ in k} <= set(S.SOURCES)
        assert not any(R.exclu(m, Q) for _, m, _ in k)
        assert [s["marche"] for s in Q["specialistes"] if "cote_min" in s] == ["1"]        # seule la victoire à domicile d'Élites échappe à la cote minimale
        assert all(g / n > Q["reussite_min"] for g, n in (s["histoire"] for s in Q["specialistes"]))


def test_configuration_validee_le_01_01_2027():
    """L'ordre validé par Patrick, chaque marché avec le résultat de son moteur sur les anciennes saisons."""
    assert [(s["source"], s["marche"]) for s in NOUVELLE["specialistes"]] == [
        (CAT, "total_plus_1.5"), (ROB, "total_moins_3.5"), (ROB, "1N&total_moins_4.5"), (SIG, "N2&total_moins_4.5"), (ELI, "1"), (ELI, "1"), (SIG, "N2"),
        (SEL, "ext_plus_0.5"), (SIG, "dom_moins_2.5"), (SEL, "total_moins_4.5"), (SIG, "dom_plus_0.5")]
    E = {(t["source"], t["marche"], "cote_max_exclue" in t): t for t in json.loads((R.RACINE / "etudes" / "distributeur_2026_12" / "resultats.json").read_text(encoding="utf-8"))["specialistes"]}
    for s in NOUVELLE["specialistes"]:
        if s["source"] != SEL:
            e = E[(s["source"], s["marche"], "cote_max_exclue" in s)]
            assert s["histoire"] == [e["ensemble"]["gagnes"], e["ensemble"]["paris"]] and s["saisons"] == [e["periodes"][0][0], e["periodes"][1][1]]


# ------------------------------------------------ tous les paris du tableau (Patrick, 01/01/2027 : « rien n'est exclu »)
def test_rien_n_est_exclu(tmp_path):
    """Plusieurs paris par match, même sans majorité au même lieu, même sans 4 matchs ; une seule plaque par match."""
    A = {"m1": match(dom=((0, 0),) * 6), "m2": match("m2", dom=((2, 0),) * 2, ko="2026-12-30T12:00:00Z"), "m3": match("m3")}
    L = [pari(CAT, "total_plus_1.5", 1.24), pari(SIG, "dom_plus_0.5", 1.3), pari(ELI, "1", 1.1, "m2", "2026-12-30T12:00:00Z"), pari("Trident – palier Bon", "N2", 1.3, "m3"), pari(SIG, "N2", 1.2, "m3")]
    assert S.geler_tous(A, L, NOUVELLE, T0, tmp_path / "j") == 3 and S.geler_tous(A, L, NOUVELLE, T0 + timedelta(hours=1), tmp_path / "j") == 0
    S.publier(A, NOUVELLE, T0, tmp_path / "j", tmp_path / "s", commercial(tmp_path), vrais=[])
    d = json.loads((tmp_path / "s" / "pronostics.json").read_text())["paris"]
    assert [(x["id"], len(x["paris"])) for x in d] == [("m2", 1), ("m1", 2)]                      # par heure
    assert [p["rang"] for p in d[1]["paris"]] == sorted(p["rang"] for p in d[1]["paris"]) and {p["moteur"] for p in d[1]["paris"]} == {"Catégories", "Sigma"}
    assert all({"pari", "cote", "raison", "histoire"} <= set(p) for x in d for p in x["paris"])


def test_plusieurs_paris_retires_et_regles_un_par_un(tmp_path):
    A = {"m1": match()}; a, b = pari(SIG, "dom_plus_0.5"), pari(ROB, "total_moins_3.5", 1.3)
    assert S.geler_tous(A, [a, b], NOUVELLE, T0, tmp_path) == 2
    assert S.geler_tous(A, [a], NOUVELLE, T0 + timedelta(hours=1), tmp_path) == 1                   # un seul est retiré
    assert set(S.paris_en_vigueur(S.lire(tmp_path))) == {("m1", "dom_plus_0.5")}
    S.geler_tous(A, [a, b], NOUVELLE, T0 + timedelta(hours=2), tmp_path)
    soir = T0 + timedelta(hours=14)
    assert S.geler_tous(A, [], NOUVELLE, soir, tmp_path) == 0                                        # jamais après le coup d'envoi
    assert S.resultats({"m1": (4, 0)}, soir, tmp_path) == 2 and S.resultats({"m1": (4, 0)}, soir, tmp_path) == 0
    assert {l["marche"]: l["gagne"] for l in S.lire(tmp_path) if l["type"] == "resultat"} == {"dom_plus_0.5": True, "total_moins_3.5": False}
    assert S.verifier(tmp_path) is None


@pytest.mark.parametrize("dom,ext,orange", [((8, 9), (2, 8), True), ((3, 6), (2, 6), True), ((2, 3), (9, 9), True), ((4, 8), (4, 8), False), ((8, 9), (5, 9), False), ((4, 4), (4, 4), False)])
def test_point_orange(dom, ext, orange):
    v = {c: {"passe": g, "joues": n} for c, (g, n) in (("dom", dom), ("ext", ext))}
    assert R.prudence(v, NOUVELLE) is orange


def test_dix_etoiles_par_jour_jamais_sur_un_pari_orange():
    l = lambda i, d, e, m="N2", j="2027-01-02": {"match_id": f"m{i}", "marche": m, "jour": j, "coup_d_envoi_utc": KO, "lieu": {"dom": {"passe": d[0], "joues": d[1]}, "ext": {"passe": e[0], "joues": e[1]}}}
    L = [l(i, (9, 9), (9, 9)) for i in range(10)] + [l(20, (4, 4), (4, 4)), l(21, (9, 9), (2, 9)), l(22, (5, 9), (5, 9), "total_plus_1.5"), l(23, (4, 8), (4, 8), j="2027-01-03"),
                                                    l(24, (2, 9), (9, 9), "total_plus_1.5"), {**l(25, (9, 9), (9, 9), j="2027-01-03"), "niveau": 2}]
    O = {m for m, _ in R.etoiles(L, NOUVELLE)}
    assert len(O) == 11 and {"m22", "m23"} <= O and not O & {"m20", "m21", "m24", "m25"}      # 10 le 2, 1 le 3


def test_etoile_et_prudence_publiees(tmp_path):
    A = {"m1": match(ext=((1, 0),) * 6), "m2": match("m2")}
    S.geler_tous(A, [pari(SIG, "dom_plus_0.5"), pari(SIG, "dom_plus_0.5", mid="m2")], ANCIENNE_ETOILE, T0, tmp_path / "j")
    S.publier(A, ANCIENNE_ETOILE, T0, tmp_path / "j", tmp_path / "s", commercial(tmp_path), vrais=[])
    F = {x["id"]: x["paris"][0] for x in json.loads((tmp_path / "s" / "pronostics.json").read_text())["paris"]}
    assert F["m1"].get("prudence") and "etoile" not in F["m1"] and F["m2"].get("etoile") and "prudence" not in F["m2"]


def test_point_vert_a_partir_du_onzieme(tmp_path):
    A = {f"m{i}": match(f"m{i}", ext=((1, 0),) * 6 if i == 13 else ((0, 1),) * 6) for i in range(1, 14)}
    S.geler_tous(A, [pari(SIG, "dom_plus_0.5", mid=m) for m in A], ANCIENNE_ETOILE, T0, tmp_path / "j")
    S.publier(A, ANCIENNE_ETOILE, T0, tmp_path / "j", tmp_path / "s", commercial(tmp_path), vrais=[])
    F = [[k for k in ("etoile", "vert", "prudence") if p.get(k)] for x in json.loads((tmp_path / "s" / "pronostics.json").read_text())["paris"] for p in x["paris"]]
    assert all(len(k) == 1 for k in F) and [F.count([k]) for k in ("etoile", "vert", "prudence")] == [10, 2, 1]


def test_passage_de_l_ancien_journal_au_nouveau(tmp_path):
    A = {"m1": match(), "m2": match("m2"), "m9": match("m9", domicile="ALPHA ")}
    S.geler(A, [pari(), pari(CAT, "total_moins_3.5", 1.3, "m2")], P, T0, tmp_path)
    S.geler_tous(A, [pari(), pari(SIG, "N2", 1.3), pari(SIG, "N2", 1.3, "m9")], NOUVELLE, T0 + timedelta(hours=1), tmp_path)
    E = S.paris_en_vigueur(S.lire(tmp_path))
    assert set(E) == {("m1", "dom_plus_0.5"), ("m1", "N2")} and all(l["multi"] for l in E.values())      # m2 retiré, m9 = même rencontre que m1
    S.geler_tous({"m1": match(absent_de_la_collecte=True)}, [pari()], NOUVELLE, T0 + timedelta(hours=2), tmp_path)
    assert S.paris_en_vigueur(S.lire(tmp_path)) == {}


def test_tableau_de_classement(tmp_path):
    f = lambda s, m, c, n, g: [{**pari(s, m, c, f"{s}{m}{c}{i}", "2026-12-01T17:00:00Z"), "jour": "2026-12-01", "gagne": i < g} for i in range(n)]
    V = f(CAT, "total_plus_1.5", 1.28, 4, 4) + f(ELI, "1", 1.15, 10, 9) + f(ELI, "1", 1.3, 10, 7) + f(SIG, "N2", 1.3, 20, 17) + f("Trident – palier Bon", "N2", 1.3, 9, 9) + f(SIG, "N2", 1.2, 9, 0)
    L, rangs = S.classement(NOUVELLE, V)
    assert [(l["rang"], l["moteur"], l["gagnes"], l["paris"]) for l in L[:3]] == [(1, "Catégories", 4, 4), (2, "Sigma", 17, 20), (3, "Élites", 16, 20)]   # petit nombre gardé, deux tranches d'Élites réunies
    assert len(L) == 10 and sorted(set(rangs.values())) == list(range(1, 11)) and rangs[4] == rangs[5] == 3
    A = {"m1": match(), "m2": match("m2")}
    S.geler_tous(A, [pari(SIG, "dom_plus_0.5", 1.3, "m1"), pari(ELI, "1", 1.2, "m2")], NOUVELLE, T0, tmp_path / "j")
    S.publier(A, NOUVELLE, T0, tmp_path / "j", tmp_path / "s", commercial(tmp_path), vrais=V)
    d = json.loads((tmp_path / "s" / "pronostics.json").read_text())
    assert [(x["id"], x["paris"][0]["rang"]) for x in d["paris"]] == [("m1", [l["pari"] for l in L].index("L'équipe à domicile marque") + 1), ("m2", 3)] and d["classement"] == L


def test_un_seul_pari_le_mieux_classe():
    C = R.candidats([pari(CAT, "total_moins_3.5", 1.3), pari(SIG, "dom_plus_0.5", 1.3), pari(SIG, "N2", 1.3)], P)["m1"]
    c = R.choisir(match(), C, P)
    assert c["marche"] == "dom_plus_0.5" and c["lieu"]["dom"] == {"passe": 6, "joues": 6, "marques": 2.0, "encaisses": 0.0}


@pytest.mark.parametrize("p,garde", [
    (pari(cote=1.26), True), (pari(CAT, "total_plus_1.5", 1.24), True), (pari(ELI, "1N", 1.27), True),
    (pari(cote=1.25), False), (pari(cote=None), False), (pari(SIG, "12", 1.3), False), (pari(SIG, "hcp_ext_+1.5", 1.3), False), (pari("Trident – palier Fort"), False),
    (pari(CAT, "1N&total_moins_4.5", 1.3), False),
    (pari(ELI, "1", 1.03), True), (pari(ELI, "1", 1.25), True), (pari(ELI, "1", 1.26), True), (pari(ELI, "1N", 1.25), False), (pari(SIG, "1", 1.25), False),
    (pari(CAT, "1", 1.2), False), (pari(ELI, "1N&total_moins_4.5", 1.2), False), (pari(ELI, "1", None), False)])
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
    r = lambda g, n: [{"source": SIG, "marche": "N2", "cote": 1.3, "gagne": i < g} for i in range(n)]
    assert R.suspendus(r(2, 6), P) == set()                       # mauvaise série courte
    n2 = R.specialiste(pari(SIG, "N2", 1.3), P)
    assert R.suspendus(r(100, 200), P) == {n2}
    assert R.suspendus(r(150, 200), P) == set()
    assert R.candidats([pari(SIG, "N2", 1.3)], P, {n2}) == {}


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
    assert len(prive) == 3 and all(p["paris"][0]["pari"] for p in prive)


def test_acces_inconnu_refuse(tmp_path):
    with pytest.raises(ValueError):
        S.publier({}, P, T0, tmp_path / "j", tmp_path / "s", commercial(tmp_path, "autre"))


def test_le_moteur_n_est_pas_nomme_dans_les_resultats(tmp_path):
    S.geler({"m1": match()}, [pari()], P, T0, tmp_path / "j")
    S.publier({"m1": match()}, P, T0, tmp_path / "j", tmp_path / "s", commercial(tmp_path))
    for f in ("resultats.json", "offre.json"):
        assert not any(n in (tmp_path / "s" / f).read_text(encoding="utf-8") for n in ("Sigma", "Élites", "Verdict", "Robustes"))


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
    etude = json.loads((R.RACINE / "etudes" / "distributeur_2026_12" / "resultats.json").read_text(encoding="utf-8"))["specialistes"]
    T = {(t["source"], t["marche"]): [t["periodes"][0][0], t["periodes"][1][1]] for t in etude}
    assert all(s["saisons"] == T[(s["source"], s["marche"])] for s in P["specialistes"])
    publies = json.loads((R.RACINE / "site" / "donnees" / "pronostics.json").read_text(encoding="utf-8"))["paris"]
    assert all(len(p.get("histoire") or p.get("recents")) == 4 for x in publies if not x.get("reserve") for p in x.get("paris", [x]))


# ------------------------------------------------ Élites sous 1,26 et doublons (Patrick, 30/12/2026)
def test_elites_sous_la_cote_minimale_jugee_a_part():
    bas, haut = R.specialiste(pari(ELI, "1", 1.12), P), R.specialiste(pari(ELI, "1", 1.3), P)
    assert bas != haut and P["specialistes"][bas]["histoire"] != P["specialistes"][haut]["histoire"]
    perdus = [{"source": ELI, "marche": "1", "cote": 1.12, "gagne": i < 100} for i in range(200)]
    assert R.suspendus(perdus, P) == {bas}                        # la tranche basse suspendue ne touche pas l'autre


def test_elites_garde_les_autres_controles():
    C = R.candidats([pari(ELI, "1", 1.12)], P)["m1"]
    assert R.choisir(match(), C, P)["cote"] == 1.12
    assert R.choisir(match(dom=((2, 0),) * 3), C, P) is None                           # moins de 4 matchs
    assert R.choisir(match(ext=((1, 0),) * 6), C, P) is None                           # l'équipe qui se déplace ne perd pas


def test_elites_et_sigma_meme_victoire_un_seul_pari(tmp_path):
    S.geler({"m1": match()}, [pari(SIG, "1", 1.27), pari(ELI, "1", 1.2), pari(CAT, "total_moins_3.5", 1.3)], P, T0, tmp_path / "j")
    S.publier({"m1": match()}, P, T0, tmp_path / "j", tmp_path / "s", commercial(tmp_path))
    L = json.loads((tmp_path / "s" / "pronostics.json").read_text())["paris"]
    assert len(L) == 1 and [p["cote"] for p in L[0]["paris"]] == [1.2] and L[0]["paris"][0]["histoire"] == [1287, 1499, 2005, 2020]


def test_meme_rencontre_sous_deux_identifiants(tmp_path):
    A = {"m1": match("m1"), "m9": match("m9", domicile="ALPHA ")}
    assert S.geler(A, [pari(mid="m1"), pari(mid="m9")], P, T0, tmp_path) == 1
    assert S.geler(A, [pari(mid="m1"), pari(mid="m9")], P, T0 + timedelta(hours=1), tmp_path) == 0


def test_doublons_vus_et_page_refusee(tmp_path):
    l = {"match_id": "a", "coup_d_envoi_utc": KO, "domicile": "Alpha", "exterieur": "Beta"}
    assert R.doublons([l, {**l, "match_id": "b", "domicile": "alpha"}]) and R.doublons([l, l])
    assert R.doublons([{**l, "domicile": "Atlético"}, {**l, "match_id": "b", "domicile": "Atletico"}])
    assert not R.doublons([l]) and not R.doublons([l, {**l, "match_id": "b", "exterieur": "Gamma"}])
    assert not R.doublons([l, {**l, "match_id": "b", "domicile": "Beta", "exterieur": "Alpha"}]) and not R.doublons([l, {**l, "match_id": "b", "coup_d_envoi_utc": "2027-01-02T17:00:00Z"}])
    c = S.pari(match(), R.choisir(match(), R.candidats([pari()], P)["m1"], P), T0)
    S.ajouter([c, {**c, "match_id": "m9"}], T0, tmp_path / "j")
    with pytest.raises(ValueError, match="deux fois"):
        S.publier({}, P, T0, tmp_path / "j", tmp_path / "s", commercial(tmp_path))
    assert not (tmp_path / "s").exists()


@pytest.mark.donnees_du_jour
def test_rien_en_double_dans_ce_qui_est_publie():
    d = R.RACINE / "data" / "distribution"
    assert R.doublons(list(S.paris_en_vigueur(S.lire(d)).values())) == []
    assert R.doublons(json.loads((d / "avant_ouverture.json").read_text(encoding="utf-8"))["paris"]) == []


# ------------------------------------------------ seconde liste (Patrick, 30/12/2026)
TRI = "Trident – palier Bon"


def _autres(g=30, n=40, marche="N2", ko="2026-12-01T17:00:00Z"):
    """n paris passés du moteur Trident, g gagnés, et leurs scores."""
    return [pari(TRI, marche, 1.3, f"v{i}", ko) for i in range(n)], {f"v{i}": (0, 1) if i < g else (1, 0) for i in range(n)}


@pytest.mark.parametrize("g,n,cote,marche,garde", [
    (30, 40, 1.3, "N2", True), (22, 30, 1.26, "N2", True), (30, 40, 1.24, "total_plus_1.5", False), (28, 40, 1.3, "N2", False),
    (29, 29, 1.3, "N2", False), (30, 40, 1.25, "N2", False), (30, 40, 1.3, "12", False)])
def test_second_choix_prouve_par_les_vrais_paris(g, n, cote, marche, garde):
    B = R.bilans(*_autres(g, n), "2026-12-30T08:00:00Z")
    assert B == {(TRI, "N2"): [g, n, "2026-12-01", "2026-12-01"]}
    assert bool(R.second_choix(match(), [], [pari(TRI, marche, cote)], B, P)) is garde


def test_second_choix_ne_lit_pas_le_futur_et_exige_quatre_matchs():
    vieux, sc = _autres()
    assert R.bilans(vieux, sc, "2026-12-01T16:00:00Z") == {}
    B = R.bilans(vieux, sc, "2026-12-30T08:00:00Z")
    assert R.second_choix(match(dom=((2, 0),) * 3), [], [pari(TRI, "N2")], B, P) is None


def test_deux_listes_jamais_melangees(tmp_path):
    vieux, sc = _autres()
    A = {"m1": match(), "m2": match("m2", dom=((0, 0),) * 6), "m3": match("m3")}
    premiers, autres = [pari(), pari(mid="m2")], vieux + [pari(TRI, "N2", 1.3, "m1"), pari(TRI, "N2", 1.3, "m3")]
    assert S.geler(A, premiers, P, T0, tmp_path / "j", autres, sc) == 3
    E = S.effectifs(S.lire(tmp_path / "j"))
    assert {k: (l["source"], l.get("niveau", 1)) for k, l in E.items()} == {"m1": (SIG, 1), "m2": (SIG, 2), "m3": (TRI, 2)}
    assert S.geler(A, premiers, P, T0 + timedelta(hours=1), tmp_path / "j", autres, sc) == 0
    soir = T0 + timedelta(hours=14)
    S.publier(A, P, T0, tmp_path / "j", tmp_path / "s", commercial(tmp_path))
    L = json.loads((tmp_path / "s" / "pronostics.json").read_text())["paris"]
    assert [p.get("niveau", 1) for x in L for p in x["paris"]] == [1, 2, 2] and all(p.get("histoire") or p.get("recents") for x in L for p in x["paris"])
    S.resultats({"m1": (1, 0), "m2": (1, 0), "m3": (1, 0)}, soir, tmp_path / "j")
    S.publier(A, P, soir, tmp_path / "j", tmp_path / "s", commercial(tmp_path))
    r = json.loads((tmp_path / "s" / "resultats.json").read_text())
    assert (r["depuis"]["bilan"]["paris"], r["autres"]["bilan"]["paris"], r["autres"]["bilan"]["gagnes"]) == (1, 2, 1)


@pytest.mark.parametrize("cote,garde", [(1.26, True), (1.3, True), (1.39, True), (1.4, False), (1.43, False), (4.4, False)])
def test_seconde_liste_sans_grosse_cote(cote, garde):
    B = R.bilans(*_autres(), "2026-12-30T08:00:00Z")
    assert bool(R.second_choix(match(), [], [pari(TRI, "N2", cote)], B, P)) is garde
    assert bool(R.second_choix(match(), [{**pari(SIG, "N2", cote), "rang": 3}], [], B, P)) is garde
    # un autre pari du même match, sous la limite, prend la place
    c = R.second_choix(match(), [{**pari(SIG, "1N", cote), "rang": 3}], [pari(TRI, "N2", 1.3)], B, P)
    assert c["marche"] == ("1N" if garde else "N2")


def test_grosse_cote_gardee_dans_la_premiere_liste_et_retiree_de_la_seconde(tmp_path):
    vieux, sc = _autres()
    ancienne = {**P, "autres_cote_max_exclue": 9}
    A, autres = {"m1": match(), "m3": match("m3")}, vieux + [pari(TRI, "N2", 1.5, "m3")]
    assert S.geler(A, [pari(cote=1.5)], ancienne, T0, tmp_path, autres, sc) == 2
    S.geler(A, [pari(cote=1.5)], P, T0 + timedelta(hours=1), tmp_path, autres, sc)
    E = S.effectifs(S.lire(tmp_path))
    assert E["m1"]["type"] == "pari" and E["m1"]["cote"] == 1.5 and E["m3"]["type"] != "pari"


# --- Étoiles par marché (Patrick, 02/01/2027) : un filtre propre à chaque marché, chez son seul moteur autorisé ; le +1,5 de Catégories passe directement
FILTRES = FI.charger()
BASE = {"p1": 0.45, "pN": 0.27, "p2": 0.28, "po": 0.45, "a_sSsV": 1, "a_P5": 1.0, "a_vP": 1.0, "F25": 0.5, "h_vC": 1.0, "h_vM": 1.5, "h_P5": 1.5, "lX": 0.27, "dVP": 0.5, "FH": 0.9, "a_P": 1.0}


def test_un_filtre_par_marche_du_tableau_chez_son_moteur():
    assert {(M["source"], m) for m, M in FILTRES["marches"].items()} == {(s["source"], s["marche"]) for s in NOUVELLE["specialistes"]}
    assert [m for m, M in FILTRES["marches"].items() if M.get("directe")] == ["total_plus_1.5"]
    c = [json.dumps(M["conditions"]) for M in FILTRES["marches"].values() if not M.get("directe")]
    assert len(c) == len(set(c)) == 9                                                    # aucune règle commune


@pytest.mark.parametrize("source,marche,cote,change,attendu", [
    (CAT, "total_plus_1.5", 1.24, None, True), (ROB, "total_moins_3.5", 1.3, {}, True), (SIG, "dom_plus_0.5", 1.28, {}, True), (SIG, "N2", 1.3, {}, True),
    (SIG, "dom_moins_2.5", 1.27, {}, True), (SEL, "total_moins_4.5", 1.27, {}, True),
    (ROB, "total_plus_1.5", 1.3, None, False), (ROB, "total_moins_3.5", 1.3, {"po": 0.55}, False), (ROB, "total_moins_3.5", 1.3, {"a_sSsV": 3}, False), (SIG, "dom_plus_0.5", 1.28, {"p2": 0.35}, False),
    (SIG, "N2", 1.3, {"h_vM": 0.9}, False), (SIG, "dom_moins_2.5", 1.27, {"a_P": 1.5}, False), (SEL, "total_moins_4.5", 1.27, {"po": 0.7}, False),
    (CAT, "total_moins_3.5", 1.3, {}, False), (ROB, "total_moins_3.5", 1.25, {}, False), (ROB, "total_moins_3.5", 1.3, None, False), (SIG, "btts_oui", 1.3, {}, False)])
def test_filtre(source, marche, cote, change, attendu):
    assert FI.passe(FILTRES, source, marche, cote, None if change is None else {**BASE, **change}) is attendu


def test_victoire_a_domicile():
    fort = {**BASE, "p1": 0.74, "pN": 0.16, "p2": 0.10, "po": 0.55, "h_vC": 0.5}
    assert FI.note(FILTRES, "1", fort) > 0.756 > FI.note(FILTRES, "1", {**fort, "p1": 0.60, "pN": 0.22, "p2": 0.18})
    assert FI.passe(FILTRES, ELI, "1", 1.27, fort) and not FI.passe(FILTRES, ELI, "1", 1.27, {**fort, "h_vC": 0.9})
    assert not FI.passe(FILTRES, ELI, "1", 1.15, fort)                                          # pas d'étoile sous 1,26


def test_dix_etoiles_puis_vert_jamais_orange():
    l = lambda i, m, j="2027-01-02", ok=True, e=(9, 9): {"match_id": f"m{i}", "marche": m, "jour": j, "coup_d_envoi_utc": KO, "filtre": ok, "lieu": {"dom": {"passe": 9, "joues": 9}, "ext": {"passe": e[0], "joues": e[1]}}}
    L = [l(i, "dom_plus_0.5") for i in range(11)] + [l(20, "total_plus_1.5"), l(21, "1"), l(22, "N2", ok=False), l(23, "N2", e=(2, 9)), l(24, "N2", j="2027-01-03")]
    O = R.rang_filtre(L, NOUVELLE)
    assert O[("m20", "total_plus_1.5")] == 1 and O[("m21", "1")] == 2 and O[("m24", "N2")] == 1
    assert len(O) == 14 and not {"m22", "m23"} & {m for m, _ in O} and sorted(O.values())[-1] == 13


def test_symboles_publies(tmp_path):
    """Catégories +1,5 : 10 étoiles puis vert ; orange reste orange ; un pari hors filtre reste affiché, sans symbole."""
    A = {f"m{i}": match(f"m{i}", ext=((1, 0),) * 6 if i == 13 else ((1, 2),) * 6) for i in range(1, 14)}
    L = [pari(CAT, "total_plus_1.5", mid=m) for m in A] + [pari(SIG, "dom_plus_0.5", mid="m1")]
    assert S.geler_tous(A, L, NOUVELLE, T0, tmp_path / "j") == 14 and S.geler_tous(A, L, NOUVELLE, T0, tmp_path / "j") == 0
    S.publier(A, NOUVELLE, T0, tmp_path / "j", tmp_path / "s", commercial(tmp_path), vrais=[])
    G = [[k for k in ("etoile", "vert", "prudence") if p.get(k)] for x in json.loads((tmp_path / "s" / "pronostics.json").read_text())["paris"] for p in x["paris"]]
    assert [G.count(k) for k in (["etoile"], ["vert"], ["prudence"], [])] == [10, 2, 1, 1]
