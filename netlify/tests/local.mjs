// Site complet en local, comptes en mémoire : node netlify/tests/local.mjs [port]. Données lues dans SITE (défaut : site/).
import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { extname, join, normalize } from "node:path";
import { api, atelier } from "../lib/serveur.mjs";

const RACINE = new URL("../../", import.meta.url).pathname, port = Number(process.argv[2] || 8888), m = new Map(), copie = (v) => (v === undefined ? null : structuredClone(v));
const DONNEES = process.env.DONNEES || join(RACINE, "site/donnees"), PRIVE = process.env.PRIVE || join(RACINE, "data/distribution/abonnes.json"), COMMERCIAL = process.env.COMMERCIAL || join(RACINE, "config/commercial.json");
const stockage = { lire: async (k) => copie(m.get(k)), ecrire: async (k, v) => void m.set(k, copie(v)), creer: async (k, v) => !m.has(k) && !!m.set(k, copie(v)), effacer: async (k) => void m.delete(k), lister: async (p) => [...m.keys()].filter((k) => k.startsWith(p)) };
const TYPES = { ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css", ".json": "application/json", ".svg": "image/svg+xml", ".woff2": "font/woff2" };
const CSP = /Content-Security-Policy = "([^"]+)"/.exec(await readFile(join(RACINE, "netlify.toml"), "utf8"))[1];
createServer(async (q, r) => {
  const url = new URL(q.url, `http://localhost:${port}`), morceaux = []; for await (const x of q) morceaux.push(x);
  const o = { stockage, adminMotDePasse: process.env.ADMIN_MOT_DE_PASSE || "", reseau: "local", commercial: JSON.parse(await readFile(COMMERCIAL)), fichiers: JSON.parse(await readFile(join(RACINE, "netlify/atelier.json"))),
    lireFichier: (c) => readFile(c === "data/distribution/abonnes.json" ? PRIVE : join(RACINE, c)) };
  const req = () => new Request(url, { method: q.method, headers: q.headers, body: morceaux.length ? Buffer.concat(morceaux) : undefined });
  try {
    const rep = url.pathname.startsWith("/api/") ? await api(req(), o) : /^\/atelier(\/|$)/.test(url.pathname) ? await atelier(req(), o) : null;
    if (rep) { r.writeHead(rep.status, Object.fromEntries(rep.headers)); return r.end(Buffer.from(await rep.arrayBuffer())); }
    const c = normalize(url.pathname === "/" ? "/index.html" : url.pathname), f = c.startsWith("/donnees/") ? join(DONNEES, c.slice(9)) : join(RACINE, "site", c), t = await readFile(f);
    r.writeHead(200, { "Content-Type": TYPES[extname(c)] || "application/octet-stream", "Content-Security-Policy": CSP }); r.end(t);
  } catch (e) { r.writeHead(e.code === "ENOENT" ? 404 : 500); r.end(); }
}).listen(port, () => console.log("http://localhost:" + port));
