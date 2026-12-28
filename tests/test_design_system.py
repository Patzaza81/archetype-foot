"""Système de design ARCHETYPE (28/12/2026) : une seule source (af-design.css, af-design.js), chargée en dernier sur toutes les pages.
Présentation seule. Règles d'usage : docs/DESIGN_SYSTEM.md."""
import functools
import http.server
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
