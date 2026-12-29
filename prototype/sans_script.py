"""Prototype en un fichier HTML SANS AUCUN SCRIPT : tout est déjà écrit dedans, la navigation et les cartes marchent avec le navigateur seul.
Usage : python prototype/sans_script.py sortie.html [cartes par onglet]"""
import base64
import functools
import http.server
import json
import re
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

R = Path(__file__).resolve().parents[1]
MAX = int(sys.argv[2]) if len(sys.argv) > 2 else 25


class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


PRENDRE = r"""([max, vues]) => {
  const v = document.getElementById("vue"), id = h => "r-" + h.replace(/[^a-z0-9]+/gi, "-");
  v.querySelectorAll(".prono .afd-bloc").forEach(b => { if (b.closest(".prono").matches(".hors")) return; });
  const P = [...v.querySelectorAll(":scope > .prono")], moteur = v.dataset.vue === "moteur"; let reste = 0;
  [...v.querySelectorAll(".lignes > .site")].slice(24).forEach(x => x.remove());
  const fini = /Terminés/.test((v.querySelector('.bascule [aria-pressed="true"]') || {}).textContent || ""), second = [...v.querySelectorAll(".onglets > a")].findIndex(a => a.hasAttribute("aria-current")) > 0, lim = fini ? (second ? 3 : 5) : second ? 5 : /Verdict/.test((v.querySelector("h1") || {}).textContent) && !/Tous/.test((v.querySelector(".onglets [aria-current]") || {}).textContent) ? 6 : /Gemini/.test((v.querySelector("h1") || {}).textContent) ? 8 : max;
  if (v.dataset.vue === "journal") [...v.querySelectorAll(".lignes > .site")].forEach((x, i) => { if (i > 25 || x.innerHTML.length > 6e4) { if (x.innerHTML.length > 6e4) x.innerHTML = x.innerHTML.slice(0, 6e4).replace(/<[^>]*$/, "") ; else x.remove(); } });
  if (fini) v.querySelectorAll(".analyse > .autre, .site details").forEach(x => x.remove());
  if (moteur) P.slice(lim).forEach(p => { p.remove(); reste++; });
  v.querySelectorAll(".afd-dm-eq").forEach(q => {
    const T = [...q.querySelectorAll(".afd-onglet")]; if (!T.length) return;
    // lignes d'historique réduites à l'essentiel : date, adversaire, score, issue
    const court = c => { const p = [...c.querySelectorAll(".afd-dm-puces span")].map(x => x.textContent.trim()).join(", "), L = [...c.querySelectorAll("li")].map(l => { const k = [...l.children].map(y => y.textContent.replace(/\s+/g, " ").trim()); return "<p>" + k.map((y, i) => i === 1 ? "<b>" + y + "</b>" : i === k.length - 1 ? "<i class=" + y + ">" + y + "</i>" : "<span>" + y + "</span>").join("") + "</p>"; }).join(""); return (p ? "<small>" + p + "</small>" : "") + (L || "<small>" + c.textContent.trim() + "</small>"); };
    const D = T.map(t => [t.textContent.trim(), court(q.querySelector('.afd-dm-panneau[data-panneau="' + t.dataset.onglet + '"]'))]);
    q.dataset.d = JSON.stringify(D);
  });
  const c = v.cloneNode(true);
  c.querySelectorAll(".afd-dm-eq").forEach((q, n) => { if (!q.dataset.d) return; const D = JSON.parse(q.dataset.d), nom = q.querySelector(".afd-dm-nom"), ext = [...q.parentNode.children].indexOf(q) % 2;
    q.removeAttribute("data-d"); q.innerHTML = (nom ? nom.outerHTML : "") + D.map((x, i) => "<details class='h'" + (i === (ext ? 1 : 0) ? " open" : "") + "><summary>" + x[0] + "</summary>" + x[1] + "</details>").join(""); });
  c.querySelectorAll(".filtres,[data-fam],[data-tri],script").forEach(x => x.remove()); c.querySelectorAll(".rangee:empty,.tri").forEach(x => x.remove());
  c.querySelectorAll("[data-plus]").forEach(x => x.remove());
  c.querySelectorAll("a").forEach(a => { const h = a.getAttribute("href"); if (h[0] !== "#") { a.remove(); return; } const l = document.createElement("label"); l.htmlFor = id(vues[h.slice(1)] || h.slice(1)); l.className = a.className; if (a.hasAttribute("aria-current")) l.setAttribute("aria-current", "true"); l.innerHTML = a.innerHTML; a.replaceWith(l); });
  c.querySelectorAll("*").forEach(x => { [...x.attributes].forEach(t => { if (/^(data-|role|tabindex|aria-(selected|label|controls|pressed))/.test(t.name) && !(t.name === "aria-pressed")) x.removeAttribute(t.name); }); });
  if (reste) { const p = document.createElement("p"); p.className = "note"; p.textContent = "Et " + reste + " autres matchs sur la page du moteur."; const L = c.querySelectorAll(":scope > .prono"); L[L.length - 1].after(p); }
  return c.innerHTML;
}"""


def main():
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=str(R)))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    ident = lambda h: "r-" + re.sub(r"[^a-z0-9]+", "-", h, flags=re.I)
    V = {}
    with sync_playwright() as p:
        g = p.chromium.launch().new_page(viewport={"width": 414, "height": 736})
        g.goto(f"http://127.0.0.1:{s.server_port}/prototype/index.html")
        g.wait_for_selector(".grille")
        g.evaluate("window.fetch = null")
        g.evaluate("location.hash = 'pronostics'")
        g.wait_for_timeout(200)
        J = g.evaluate("[...document.querySelectorAll('.jours a')].map(a => a.hash.slice(1))")
        J0 = g.evaluate("document.querySelector('.jours [aria-current]').hash.slice(1)")
        M = g.evaluate("Object.entries(D.moteurs).map(([k, T]) => [k, k === 'corners' ? 3 : T.length])")
        jr = len(g.evaluate("K.s._journal"))
        alias = {"pronostics": J0, "journal": "journal/0", **{f"moteur/{k}": f"moteur/{k}/0" for k, _ in M}}

        def vue(h):
            g.evaluate("h => { location.hash = h }", h)
            g.wait_for_timeout(120)

        def prendre(cle):
            V[cle] = re.sub(r">\s+<", "><", g.evaluate(PRENDRE, [MAX, alias])).replace(' class=""', "")

        for h in ["accueil", *J, "moteurs", "tickets", *(f"journal/{i}" for i in range(jr))]:
            vue(h)
            prendre(h)
        for k, n in M:
            for i in range(n):
                h = f"moteur/{k}/{i}"
                vue("accueil")
                vue(h)
                Z = g.evaluate("[...document.querySelectorAll('[data-passes]')].map(b => [b.dataset.passes, b.getAttribute('aria-pressed')])")
                actif = next((z for z, a in Z if a == "true"), None)
                for z in ([z for z, _ in Z] or [None]):
                    cle = h if z == actif else f"{h}/{z}"
                    if z is not None and not (k == "selector" and z == "1"):
                        g.evaluate("z => document.querySelector(`[data-passes=\"${z}\"]`).click()", z)
                        if g.locator("[data-plus]").count():
                            g.evaluate("document.querySelector('[data-plus]').click()")
                    elif k == "selector" and z == "1":
                        continue
                    prendre(cle)
                    V[cle] = re.sub(r'<button type="button"( aria-pressed="(?:true|false)")?>(À venir|Commencés|Terminés)(.*?)</button>', lambda q: '<label class="b"' + (q[1] or "") + ' for="' + ident("resultats" if k == "selector" and q[2] == "Terminés" else (lambda zz: h if zz == actif else f"{h}/{zz}")({"À venir": "0", "Commencés": "2", "Terminés": "1"}[q[2]])) + '">' + q[2] + q[3] + "</label>", V[cle])
        vue("accueil")
        vue("resultats")
        jours = g.evaluate("[...document.querySelectorAll('[data-jour]')].map(b => b.dataset.jour)")
        for i, j in enumerate(jours):
            g.evaluate("j => document.querySelector(`[data-jour=\"${j}\"]`).click()", j)
            cle = "resultats" if not i else f"resultats/{j}"
            prendre(cle)
            n = iter(jours)
            V[cle] = re.sub(r'<button type="button"( aria-pressed="\w+")>(.*?)</button>', lambda q: (lambda jj: f'<label class="b"{q[1]} for="{ident("resultats" if jj == jours[0] else "resultats/" + jj)}">{q[2]}</label>')(next(n)), V[cle])
        nav = g.evaluate("[...document.querySelectorAll('#nav a')].map(a => [a.hash.slice(1), a.innerHTML])")
        haut = g.evaluate("document.querySelector('.haut a').innerHTML")
    css = (R / "af-derniers-onglets.css").read_text(encoding="utf-8") + (R / "prototype/parcours.css").read_text(encoding="utf-8")
    css = re.sub(r"@font-face\{[^}]*latin-ext[^}]*\}", "", css).replace("../fonts/inter-latin.woff2", "data:font/woff2;base64," + base64.b64encode((R / "fonts/inter-latin.woff2").read_bytes()).decode())
    css = re.sub(r"(?<=[\s>,}(])a(?=[{,:\s\[)+>.])(?![^{}]*;)", ":is(a,label)", css).replace(".bascule button", ".bascule .b").replace(".trois button", ".trois .b").replace(".cal button", ".cal .b")
    ids = {ident(c) for c in V}
    css += """body{padding:0}label{cursor:pointer}.choix{position:fixed;top:0;left:0;width:1px;height:1px;opacity:0;pointer-events:none}
html,body{height:100%}.ecran{display:none;position:fixed;top:0;right:0;bottom:0;left:0;flex-direction:column;background:var(--fond)}.ecran .haut{position:static;flex:none}.ecran main{flex:1;width:100%;overflow-y:auto;-webkit-overflow-scrolling:touch;padding-bottom:30px}.ecran nav{position:static;flex:none;transform:none;width:100%}.bascule .b{display:grid;place-items:center;border-radius:11px;text-align:center}.bascule .b{display:flex;align-items:center;justify-content:center;gap:5px;min-height:44px;font-weight:650}.cal .b{display:block;border-radius:14px}
.h>summary{display:flex;align-items:center;min-height:44px;font-weight:650;color:var(--accent);cursor:pointer}.moteur,.sel,.barre{cursor:pointer}
.h p{display:grid;grid-template-columns:58px minmax(0,1fr) auto 26px;gap:8px;align-items:center;padding:7px 0;border-bottom:1px solid var(--fin);font-size:.9375rem}.h p b{font-weight:600}.h p span:first-child,.h small{color:var(--doux);font-size:.8125rem}.h p i{font-style:normal;font-weight:700;text-align:center;color:var(--doux)}.h p .V{color:var(--oui)}.h p .D{color:var(--non)}
""" + "".join(f"#{i}:checked~#v{i[1:]}{{display:flex}}" for i in sorted(ids))
    rub = lambda c: {"moteur": "moteurs", "journal": "resultats"}.get(c.split("/")[0], c.split("/")[0])
    corps = "".join(f'<input class="choix" type="radio" name="v" id="{ident(c)}"{" checked" if c == "accueil" else ""}>' for c in V)
    for c, h in V.items():
        barre = "".join(f'<label for="{ident(alias.get(x, x))}"{" aria-current=page" if x == rub(c) else ""}>{y}</label>' for x, y in nav)
        corps += f'<div class="ecran" id="v{ident(c)[1:]}"><header class="haut"><label for="r-accueil" style="display:flex;align-items:center;gap:8px;min-height:44px">{haut}</label></header><main>{h}</main><nav>{barre}</nav></div>\n'
    manque = {x for x in re.findall(r'for="([^"]+)"', corps)} - ids
    assert not manque, sorted(manque)[:10]
    assert "<button" not in corps and "<script" not in corps, re.findall(r"<button.{80}", corps)[:3]
    h = f'<!DOCTYPE html>\n<html lang="fr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>ARCHETYPE Foot, prototype</title><style>{css}</style></head><body>\n{corps}</body></html>'
    Path(sys.argv[1]).write_text(h, encoding="utf-8")
    print(len(V), "écrans,", round(len(h.encode()) / 1e6, 2), "Mo")
    print({c: round(len(x) / 1000) for c, x in sorted(V.items(), key=lambda z: -len(z[1]))[:12]})


main()
