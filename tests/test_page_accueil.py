"""Page d'accueil (index.html, présentation des pages moteurs depuis le 08/12/2026).
Statique : barre commune, bouton de thème, identifiants lus par le script, fichiers chargés présents.
Navigateur : la page est ouverte avec un tickets_accueil.json fabriqué par accueil_tickets.pipeline ;
les tickets, les détails, les chiffres et le mode nuit doivent fonctionner sans erreur JavaScript."""
from __future__ import annotations

import glob
import json
import mimetypes
import os
import re
from datetime import datetime, timezone
from pathlib import Path

import pytest

import accueil_tickets as T

RACINE = Path(__file__).resolve().parent.parent
PAGE = (RACINE / "index.html").read_text(encoding="utf-8")
MAINTENANT = datetime(2026, 12, 8, 6, 0, tzinfo=timezone.utc)


def test_barre_commune_et_bouton_de_theme():
    assert PAGE.count('class="af-barre"') == 1 and 'href="af-barre.css"' in PAGE
    assert PAGE.count('id="ax-bouton-theme"') == 1 and 'getElementById("ax-bouton-theme")' in PAGE
    assert '<body class="ax-page af-fond af-v3">' in PAGE and 'class="ax-conteneur ac"' in PAGE
    assert re.findall(r'aria-current="page"', PAGE) == ['aria-current="page"']
    assert '<a href="index.html" aria-current="page"' in PAGE


def test_liens_et_fichiers_charges_existent():
    for h in set(re.findall(r'(?:href|src)="([^"#?:]+\.(?:html|css|js))', PAGE)):
        assert (RACINE / h).exists(), h


def test_identifiants_lus_par_le_script_presents():
    ids = set(re.findall(r'texte\("([\w-]+)"', PAGE)) | set(re.findall(r'getElementById\("([\w-]+)"\)', PAGE))
    for t in re.findall(r'\["\w+","([\w-]+)","([\w-]+)"', PAGE):
        ids |= set(t)
    assert {"d-n", "d-cote", "d-dates", "d-gain", "d-net", "liste-tickets", "c-v3", "c-journal", "c-total"} <= ids
    for i in ids:
        assert PAGE.count(f'id="{i}"') == 1, i


def test_page_lit_le_fichier_ecrit_par_le_pipeline():
    assert T.SORTIE == RACINE / "data" / "accueil" / "tickets_accueil.json"
    assert 'fetch("data/accueil/tickets_accueil.json"' in PAGE


# ── Rendu réel dans Chromium ──────────────────────────────────────────────────────────────────────────

BUTS = [(2, 1), (1, 1), (3, 0), (2, 2), (1, 2), (2, 0), (3, 1)]           # 7 matchs passés à 2 buts ou plus


def _match(i):
    hist = [{"date": f"2026-11-{30 - j:02d}", "adversaire": "Z", "marques": a, "encaisses": b} for j, (a, b) in enumerate(BUTS)]
    return {"match_id": f"m{i}", "date": "2026-12-08", "coup_d_envoi_utc": f"2026-12-08T{12 + i:02d}:00:00Z", "competition": "Italie : Série B",
            "domicile": f"Dom {i}", "exterieur": f"Ext {i}", "statut": "a_venir", "buts_attendus": [1.5, 1.2],
            "derniers_matchs": {"dom": hist, "ext": hist}, "paris": {"buts": [{"marche": "total_plus_1.5", "libelle": "Plus de 1,5 buts", "cote": 1.40}]}}


def _sigma(i):
    return {"match_id": f"m{i}", "coup_d_envoi_utc": f"2026-12-08T{12 + i:02d}:00:00Z", "marche": "over_under_1.5|plus", "cote": 1.40,
            "domicile": f"Dom {i}", "exterieur": f"Ext {i}", "competition": "Italie : Série B", "libelle": "Plus de 1,5 buts"}


def _tickets(tmp_path):
    S = {}
    pages = {"verdict": {"matchs": [_match(i) for i in range(7)]}, "elites": {"a_venir": []}, "sigma": {"a_venir": [_sigma(i) for i in range(7)]}, "sigma_europe": {"a_venir": []}}
    for k, v in pages.items():
        (tmp_path / k).mkdir()
        (tmp_path / k / T.FICHIER.get(k, "pronostics.json")).write_text(json.dumps(v))
        S[k] = tmp_path / k
    T.pipeline(MAINTENANT, S, tmp_path / "accueil")
    return (tmp_path / "accueil" / "tickets_accueil.json").read_bytes()


def _navigateur(p):
    try:
        return p.chromium.launch()
    except Exception:
        for e in glob.glob("/opt/pw-browsers/chromium-*/chrome-linux*/chrome"):
            return p.chromium.launch(executable_path=e)
        raise


def test_rendu_dans_le_navigateur(tmp_path):
    sync = pytest.importorskip("playwright.sync_api")
    tickets = _tickets(tmp_path)
    stats = json.dumps({"bilan": {"par_source": {"moteur_v3": {"regles": 200, "reussis": 130}, "journal": {"regles": 100, "reussis": 64}}}}).encode()

    def sert(route):
        chemin = route.request.url.split("http://af.local/", 1)[1].split("?")[0]
        if chemin == "data/accueil/tickets_accueil.json":
            return route.fulfill(body=tickets, content_type="application/json")
        if chemin == "data/selection_generateur_historique.json":
            return route.fulfill(body=stats, content_type="application/json")
        f = RACINE / chemin
        if f.is_file():
            return route.fulfill(body=f.read_bytes(), content_type=mimetypes.guess_type(str(f))[0] or "text/plain")
        return route.fulfill(status=404, body="")

    with sync.sync_playwright() as p:
        try:
            b = _navigateur(p)
        except Exception as e:                                   # pas de Chromium installé : rien à vérifier ici
            pytest.skip(f"Chromium indisponible : {e}")
        page = b.new_page(viewport={"width": 414, "height": 900})
        erreurs = []
        page.on("pageerror", lambda e: erreurs.append(str(e)))
        page.route("http://af.local/**", sert)
        page.goto("http://af.local/index.html")
        page.wait_for_function("document.querySelectorAll('#liste-tickets .ticket').length > 0")
        page.wait_for_function("document.getElementById('c-total').textContent !== '…'")

        assert erreurs == []
        assert page.locator("#liste-tickets .ticket").count() == 1                     # un seul ticket (Catégories retiré le 08/12/2026)
        assert page.locator("#liste-tickets .ticket.recommande").count() == 0
        t1 = page.locator("#liste-tickets .ticket").nth(0)
        assert t1.locator(".sel").count() == 5                                         # cote 5 minimum : 1,40^5 = 5,38
        assert "6 derniers : 6/6" in t1.inner_text() and "Sigma" in t1.inner_text() and "Catégories" not in page.inner_text("#liste-tickets")
        assert page.inner_text("#c-v3") == "65 %" and page.inner_text("#c-journal") == "64 %" and page.inner_text("#c-total") == "300"
        assert "Matchs du" in page.inner_text("#date-jour")
        t1.click()                                                                     # choisir un ticket remplit les détails
        assert page.inner_text("#d-n") == "5" and "FCFA" in page.inner_text("#d-gain")

        assert page.evaluate("document.body.classList.contains('theme-nuit')") is False
        page.click("#ax-bouton-theme")
        assert page.evaluate("document.body.classList.contains('theme-nuit')") is True
        assert page.evaluate("localStorage.getItem('archetype_theme_nuit')") == "1"
        assert page.evaluate("document.querySelectorAll('.af-nav a').length") >= 10
        b.close()
