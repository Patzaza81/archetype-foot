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
DETAIL = "CODE : verif_pronostic.py, constat.\nDONNÉES : passé 7 fois sur 8.\nGOOGLE :\nAbsents : " + "Untel, blessé. " * 15 + "\nConfrontations : 12/03/2026, A 1-0 B.\nStyle de jeu : A défend en bloc bas, B garde la possession.\nAudit du pronostic initial :\nAUDIT | STATISTIQUES | SOUTIENT | 7/10\nAUDIT | DOMICILE ET EXTÉRIEUR | SOUTIENT | oui\nAUDIT | CONFRONTATIONS | NEUTRE | peu\nAUDIT | ABSENCES | NEUTRE | rien\nAUDIT | ACTUALITÉ | NEUTRE | rien\nAUDIT | COTE | SOUTIENT | 77 %\nImpact des absences :\nABSENT | A | Jean Dupont | avant-centre | 9 buts en 14 titularisations | TITULAIRE | CONFIRMÉE | Luc Martin, 1 but en 8 matchs | A marque moins | NEUTRE | le pari ne dépend pas de A seul\nBilan des absences : NEUTRE. A perd son buteur, sans effet net.\nEffet sur le pari : A joue bas et B manque de buteurs, donc peu de buts attendus.\nSources : https://exemple.com/a"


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
    return P.juger(LISTE[0], P.decouper("M1 | CONFIRMER | A | MOYENNE | absents connus\nMATCH M1\n" + detail, 1)[1], [], enquete)


def test_sans_recherche_google_le_match_reste_incomplet():
    ok = juge(DETAIL, "Absents : Untel. https://club.com/news")
    assert ok["statut"] == "COMPLET" and ok["origines"]["code"].startswith("verif_pronostic") and ok["origines"]["enquete"] and "https://club.com/news" in ok["sources"]
    assert juge(DETAIL, "")["manques"] == ["recherche Google"]
    assert juge(DETAIL, "Absents : Untel. https://www.google.com/search?q=a")["manques"] == ["recherche Google"]


def test_origines_melangees_refusees():
    assert "origines" in juge(DETAIL.replace("CODE :", "Règle :"), "https://club.com/news")["manques"]


def test_le_dossier_precede_la_recherche_qui_reste_obligatoire():
    x = {**LISTE[0], "dossier": "Dossier ARCHETYPE\nPRONOSTIC INITIAL : Pas de match nul"}
    q = P.construire_prompt_recherche([x])
    assert q.index("PRONOSTIC INITIAL") < q.index("Pour chaque match, une partie") and "recherche Google pour CHACUN" in q
    assert "ne remplace jamais la recherche" in q and "Cherche autant ce qui contredit" in q
    v = P.construire_prompt_code([{**LISTE[0], "archetype": {}}])
    assert "OBLIGATOIRE" in v and v.index("CODE :") < v.index("DONNÉES :") < v.index("GOOGLE :")


STYLE = "la manière de jouer de chaque équipe (système, pressing ou bloc bas, possession ou contre-attaque)"
ENQUETE = ("Absents : A : Jean Dupont (genou, 24/12/2026) ; B : Paul Durand (suspendu).\nStyle de jeu : A joue en bloc bas et contre-attaque, B garde le ballon et presse haut.\nForme et enjeu : bonne.\n"
           "Confrontations : 12/03/2026 A 1-0 B ; 02/11/2025 B 2-2 A ; 14/04/2025 A 0-0 B ; 20/10/2024 B 3-1 A ; 05/05/2024 A 1-1 B\nActualités récentes : rien.\nSources : https://club.com/news")


@pytest.mark.parametrize("texte,manque", [
    ("A : non trouvé. B : non trouvé.", False), ("A : trois absents : Jean Dupont, Paul Durand et Luc Martin. B : non trouvé.", False),
    ("A : effectif de 25 joueurs complet. B : Paul Durand (genou).", False), ("A : six joueurs absents, noms non trouvés.", False),
    ("A : Jean Dupont (genou). B : six joueurs indisponibles.", True), ("A : 8 absents dont Jean Dupont.", True), ("A : cinq blessés. B : Paul Durand, Luc Martin, Marc Petit, Eric Blanc, Yves Noir.", True)])
def test_un_nombre_d_absents_sans_les_noms_est_repere(texte, manque):
    assert P.absents_sans_nom(texte, ("A", "B")) is manque


def test_ce_qui_manque_dans_l_enquete_est_redemande():
    x = LISTE[0]
    assert P.lacunes(x, ENQUETE) == []
    bilan = ENQUETE.replace(P.rubrique(ENQUETE, "Confrontations"), "4 victoires de A sur les 24-25 décembre 2025, saison 2025-26")
    assert P.lacunes(x, bilan) == ["la date et le score des 5 dernières confrontations"]
    assert P.lacunes(x, ENQUETE.replace("Jean Dupont (genou, 24/12/2026)", "six joueurs absents")) == ["le nom de chaque absent, équipe par équipe"]
    assert P.lacunes(x, ENQUETE.replace("Style de jeu", "Tactique")) == [STYLE]
    assert P.lacunes(x, ENQUETE.replace(P.rubrique(ENQUETE, "Absents"), "A : non trouvé ; B : non trouvé.")) == ["le nom de chaque absent, équipe par équipe"]
    assert len(P.lacunes(x, "")) == 3
    v = P.construire_prompt_code([{**x, "archetype": {}}], {1: ["le style de jeu"]})
    assert "M1 (A – B) : le style de jeu" in v and "n'invente aucun nom" in v
    assert "incomplète" not in P.construire_prompt_code([{**x, "archetype": {}}], {})


def test_verdict_refuse_si_les_trois_exigences_manquent():
    assert juge(DETAIL, ENQUETE)["statut"] == "COMPLET"
    assert juge(DETAIL.replace("Effet sur le pari", "Avis"), ENQUETE)["manques"] == ["effet sur le pari"]
    assert juge(DETAIL.replace("12/03/2026, A 1-0 B", "A domine"), ENQUETE)["manques"] == ["confrontations"]
    assert juge(DETAIL.replace("12/03/2026, A 1-0 B", "non trouvé"), ENQUETE)["statut"] == "COMPLET"
    assert juge(DETAIL.replace("Untel, blessé. " * 15, "non trouvé"), ENQUETE + " " * 200)["manques"][-1:] == ["noms des absents"]
    assert juge(DETAIL.replace("Untel, blessé. " * 15, "six joueurs absents. " * 9), ENQUETE)["manques"] == ["noms des absents"]
    assert juge(DETAIL.replace("A défend en bloc bas, B garde la possession", "rien"), ENQUETE)["manques"] == ["style de jeu"]
    assert juge(DETAIL.replace("A défend en bloc bas, B garde la possession", "A garde le ballon au sol et B mise sur la vitesse de ses ailiers"), ENQUETE)["statut"] == "COMPLET"


@pytest.mark.parametrize("style,manque", [
    ("A joue en 4-3-3 avec un pressing haut, B défend en bloc bas.", False), ("A garde la possession ; B cherche la contre-attaque.", False), ("Jeu direct pour A, ligne haute pour B.", False),
    ("A est premier avec 36 buts marqués, B est 18e.", True), ("Match équilibré entre deux équipes proches au classement.", True), ("non trouvé", True)])
def test_un_classement_n_est_pas_un_style_de_jeu(style, manque):
    e = ENQUETE.replace(P.rubrique(ENQUETE, "Style de jeu"), style)
    assert (STYLE in P.lacunes(LISTE[0], e)) is manque


ABSENT = "ABSENT | A | Jean Dupont | {poste} | {stats} | TITULAIRE | CONFIRMÉE | Luc Martin | A change | {impact} | parce que\nBilan des absences : {impact}. Explication.\n"


@pytest.mark.parametrize("marche,poste,impact,contredit", [
    ("total_moins_3.5", "avant-centre", "FAVORABLE", False), ("1", "avant-centre", "DÉFAVORABLE", False), ("total_plus_1.5", "gardien", "FAVORABLE", False), ("1N&total_moins_4.5", "ailier", "FAVORABLE", False),
    ("1", "avant-centre", "FAVORABLE", True), ("1N&total_plus_1.5", "attaquant", "FAVORABLE", True), ("total_moins_3.5", "gardien", "FAVORABLE", True), ("total_moins_3.5", "buteur", "DÉFAVORABLE", True)])
def test_un_impact_illogique_est_repere(marche, poste, impact, contredit):
    a = P.absences(LISTE[0], ABSENT.format(poste=poste, stats="9 buts en 14 matchs", impact=impact), {"marche": marche}, verif_pronostic.CATALOGUE)
    assert bool(a["contradictions"]) is contredit
    assert a["bilan"] == ("INDÉTERMINÉ" if contredit else impact)


def test_sans_chiffre_l_impact_reste_indetermine():
    for impact in ("FAVORABLE", "DÉFAVORABLE"):
        a = P.absences(LISTE[0], ABSENT.format(poste="milieu", stats="non trouvé", impact=impact), {"marche": "1"}, verif_pronostic.CATALOGUE)
        assert a["bilan"] == a["joueurs"][0]["impact_pari"] == "INDÉTERMINÉ" and "aucune statistique" in a["joueurs"][0]["note"]
    assert P.absences(LISTE[0], "ABSENT | aucun\nBilan des absences : NEUTRE, rien.", None, None) == {"joueurs": [], "bilan": "NEUTRE", "mesure": False, "explication": "rien.", "contradictions": [], "pari_propose": None, "code_final": None, "aucun": True}


def test_contradiction_redemandee_puis_marquee_indeterminee():
    x = {**LISTE[0], "pari": {"marche": "1", "libelle": "A gagne", "cote": 1.5}}
    d = DETAIL.replace("NEUTRE | le pari", "FAVORABLE | le pari").replace("absences : NEUTRE", "absences : FAVORABLE")
    lu = P.decouper("MATCH M1\n" + d + "\nDÉCISIONS\nM1 | CONFIRMER | A | ÉLEVÉE | absents connus", 1)[1]
    assert "DÉCISIONS" not in lu["detail"] and lu["verdict"] == "RETENU"
    assert P.juger(x, lu, [], ENQUETE, verif_pronostic.CATALOGUE)["manques"] == ["absences contredites par le pari"]
    f = P.juger({**x, "essais": P.ESSAIS_MAX - 1}, lu, [], ENQUETE, verif_pronostic.CATALOGUE)
    assert f["statut"] == "COMPLET" and f["absences"]["bilan"] == "INDÉTERMINÉ"
    assert juge(DETAIL.replace("Bilan des absences", "Avis"), ENQUETE)["manques"] == ["impact des absences"]


def test_consigne_ne_pas_compter_deux_fois():
    v = P.construire_prompt_code([{**LISTE[0], "archetype": {}}])
    assert "jamais deux fois" in v and "remplaçant probable" in v and v.index("Bilan des absences") < v.index("« DÉCISIONS »")
    assert "REFUSER" in v


def test_recherche_separee_sur_les_joueurs_absents(monkeypatch):
    class Page:
        ouvertures = 0
        def goto(self, *a, **k): self.ouvertures += 1
        def wait_for_timeout(self, *a): pass
    posees = []
    monkeypatch.setattr(P.G, "poser", lambda page, t, n: (posees.append(t), ("TERMINE", "JOUEUR | A | Jean Dupont | avant-centre | 14 | 1200 | 9 buts\nSources : https://x.com"))[1])
    L, vide = [LISTE[0]] * 5, ENQUETE.replace(P.rubrique(ENQUETE, "Absents"), "A : non trouvé ; B : non trouvé.")
    page = Page()
    D = P.dossiers_joueurs(page, L, {1: {"detail": ENQUETE}, 2: {"detail": vide}, 3: {"detail": ENQUETE}, 4: {"detail": ENQUETE}, 5: {"detail": ENQUETE}})
    assert sorted(D) == [1, 3, 4, 5] and page.ouvertures == 2        # trois messages au plus par conversation
    assert "Jean Dupont" in posees[0] and "n'invente aucun chiffre" in posees[0] and "Pas de match nul" not in posees[0]
    v = P.construire_prompt_code([{**LISTE[0], "archetype": {}}], {}, {1: D[1]})
    assert "Fiches des absents de M1" in v and "9 buts" in v


def test_aucun_absent_ne_donne_pas_de_faux_nom():
    assert P.noms("Pour Lee Man, aucun absent nominatif confirmé (non trouvé). Pour Kowloon City, aucun absent confirmé.", ("Lee Man", "Kowloon City")) == []
    assert P.noms("Pour Lee Man : Jean Dupont (genou) selon WhoScored ; Paul Durand", ("Lee Man", "Kowloon City")) == ["Jean Dupont", "Paul Durand"]


def test_les_absents_sont_juges_sur_le_pari_final():
    v = P.construire_prompt_code([{**LISTE[0], "archetype": {}}])
    assert v.index("\nAudit du pronostic initial") < v.index("\nPari final :") < v.index("\nImpact des absences")
    bon = DETAIL.replace("Impact des absences :", "Pari final : A, pas de match nul\nImpact des absences :")
    assert juge(bon, ENQUETE)["statut"] == "COMPLET"
    assert juge(bon.replace("Pari final : A", "Pari final : R2"), ENQUETE)["manques"] == ["pari final différent du verdict"]
