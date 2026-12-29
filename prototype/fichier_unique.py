"""Prototype en un seul fichier HTML (données compressées), pour l'ouvrir sans réseau. Usage : python prototype/fichier_unique.py sortie.html"""
import base64
import re
import sys
import zlib
from pathlib import Path

P = Path(__file__).resolve().parent
o = lambda f: (P / f).resolve().read_text(encoding="utf-8")
b64 = lambda x: base64.b64encode(x).decode()
h, j = o("index.html"), o("parcours.js")


def un(s, a, b):
    assert s.count(a) == 1, (a, s.count(a))
    return s.replace(a, b)


j = un(j, "location.hash.slice(1)", "route")     # navigation sans changer l'adresse : marche dans un aperçu fermé
j = un(j, 'window.addEventListener("hashchange", function () { rendre(); });', 'document.addEventListener("click", function (ev) { var a = ev.target.closest && ev.target.closest(\'a[href^="#"]\'); if (!a) return; ev.preventDefault(); route = a.getAttribute("href").slice(1); rendre(); });')
j = un(j, 'location.hash.indexOf("moteur/selector") > 0', 'route.indexOf("moteur/selector") === 0')
j = un(j, 'location.hash = "resultats"; return;', 'route = "resultats"; rendre(); return;')
j = un(j, "var D = window.D,", 'var route = "accueil", D = window.D,')
j = j.replace('"../', '"https://deploy-preview-266--archetype-foot.netlify.app/').replace('href="../', 'href="https://deploy-preview-266--archetype-foot.netlify.app/')
css = o("../af-derniers-onglets.css") + o("parcours.css")
for f in ("inter-latin.woff2", "inter-latin-ext.woff2"):
    css = css.replace(f"../fonts/{f}", "data:font/woff2;base64," + b64((P / "../fonts" / f).read_bytes()))
h = re.sub(r'<link rel="stylesheet"[^>]*>\n?', "", h).replace("</head>", "<style>" + css + "</style>\n</head>")
donnees = "".join(f'window.{v}=JSON.parse(fflate.strFromU8(fflate.unzlibSync(Uint8Array.from(atob("{b64(zlib.compress(o(f)[9:].rstrip().rstrip(";").encode(), 9))}"),function(c){{return c.charCodeAt(0)}}))));' for v, f in (("D", "donnees.js"), ("K", "contenu.js")))
S = {"donnees.js": o("fflate.js") + "\n" + donnees, "contenu.js": "", "../drapeaux.js": o("../drapeaux.js"), "../af-derniers-onglets.js": o("../af-derniers-onglets.js"), "parcours.js": j}
for f, c in S.items():
    h = un(h, f'<script src="{f}"></script>', "<script>" + c.replace("</script", "<\\/script") + "</script>" if c else "")
Path(sys.argv[1]).write_text(h, encoding="utf-8")
print(len(h))
