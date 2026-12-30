import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { gunzipSync } from "node:zlib";
import { api, atelier } from "../lib/serveur.mjs";
import { telephone } from "../lib/comptes.mjs";

const O = "https://exemple.test", ADMIN = "phrase-longue-de-test";
const COMMERCIAL = { offres: [{ nom: "1 mois", jours: 30, prix_fcfa: 1 }], paiements: [{ moyen: "MTN Mobile Money", numero: "x", nom: "x" }] };
function monde(plus = {}) {
  const m = new Map(), copie = (v) => (v === undefined ? null : structuredClone(v));
  const w = { m, t: Date.parse("2026-12-30T08:00:00Z"), adminMotDePasse: ADMIN, reseau: "1.1.1.1", ...plus };
  w.stockage = { lire: async (k) => copie(m.get(k)), ecrire: async (k, v) => void m.set(k, copie(v)), creer: async (k, v) => !m.has(k) && !!m.set(k, copie(v)), effacer: async (k) => void m.delete(k), lister: async (p) => [...m.keys()].filter((k) => k.startsWith(p)) };
  w.opt = () => ({ stockage: w.stockage, adminMotDePasse: w.adminMotDePasse, reseau: w.reseau, maintenant: () => w.t, commercial: COMMERCIAL,
    lireFichier: async (c) => (c === "data/distribution/abonnes.json" ? Buffer.from('{"paris":["secret"]}') : Buffer.from("contenu ".repeat(400) + c)), fichiers: ["index.html", "systeme.html", "a.js", "data/x/*.json"] });
  w.jar = {};
  w.appel = async (methode, chemin, corps, { origine = O, type = "application/json", jar = w.jar, entetes = {} } = {}) => {
    const r = await api(new Request(O + "/api" + chemin, { method: methode, body: corps === undefined ? undefined : JSON.stringify(corps), headers: { ...(methode === "POST" ? { origin: origine, "content-type": type } : {}), cookie: Object.entries(jar).map(([k, v]) => k + "=" + v).join("; "), ...entetes } }), w.opt());
    const c = r.headers.get("set-cookie"); if (c) { const [k, v] = c.split(";")[0].split("="); if (v) jar[k] = v; else delete jar[k]; }
    return { s: r.status, c: await r.json(), cookie: c, h: r.headers };
  };
  return w;
}
const T = "6 99 12 34 56", M = "ballon-rond-7";
const AUTRE = "autre-chose-9";   // valeur inventée pour les essais
const inscrit = async (w) => { assert.equal((await w.appel("POST", "/inscription", { telephone: T, mot_de_passe: M })).s, 200); return w; };

test("numéros de téléphone", () => {
  for (const x of ["699123456", "6 99 12 34 56", "+237 699 12 34 56", "00237699123456", "237699123456"]) assert.equal(telephone(x), "+237699123456");
  for (const x of ["", "123", "799123456", "+0123456789", "abc", null]) assert.throws(() => telephone(x));
});
test("inscription, cookie protégé, session, déconnexion", async () => {
  const w = monde(), r = await w.appel("POST", "/inscription", { telephone: T, mot_de_passe: M });
  assert.equal(r.s, 200); assert.match(r.cookie, /HttpOnly; Secure; SameSite=Lax/);
  assert.equal((await w.appel("GET", "/moi")).c.compte.telephone, "+237699123456");
  assert.ok(!JSON.stringify([...w.m]).includes(M), "le mot de passe n'est jamais stocké en clair");
  assert.ok(![...w.m.keys()].some((k) => k.includes("699123456")));
  await w.appel("POST", "/deconnexion", {}); assert.equal((await w.appel("GET", "/moi")).c.compte, null);
});
test("doublon, mots de passe faibles", async () => {
  const w = await inscrit(monde());
  assert.equal((await w.appel("POST", "/inscription", { telephone: "+237699123456", mot_de_passe: AUTRE })).s, 409);
  for (const m of ["court", "aaaaaaaa", "12345678", "677000000", 5]) assert.equal((await w.appel("POST", "/inscription", { telephone: "677000000", mot_de_passe: m })).s, 400);
});
test("connexion : même réponse pour un compte inconnu, blocage puis reprise", async () => {
  const w = await inscrit(monde());
  const a = await w.appel("POST", "/connexion", { telephone: T, mot_de_passe: "faux" }), b = await w.appel("POST", "/connexion", { telephone: "677000000", mot_de_passe: "faux" });
  assert.deepEqual([a.s, a.c], [b.s, b.c]); assert.equal(a.s, 401);
  for (let i = 0; i < 7; i++) await w.appel("POST", "/connexion", { telephone: T, mot_de_passe: "faux" });
  assert.equal((await w.appel("POST", "/connexion", { telephone: T, mot_de_passe: M })).s, 429);
  w.t += 16 * 60e3; assert.equal((await w.appel("POST", "/connexion", { telephone: T, mot_de_passe: M })).s, 200);
});
test("jeton falsifié, expiré, ou d'un autre rôle refusé", async () => {
  const w = await inscrit(monde()), bon = w.jar.af_session, [c, s] = bon.split(".");
  const faux = Buffer.from(JSON.stringify({ ...JSON.parse(Buffer.from(c, "base64url")), exp: 9e15 })).toString("base64url");
  for (const j of [faux + "." + s, c + ".", "x", bon + ".x"]) assert.equal((await w.appel("GET", "/moi", undefined, { jar: { af_session: j } })).c.compte, null);
  assert.equal((await w.appel("GET", "/admin/clients", undefined, { jar: { af_admin: bon } })).s, 401);
  w.t += 31 * 86400e3; assert.equal((await w.appel("GET", "/moi")).c.compte, null);
});
test("origine étrangère, mauvais format, demande trop longue", async () => {
  const w = monde(), c = { telephone: T, mot_de_passe: M };
  assert.equal((await w.appel("POST", "/inscription", c, { origine: "https://pirate.test" })).s, 403);
  assert.equal((await w.appel("POST", "/inscription", c, { type: "text/plain" })).s, 415);
  assert.equal((await w.appel("POST", "/inscription", { ...c, x: "a".repeat(5000) })).s, 413);
  assert.equal((await w.appel("POST", "/inscription", [1])).s, 400);
});
test("pronostics réservés : visiteur, client, abonné, abonnement fini", async () => {
  const w = monde(); assert.equal((await w.appel("GET", "/pronostics")).s, 401);
  await inscrit(w); const refus = await w.appel("GET", "/pronostics"); assert.equal(refus.s, 402); assert.ok(!JSON.stringify(refus.c).includes("secret"));
  await w.appel("POST", "/admin/connexion", { mot_de_passe: ADMIN });
  const adm = { af_admin: w.jar.af_admin }; delete w.jar.af_admin;
  const r = await w.appel("POST", "/admin/abonnement", { telephone: T, jours: 30 }, { jar: adm }); assert.equal(r.c.compte.abonne, true);
  const ok = await w.appel("GET", "/pronostics"); assert.equal(ok.s, 200); assert.deepEqual(ok.c.paris, ["secret"]); assert.match(ok.h.get("cache-control"), /no-store/);
  await w.appel("POST", "/admin/abonnement", { telephone: T, jours: 30 }, { jar: adm }); w.t += 45 * 86400e3;
  await w.appel("POST", "/connexion", { telephone: T, mot_de_passe: M }); assert.equal((await w.appel("GET", "/pronostics")).s, 200);
  w.t += 16 * 86400e3; assert.equal((await w.appel("GET", "/pronostics")).s, 402);
});
test("un client ne peut pas s'abonner tout seul", async () => {
  const w = await inscrit(monde());
  assert.equal((await w.appel("POST", "/admin/abonnement", { telephone: T, jours: 30 })).s, 401);
  assert.equal((await w.appel("POST", "/admin/reinitialiser", { telephone: T })).s, 401);
  await w.appel("POST", "/connexion", { telephone: T, mot_de_passe: M, abonne_jusqu_au: 9e15 }); assert.equal((await w.appel("GET", "/moi")).c.compte.abonne, false);
  const d = await w.appel("POST", "/demande", { offre: "1 mois", moyen: "MTN Mobile Money", reference: "MP2612.30", jours: 366 });
  assert.equal(d.c.compte.demande.jours, 30); assert.equal(d.c.compte.abonne, false);
  assert.equal((await w.appel("POST", "/demande", { offre: "inventée", moyen: "MTN Mobile Money", reference: "MP2612.30" })).s, 400);
});
test("administrateur : fermé sans mot de passe solide, et changer le mot de passe ferme les sessions", async () => {
  for (const a of ["", "court"]) assert.equal((await monde({ adminMotDePasse: a }).appel("POST", "/admin/connexion", { mot_de_passe: a })).s, 503);
  const w = monde(); assert.equal((await w.appel("POST", "/admin/connexion", { mot_de_passe: "faux" })).s, 401);
  await w.appel("POST", "/admin/connexion", { mot_de_passe: ADMIN }); assert.equal((await w.appel("GET", "/admin/clients")).s, 200);
  w.adminMotDePasse = ADMIN + AUTRE; assert.equal((await w.appel("GET", "/admin/clients")).s, 401);
});
test("mot de passe changé ou remis à zéro : les autres appareils sont déconnectés", async () => {
  const w = await inscrit(monde()), ancien = { ...w.jar };
  assert.equal((await w.appel("POST", "/mot-de-passe", { ancien: "faux", nouveau: "encore-mieux-8" })).s, 401);
  assert.equal((await w.appel("POST", "/mot-de-passe", { ancien: M, nouveau: "encore-mieux-8" })).s, 200);
  assert.equal((await w.appel("GET", "/moi", undefined, { jar: ancien })).c.compte, null); assert.ok((await w.appel("GET", "/moi")).c.compte);
  const adm = {}; await w.appel("POST", "/admin/connexion", { mot_de_passe: ADMIN }, { jar: adm });
  const { code } = (await w.appel("POST", "/admin/reinitialiser", { telephone: T }, { jar: adm })).c; assert.equal((await w.appel("GET", "/moi")).c.compte, null);
  assert.equal((await w.appel("POST", "/connexion", { telephone: T, mot_de_passe: code })).c.compte.provisoire, true);
});
test("suppression du compte", async () => {
  const w = await inscrit(monde()); assert.equal((await w.appel("POST", "/suppression", { mot_de_passe: "faux" })).s, 401);
  assert.equal((await w.appel("POST", "/suppression", { mot_de_passe: M })).s, 200); assert.ok(![...w.m.keys()].some((k) => k.startsWith("compte/")));
});
const visite = (w) => async (c, h = {}, acces = "abonnes") => atelier(new Request(O + c, { headers: { cookie: Object.entries(w.jar).map(([k, v]) => k + "=" + v).join("; "), ...h } }), { ...w.opt(), commercial: { ...COMMERCIAL, acces } });
const HTML = { accept: "text/html" };
test("moteurs en accès abonnés : fermés au visiteur et au client sans abonnement, liste stricte", async () => {
  const w = await inscrit(monde()), aller = visite(w);
  assert.equal((await aller("/atelier/a.js")).status, 401); assert.equal((await aller("/atelier/accueil.html", HTML)).headers.get("location"), "/#compte");
  const adm = {}; await w.appel("POST", "/admin/connexion", { mot_de_passe: ADMIN }, { jar: adm }); await w.appel("POST", "/admin/abonnement", { telephone: T, jours: 3 }, { jar: adm });
  assert.equal((await aller("/atelier/a.js")).status, 200); assert.equal((await aller("/atelier/a.js")).headers.get("cache-control"), "private, no-store");
  assert.equal((await aller("/atelier/systeme.html", HTML)).headers.get("location"), "/admin.html");
  w.t += 4 * 864e5; assert.equal((await aller("/atelier/a.js")).status, 401);
  w.t -= 4 * 864e5; await w.appel("POST", "/admin/connexion", { mot_de_passe: ADMIN });
  const r = await aller("/atelier/accueil.html", { "accept-encoding": "gzip" }); assert.equal(r.status, 200); assert.match(gunzipSync(Buffer.from(await r.arrayBuffer())).toString(), /index\.html$/);
  assert.equal((await aller("/atelier/systeme.html")).status, 200); assert.equal((await aller("/atelier/data/x/2026-12-30.json")).status, 200);
  for (const c of ["package.json", "data/x/../../package.json", "..%2Fpackage.json", "data/x/a%2Fb.json", "data/x/..%2F..%2Fa.json", "%E0%A4%A", "netlify/lib/comptes.mjs"]) assert.equal((await aller("/atelier/" + c)).status, 404, c);
});
test("moteurs en accès ouvert : un compte suffit, visiteur refusé, contrôle technique toujours fermé", async () => {
  const w = monde(), aller = (c, h) => visite(w)(c, h, "ouvert");
  assert.equal((await aller("/atelier/a.js")).status, 401); assert.equal((await aller("/atelier/data/x/2026-12-30.json")).status, 401);
  assert.equal((await aller("/atelier/accueil.html", HTML)).headers.get("location"), "/#compte");
  await inscrit(w);
  const r = await aller("/atelier/a.js"); assert.equal(r.status, 200); assert.equal(r.headers.get("cache-control"), "private, no-store"); assert.equal(r.headers.get("netlify-cdn-cache-control"), null);
  assert.equal((await aller("/atelier/accueil.html", HTML)).status, 200);
  for (const c of ["systeme.html", "etat_systeme.json", "data/audit_status.json", "data/controles/x.json"]) assert.equal((await aller("/atelier/" + c)).status, 401, c);
  for (const c of ["package.json", "netlify/lib/comptes.mjs", "data/distribution/abonnes.json", "config/commercial.json"]) assert.equal((await aller("/atelier/" + c)).status, 404, c);
  assert.equal((await aller("/atelier/", HTML)).headers.get("location"), "/#moteurs"); assert.equal((await aller("/atelier/index.html", HTML)).headers.get("location"), "/"); assert.equal((await aller("/atelier/compte.html", HTML)).headers.get("location"), "/#compte");
  await w.appel("POST", "/deconnexion", {}); assert.equal((await aller("/atelier/a.js")).status, 401);
});
test("panne du stockage : message neutre", async () => {
  const w = monde(); w.stockage.lire = async () => { throw new Error("détail interne"); };
  const r = await w.appel("POST", "/connexion", { telephone: T, mot_de_passe: M }); assert.equal(r.s, 500); assert.ok(!JSON.stringify(r.c).includes("interne"));
});
test("état du service sans rien révéler", async () => {
  const w = monde(); assert.deepEqual((await w.appel("GET", "/etat")).c, { stockage: true, pronostics: true, administration: true });
  w.stockage.lire = async () => { throw new Error("panne"); }; assert.equal((await w.appel("GET", "/etat")).c.stockage, false);
});
test("tous les fichiers de l'atelier sont embarqués", async () => {
  const toml = await readFile(new URL("../../netlify.toml", import.meta.url), "utf8"), F = JSON.parse(await readFile(new URL("../atelier.json", import.meta.url), "utf8"));
  for (const f of F) assert.ok(toml.includes(`"${f}"`) || (!f.includes("/") && /\.(html|js|css)$/.test(f)), f);
});
