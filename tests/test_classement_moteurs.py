"""Classement des moteurs (Patrick, 01/01/2027) : les mêmes chiffres que la page de chaque moteur, vrais résultats seulement."""
import json
from pathlib import Path

import pytest

import classement_moteurs as C

RACINE = Path(C.RACINE)


def _par_nom(tmp_path):
    return {l["nom"]: l for l in C.page(sortie=tmp_path / "page.json")["lignes"]}


@pytest.mark.donnees_du_jour
def test_memes_chiffres_que_la_page_de_chaque_moteur(tmp_path):
    L = _par_nom(tmp_path)
    assert not [n for n, l in L.items() if l["statut"] == C.ILLISIBLE]
    for nom, page, fichier, chemin in C.LIGNES:
        b = json.loads((RACINE / fichier).read_text(encoding="utf-8"))
        for k in chemin:
            b = b.get(k) or {}
        assert (L[nom]["gagnes"], L[nom]["paris"]) == C.compte(b), nom
        assert not L[nom]["paris"] or abs(L[nom]["reussite"] - L[nom]["gagnes"] / L[nom]["paris"]) < 1e-4
        assert (RACINE / page.split("#")[0]).is_file()
    s = [x for x in json.loads((RACINE / "data/moteurs/pronostics.json").read_text(encoding="utf-8"))["specialites"] if x["marche"] == C.PLUS15]
    assert not s or L["Catégories, +1,5 buts seulement"]["paris"] >= s[0]["paris"]


@pytest.mark.donnees_du_jour
@pytest.mark.parametrize("dossier", ["elites", "sigma", "opportunites"])
def test_recompte_depuis_les_journaux_geles(dossier):
    """Recompte à part : paris gelés avant le coup d'envoi, matchs terminés, un résultat par pari ; égal au bilan publié."""
    jour = lambda s: s.replace("Z", "+00:00")
    gels, res = set(), {}
    for f in sorted((RACINE / "data" / dossier).glob("journal*.jsonl")):
        for l in map(json.loads, filter(str.strip, f.read_text(encoding="utf-8").splitlines())):
            cle = (l["match_id"], (l.get("marche") or "victoire_domicile") if dossier == "elites" else None)
            if l["type"] == "pronostic" and jour(l["gele_le"]) < jour(l["fiche"]["coup_d_envoi_utc"]):
                gels.add(cle)
            elif l["type"] == "resultat":
                res[cle] = [p["gagne"] for p in l["paris"]] if dossier == "opportunites" else [l["gagne"]]
    G = [g for c, v in res.items() if c in gels for g in v if g is not None]
    b = json.loads((RACINE / f"data/{dossier}/pronostics.json").read_text(encoding="utf-8"))["bilan"]["tout"]
    assert C.compte(b) == (sum(G), len(G))


@pytest.mark.parametrize("b, attendu", [
    ({"gagnes": 24, "paris": 30, "cote_moyenne": 1.25}, (C.CONFIRME, 0.8, 0.8)), ({"reussis": 1070, "paris": 1519, "cote_moyenne": 1.389}, (C.CONFIRME, 0.7044, 0.7199)),
    ({"gagnes": 423, "matchs": 572, "cote_moyenne": 1.296}, (C.CONFIRME, 0.7395, 0.7716)), ({"gagnes": 6, "paris": 7, "cote_moyenne": 1.5}, (C.A_CONFIRMER, 0.8571, 0.6667)),
    ({"gagnes": 29, "regles": 29}, (C.A_CONFIRMER, 1.0, None)), ({"paris": 0}, (C.AUCUN, None, None)), ({}, (C.AUCUN, None, None))])
def test_ligne(b, attendu):
    l = C.ligne("x", "p.html", b)
    assert (l["statut"], l["reussite"], l["a_depasser"]) == attendu


def test_bilan_impossible_ou_absent_jamais_cache(monkeypatch):
    with pytest.raises(ValueError):
        C.ligne("x", "p.html", {"gagnes": 8, "paris": 7})
    monkeypatch.setattr(C, "LIGNES", [("Faux", "p.html", "data/rien.json", ("bilan",))])
    assert next(l for l in C.classement() if l["nom"] == "Faux")["statut"] == C.ILLISIBLE


def test_ordre(tmp_path):
    L = list(_par_nom(tmp_path).values()); R = [l for l in L if l["statut"] == C.CONFIRME]
    assert [l["reussite"] for l in R] == sorted((l["reussite"] for l in R), reverse=True) and all(l["paris"] >= C.PARIS_MIN for l in R)
    assert L[:len(R)] == R


def test_page_branchee_servie_et_mise_a_jour():
    lire = lambda p: (RACINE / p).read_text(encoding="utf-8")
    assert {"classement_moteurs.html", "archetype_classement_moteurs.js", "data/classement_moteurs/page.json"} <= set(json.loads(lire("netlify/atelier.json")))
    assert '"data/classement_moteurs/page.json"' in lire("netlify.toml") and "classement_moteurs.html" in lire("site/app.js")
    y = lire(".github/workflows/moteurs.yml")
    assert y.index("moteur_opportunites.suivi pipeline") < y.index("run: python classement_moteurs.py") < y.index("git add data/moteurs") and "data/classement_moteurs" in y
    assert all('href="classement_moteurs.html"' in lire(p.name) for p in RACINE.glob("*.html") if 'class="af-nav"' in lire(p.name))
    assert all("bilan" in c[0] or "bilan" in c or f.endswith("bilan.json") for _, _, f, c in C.LIGNES)      # toujours un bilan réel, jamais une étude
