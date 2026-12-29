"""Prototype : reprend le contenu RÉEL des cartes et des sections du site (ce que la page affiche une fois la carte dépliée), sans rien réécrire.
Usage : python prototype/capturer.py  ->  prototype/contenu.js (textes dédoublonnés). Demande playwright. Aucun fichier du site n'est modifié."""
import functools
import http.server
import json
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

R = Path(__file__).resolve().parents[1]
HEURE = json.loads((R / "data/selector/classement.json").read_text(encoding="utf-8")).get("gele_le")


class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


JS = r"""
window.PROPRE = (() => {
  const E = t => t.replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));
  const GARDE = new Set(["TABLE", "THEAD", "TBODY", "TR", "TD", "TH", "UL", "OL", "LI", "P", "DETAILS", "SUMMARY", "H2", "H3", "H4", "H5"]);
  function net(x) {
    if (x.nodeType === 3) return E(x.textContent.replace(/\s+/g, " "));
    if (x.nodeType !== 1 || x.matches("svg,script,style,select,input,button,.afd-bloc,.ax-summary-cache,.ax-match,.afc,.vf-cat-marches,.vf-meilleur,.gp-voir,.pt-voir,.jr-onglets,.ax-pied,.ds-lien,[hidden]")) return "";
    if (x.tagName === "BR") return "<br>";
    const h = [...x.childNodes].map(net).join(""); if (!h.trim()) return x.tagName === "TD" || x.tagName === "TH" ? "<td></td>" : "";
    const T = x.tagName;
    if (x.matches(".om-bloc-titre,.om-titre")) return "<h5>" + h + "</h5>";
    if (/^H[2-5]$/.test(T)) return "<h5>" + h + "</h5>";
    if (GARDE.has(T)) { const t = T.toLowerCase(), s = x.colSpan > 1 ? ' colspan="' + x.colSpan + '"' : ""; return "<" + t + s + ">" + h + "</" + t + ">"; }
    if (T === "B" || T === "STRONG") return "<b>" + h + "</b>";
    const d = getComputedStyle(x).display;
    if (/^(inline|contents)/.test(d)) return "<span>" + h + "</span> ";
    const N = x.children.length, col = /grid/.test(d) ? getComputedStyle(x).gridTemplateColumns.split(" ").length : 0, feuilles = [...x.children].every(y => !y.children.length);
    if (N === 2 && feuilles && x.textContent.trim().length < 60 && [...x.childNodes].every(y => y.nodeType !== 3 || !y.textContent.trim())) return '<div class="v">' + h + "</div>";
    if (col > 1 && col < 6 && N >= col) return '<div class="g" style="--n:' + col + '">' + [...x.children].map(y => "<div>" + (net(y) || "&nbsp;") + "</div>").join("") + "</div>";
    return (/flex/.test(d) && N > 1 ? '<div class="l">' : "<div>") + h + "</div>";
  }
  const lisse = h => { let a; do { a = h; h = h.replace(/<span>([^<]*)<\/span>/g, "$1").replace(/<div>(<div[^>]*>(?:(?!<\/?div).)*<\/div>)<\/div>/g, "$1").replace(/<div>\s*<\/div>/g, ""); } while (a !== h); return h.replace(/ {2,}/g, " ").trim(); };
  return {
    cartes() {
      const S = {};
      document.querySelectorAll(".ax-carte").forEach(c => {
        const d = c.querySelector(".ax-dom"), e = c.querySelector(".ax-ext"); if (!d || !e || (c.closest("[hidden]"))) return;
        const B = [];
        c.querySelectorAll(".ax-panneau[hidden],.ax-detail-rang[hidden]").forEach(x => x.removeAttribute("hidden"));
        c.querySelectorAll(":scope>.om-corps>*,:scope>.ax-panneaux>*,:scope>.ax-details>.ax-details-corps>*,:scope>details>.ax-details-corps>*").forEach(x => { const h = lisse(net(x)); if (h && h !== "<h5>Derniers matchs</h5>" && !/^(<div>)?<h5>(Meilleur pari du match|Derniers matchs|Marchés )/.test(h)) B.push(h); });
        S[d.textContent.trim() + "|" + e.textContent.trim()] = [...new Set(B)];
      });
      return S;
    },
    sections(sel) { return [...document.querySelectorAll(sel)].filter(x => !x.closest(".ax-carte .ax-carte")).map(x => lisse(net(x))).filter(Boolean); }
  };
})();
"""


def main():
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=str(R)))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{s.server_port}/"
    T, index = [], {}

    def ref(h):
        if h not in index:
            index[h] = len(T)
            T.append(h)
        return index[h]

    cartes, sections, J = {}, {}, []
    with sync_playwright() as p:
        b = p.chromium.launch()

        def page(nom, attente=2500):
            c = b.new_context(viewport={"width": 414, "height": 736})
            c.clock.set_fixed_time(HEURE)
            g = c.new_page()
            g.goto(url + nom)
            g.wait_for_timeout(attente)
            g.evaluate(JS)
            return g

        def prendre(g, cle, sel):
            C = g.evaluate("PROPRE.cartes()")
            cartes[cle] = {k: [ref(h) for h in v] for k, v in C.items()}
            sections[cle] = [ref(h) for h in g.evaluate("s => PROPRE.sections(s)", sel)]
            sections.setdefault("_journal", J)
            print(cle, len(C), "cartes,", len(sections[cle]), "sections,", len(T), "textes")

        def onglet(g, selecteur):
            g.evaluate("s => document.querySelector(s).click()", selecteur)
            g.wait_for_timeout(1500)

        g = page("pronostics_verif.html", 6000)
        for cle, o in (("verdict/0", "tous"), ("verdict/5", "regles"), ("verdict/6", "etude"), ("verdict/7", "plus15"), ("verdict/8", "plus25"), ("verdict/9", "moins35"), ("categories/0", "categories"), ("best/0", "bestSelection")):
            onglet(g, f'[data-vf="{o}"]')
            prendre(g, cle, ".ax-entete p,.ax-entete details,#vf-bilan,#vf-analyse-contextuelle")
        for nom, moteur, s in (("sigma", "sigma/0", "#sg-verdict,#sg-chiffres"), ("elites", "elites/0", "#el-chiffres"), ("scenarios", "scenarios/0", "[id$=chiffres],[id$=bilan]"), ("moteurs", "moteurs/0", "[id$=chiffres],[id$=bilan]"), ("gemini", "gemini/0", "#gp-bilan"), ("v3", "v3/0", "#ms-panneau"), ("selections", "selections/0", "[id$=chiffres],[id$=bilan]")):
            prendre(page(f"pronostics_{nom}.html"), moteur, ".ax-entete p,.ax-entete details," + s)
        for nom, O in (("pat", ("buts", "points", "robustes", "classement", "btts")), ("trident", ("tout", "sigma"))):
            g = page(f"pronostics_{nom}.html")
            for i, o in enumerate(O):
                onglet(g, f'[data-ptcas="{o}"]')
                prendre(g, f"{nom}/{i}", ".ax-entete p,.ax-entete details,[id$=chiffres],[id$=bilan]")
        g = page("pronostics_europe.html")
        for i, o in enumerate(("europe", "sigma")):
            onglet(g, f'[data-eu="{o}"]')
            prendre(g, f"europe/{i}", ".ax-entete p,.ax-entete details,[id$=chiffres]:not([hidden] *),[id$=bilan]:not([hidden] *)")
        prendre(page("selector.html"), "selector/0", ".sx-confiance")
        g = page("index.html")
        prendre(g, "accueil", "main>section,main>h2")
        g = page("tickets.html")
        prendre(g, "tickets", "main>.section,#tn-coriaces,#tn-jours")
        g = page("journal.html", 5000)
        J += [x.strip() for x in g.locator(".jr-onglets button").all_text_contents()]
        for i in range(len(J)):
            g.evaluate("i => document.querySelectorAll('.jr-onglets button')[i].click()", i)
            g.wait_for_timeout(700)
            prendre(g, f"journal/{i}", ("#resume," if i == 0 else "") + ".jr-onglet:not([hidden])>*")
        g = page("corners_cartons.html", 3000)
        for i in range(3):
            g.evaluate("i => document.querySelectorAll('#onglets button')[i].click()", i)
            g.wait_for_timeout(900)
            prendre(g, f"corners/{i}", "#matchs>*,#refus,#bilan,main>.bandeau:not(#bilan)")
    return T, cartes, sections


if __name__ == "__main__":
    T, C, S = main()
    (R / "prototype/contenu.js").write_text("window.K=" + json.dumps({"t": T, "c": C, "s": S}, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    print((R / "prototype/contenu.js").stat().st_size)
