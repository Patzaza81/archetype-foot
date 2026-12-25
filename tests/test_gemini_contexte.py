import pytest

pytest.importorskip("playwright")
import verif_categories  # noqa: E402
import verif_pronostic  # noqa: E402
from pat_selection import robuste  # noqa: E402
from renseignements import gemini_contexte as C  # noqa: E402
from renseignements import gemini_pronostics as P  # noqa: E402
import inspect  # noqa: E402

LISTE = [{"match_id": "1", "date": "2026-12-26", "coup_d_envoi_utc": "2026-12-26T15:00:00Z", "competition": "Ligue", "domicile": "A", "exterieur": "B", "classement": {}, "recents": {},
          "pari": {"marche": "12", "libelle": "Pas de match nul", "cote": 1.3}, "remplacements": [], "essais": 0}]
DETAIL = "CODE : verif_pronostic.py, constat.\nDONNÉES : passé 7 fois sur 8.\nGOOGLE :\nAbsents : " + "Untel, blessé. " * 15 + "\nSources : https://exemple.com/a"


def test_le_vrai_code_est_transmis_avec_sa_version():
    m = C.message()
    assert len(m) <= C.LIMITE
    for f in (verif_pronostic.constat, verif_pronostic._ajuster, verif_categories.evaluer, robuste.epreuves):
        assert inspect.getsource(f) in m
    assert all(f"FICHIER {f} | empreinte Git {C.version(f)}" in m for f in C.FICHIERS) and "inconnue" not in m


def test_correction_des_reponses_sur_le_code():
    bonnes = [b for _, b in C.questions()]
    ecrire = lambda R: "\n".join(f"Q{i} | {r}" for i, r in enumerate(R, 1))
    assert all(c["juste"] for c in C.corriger(ecrire(bonnes)))
    assert all(c["juste"] for c in C.corriger(ecrire([b.replace(".", ",") + " (car c'est la règle)" for b in bonnes])))
    assert C.rappel(C.corriger(ecrire(bonnes))) == ""
    fausses = C.corriger(ecrire(["TIENT", "TIENT", "TIENT", "TIENT", "OUI", "TIENT", "1.26", "2.50", "0.0", "0.80", "OUI", "OUI"]))
    assert not any(c["juste"] for c in fausses) and C.rappel(fausses).count("La bonne réponse") == len(bonnes)
    assert not any(c["juste"] for c in C.corriger(""))


def juge(detail, enquete):
    return P.juger(LISTE[0], P.decouper("M1 | RETENU | A | absents connus\nMATCH M1\n" + detail, 1)[1], [], enquete)


def test_sans_recherche_google_le_match_reste_incomplet():
    ok = juge(DETAIL, "Absents : Untel. https://club.com/news")
    assert ok["statut"] == "COMPLET" and ok["origines"]["code"].startswith("verif_pronostic") and ok["origines"]["enquete"] and "https://club.com/news" in ok["sources"]
    assert juge(DETAIL, "")["manques"] == ["recherche Google"]
    assert juge(DETAIL, "Absents : Untel. https://www.google.com/search?q=a")["manques"] == ["recherche Google"]


def test_origines_melangees_refusees():
    assert "origines" in juge(DETAIL.replace("CODE :", "Règle :"), "https://club.com/news")["manques"]


def test_l_enquete_ne_parle_ni_de_pari_ni_de_cote():
    q = P.construire_prompt_recherche(LISTE)
    assert "recherche Google pour CHACUN" in q and "Pas de match nul" not in q and "1.3" not in q
    v = P.construire_prompt_code([{**LISTE[0], "archetype": {"verdict": "TIENT", "xg": "le xG confirme", "categories": [], "robustes": []}}])
    assert "OBLIGATOIRE" in v and "verdict TIENT ; le xG confirme" in v and v.index("CODE :") < v.index("DONNÉES :") < v.index("GOOGLE :")
