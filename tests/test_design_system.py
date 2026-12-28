"""Système de design ARCHETYPE (28/12/2026) : une seule source (af-design.css, af-design.js), chargée en dernier sur toutes les pages.
Présentation seule. Règles d'usage : docs/DESIGN_SYSTEM.md."""
import functools
import http.server
import json
import re
import threading
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]
PAGES = sorted(p.name for p in RACINE.glob("*.html") if p.name != "admin.html")
CSS = (RACINE / "af-design.css").read_text(encoding="utf-8")
JS = (RACINE / "af-design.js").read_text(encoding="utf-8")


@pytest.mark.parametrize("page", PAGES)
def test_chaque_page_charge_le_systeme_en_dernier(page):
    s = (RACINE / page).read_text(encoding="utf-8")
    assert re.search(r'<body class="[^"]*\baf-ds\b', s)
    feuilles = re.findall(r'<link rel="stylesheet" href="([^"?]+)', s)
    assert feuilles[-1] == "af-design.css" and feuilles.count("af-design.css") == 1
    assert "<style" not in s[s.index('href="af-design.css'):s.index("</head>")]
    scripts = re.findall(r'<script src="([^"?]+)', s)
    assert scripts[-1] == "af-design.js" and scripts.count("af-design.js") == 1
    assert s.count('class="af-barre"') == 1 and s.count('id="ax-bouton-theme"') == 1


def test_polices_presentes():
    for f in re.findall(r'url\("([^"]+)"\)', CSS):
        assert (RACINE / f).stat().st_size > 1000


def test_le_systeme_ne_lit_ni_ne_modifie_aucune_donnee():
    assert "fetch(" not in JS and "XMLHttpRequest" not in JS and ".json" not in JS


def _jetons(bloc):
    return dict(re.findall(r"(--ds-[\w-]+):([^;}]+)", bloc))


def _contraste(a, b):
    def lum(h):
        v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        v = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in v]
        return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]
    x, y = lum(a), lum(b)
    return (max(x, y) + .05) / (min(x, y) + .05)


def test_contrastes_des_jetons():
    clair = _jetons(re.search(r"body\.af-ds\{(.*?)\}", CSS, re.S).group(1))
    nuit = {**clair, **_jetons(re.search(r"body\.af-ds\.theme-nuit\{(.*?)\}", CSS, re.S).group(1))}
    for T in (clair, nuit):
        val = lambda n: T[re.match(r"var\((.*)\)", T[n]).group(1)] if T[n].startswith("var(") else T[n]
        for texte in ("--ds-texte", "--ds-doux", "--ds-accent"):
            for fond in ("--ds-fond", "--ds-carte", "--ds-creux", "--ds-teinte"):
                assert _contraste(val(texte), val(fond)) >= 4.5, (texte, fond)
        assert _contraste("#FFFFFF", val("--ds-plein")) >= 4.5


@pytest.fixture(scope="module")
def navigateur():
    api = pytest.importorskip("playwright.sync_api")

    class H(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=str(RACINE)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with api.sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception:
            pytest.skip("Chromium absent")
        yield b, f"http://127.0.0.1:{srv.server_port}/"
        b.close()
    srv.shutdown()


def test_replis_theme_et_memoire_des_filtres(navigateur):
    b, url = navigateur
    page = b.new_context(viewport={"width": 390, "height": 844}).new_page()
    erreurs = []
    page.on("pageerror", lambda e: erreurs.append(str(e)))
    page.goto(url + "pronostics_pat.html")
    page.wait_for_selector(".ds-rangee")
    # introduction : deux lignes, puis tout le texte
    p = page.locator(".om-intro p").first
    avant = p.bounding_box()["height"]
    page.locator(".om-intro .ds-lien").click()
    assert p.bounding_box()["height"] > avant
    # période et onglet choisis : retrouvés après un passage sur une autre page
    page.locator('[data-mode="tomorrow"]').click()
    onglet = page.locator("#pt-cas .om-onglet").nth(1)
    onglet.click()
    nom = page.locator("#pt-cas .om-onglet-actif").inner_text()
    page.goto(url + "pronostics_trident.html")
    page.wait_for_selector("#af-date-navigation")
    assert page.locator('[data-mode="tomorrow"]').get_attribute("aria-pressed") == "true"
    page.goto(url + "pronostics_pat.html")
    page.wait_for_selector(".ds-rangee")
    page.wait_for_timeout(500)
    assert page.locator("#pt-cas .om-onglet-actif").inner_text() == nom
    # thème : page qui n'a pas de script pour le bouton
    page.goto(url + "tickets.html")
    page.locator("#ax-bouton-theme").click()
    assert page.evaluate("document.body.classList.contains('theme-nuit') && localStorage.getItem('archetype_theme_nuit') === '1'")
    assert erreurs == []


@pytest.mark.parametrize("largeur", [320, 414])
def test_aucun_debordement_et_cibles_de_44_px(navigateur, largeur):
    b, url = navigateur
    c = b.new_context(viewport={"width": largeur, "height": 736}, is_mobile=True, has_touch=True)
    for nom in PAGES:
        page = c.new_page()
        page.goto(url + nom)
        page.wait_for_timeout(1200)
        assert page.evaluate("document.documentElement.scrollWidth") <= largeur, nom
        petites = page.evaluate("""[...document.querySelectorAll('button,select,summary,.af-barre a')].filter(e=>e.offsetParent)
          .filter(e=>{const r=e.getBoundingClientRect();return r.width&&r.height<43.5}).map(e=>e.className||e.textContent.slice(0,20))""")
        assert petites == [], (nom, petites[:5])
        page.close()


# ───── Le duel (28/12/2026) ─────
@pytest.mark.donnees_du_jour
def test_duel_lecture_seule():
    js = (RACINE / "af-duel.js").read_text(encoding="utf-8")
    assert set(re.findall(r'"(data/[^"]+)"', js)) == {"data/selector/classements/", "data/classements_matchs.json", "data/verif_pronostics/page_verif.json", "data/selector/bilan.json"}
    assert "POST" not in js and "localStorage" not in js


@pytest.mark.donnees_du_jour
def test_noms_des_paris_du_duel(navigateur):
    """Chaque marché réel du Selector a un nom simple et sans ambiguïté ; un marché inconnu garde le sien."""
    b, url = navigateur
    page = b.new_page()
    page.goto(url + "index.html")
    nom = lambda m: page.evaluate("m => AFDuel.nomPari(m, 'Dom', 'Ext')", m)
    attendus = {"1": "Dom gagne", "2": "Ext gagne", "1N": "Dom ou nul", "N2": "Ext ou nul", "12": "Pas de match nul", "total_moins_3.5": "Moins de 3,5 buts", "total_plus_1.5": "Plus de 1,5 buts",
                "cage_ext_non": "Dom marque", "cage_dom_non": "Ext marque", "ext_moins_1.5": "Ext : moins de 1,5 buts", "handicap_-1.5|exterieur": "Handicap Ext +1,5", "handicap_1.5|domicile": "Handicap Dom +1,5",
                "handicap_3issues_-2|2": "Handicap 3 issues −2 : Ext", "1N&total_moins_4.5": "Dom ou nul et moins de 4,5 buts", "marche_inconnu": "marche inconnu"}
    assert {m: nom(m) for m in attendus} == attendus
    reels = {p["marche"] for p in json.loads((RACINE / "data/selector/bilan.json").read_text(encoding="utf-8"))["pronostics"]}
    assert not [m for m in reels if re.search(r"_|\||&", nom(m))]
    page.close()


@pytest.mark.donnees_du_jour
def test_calendrier_du_journal_egal_au_bilan_reel(navigateur):
    b, url = navigateur
    bilan = json.loads((RACINE / "data/selector/bilan.json").read_text(encoding="utf-8"))
    jours = {j: v["retenus"] for j, v in bilan["par_jour"].items() if v["retenus"].get("regles")}
    page = b.new_context(viewport={"width": 414, "height": 736}).new_page()
    page.goto(url + "journal.html")
    page.wait_for_selector(".du-cal button")
    if page.locator(".du-avant").count():
        page.click(".du-avant")
    vus = dict(page.evaluate("[...document.querySelectorAll('.du-cal button')].map(b => [b.dataset.j, b.querySelector('small').textContent])"))
    assert vus == {j: f"{r['gagnes']}/{r['regles']}" for j, r in jours.items()}
    assert int(page.inner_text(".du-gagnes b")) == bilan["retenus"]["gagnes"] == sum(r["gagnes"] for r in jours.values())
    j = sorted(jours)[0]
    page.click(f'.du-cal [data-j="{j}"]')
    if page.locator(".du-plus").count():
        page.click(".du-plus")
    assert page.locator(".du-fini").count() == jours[j]["regles"] and page.locator(".du-fini:not(.du-non)").count() == jours[j]["gagnes"]
    # le vrai contenu du Journal est toujours là
    assert page.locator(".jr-onglets button").count() == 5 and page.locator("#resume .jr-chiffre").count() == 4


@pytest.mark.parametrize("page_html", PAGES)
def test_barre_du_bas_garde_tous_les_liens(navigateur, page_html):
    b, url = navigateur
    page = b.new_context(viewport={"width": 414, "height": 736}).new_page()
    page.goto(url + page_html, wait_until="domcontentloaded")
    liens = lambda s: set(page.eval_on_selector_all(s, "L => L.map(a => a.getAttribute('href'))"))
    assert liens(".af-nav a") == liens(".ds-bas a, .ds-liens a")
    page.click(".ds-bas button")
    assert page.locator(".ds-feuille").is_visible()
    page.close()
