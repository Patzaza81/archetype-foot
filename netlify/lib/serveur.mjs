// Routes HTTP des comptes et de l'atelier. Reçoit une Request standard, rend une Response standard.
import { gzipSync } from "node:zlib";
import { Comptes, DUREE, Refus } from "./comptes.mjs";

const COMMUNS = { "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff", "Referrer-Policy": "same-origin", Vary: "Cookie" };
const TYPES = { html: "text/html; charset=utf-8", js: "text/javascript; charset=utf-8", css: "text/css; charset=utf-8", json: "application/json; charset=utf-8" };
const json = (corps, statut = 200, entetes = {}) => new Response(JSON.stringify(corps), { status: statut, headers: { ...COMMUNS, "Content-Type": TYPES.json, ...entetes } });
const cookie = (nom, valeur, duree, chemin = "/") => `${nom}=${valeur}; Path=${chemin}; Max-Age=${Math.floor(duree / 1000)}; HttpOnly; Secure; SameSite=Lax`;
function cookies(req) { return Object.fromEntries((req.headers.get("cookie") || "").split(/;\s*/).filter(Boolean).map((c) => { const i = c.indexOf("="); return [c.slice(0, i), c.slice(i + 1)]; })); }

async function corps(req) {
  // Une autre page ne peut pas agir au nom du visiteur : même origine exigée, en plus du cookie SameSite.
  if (req.headers.get("origin") !== new URL(req.url).origin) throw new Refus(403, "Origine refusée.");
  if (!/^application\/json\b/.test(req.headers.get("content-type") || "")) throw new Refus(415, "Format refusé.");
  const t = await req.text(); if (t.length > 4096) throw new Refus(413, "Demande trop longue.");
  try { const o = JSON.parse(t); if (o && typeof o === "object" && !Array.isArray(o)) return o; } catch { /* refusé ci-dessous */ }
  throw new Refus(400, "Demande illisible.");
}

/** options : { stockage, adminMotDePasse, reseau, lireFichier(chemin) -> Buffer, commercial, maintenant } */
export async function api(req, options) {
  const C = new Comptes(options.stockage, options), jar = cookies(req), route = req.method + " " + new URL(req.url).pathname.replace(/^\/api/, "").replace(/\/$/, "");
  const entrer = (r) => json({ compte: r.compte }, 200, { "Set-Cookie": cookie("af_session", r.jeton, DUREE.client) });
  const admin = async () => { if (!(await C.estAdmin(jar.af_admin))) throw new Refus(401, "Réservé à l'administrateur."); };
  try {
    switch (route) {
      case "GET /moi": { const c = await C.session(jar.af_session); return json({ compte: c ? C.vue(c) : null }); }
      case "GET /etat": {                                    // contrôle après une mise en ligne : aucune valeur, seulement ce qui répond
        const essai = async (f) => { try { return !!(await f()); } catch (e) { console.error("etat", e?.message); return false; } };
        return json({ stockage: await essai(() => C.secret()), pronostics: await essai(() => options.lireFichier("data/distribution/abonnes.json")), administration: C.adminPret() });
      }
      case "POST /inscription": return entrer(await C.inscrire(await corps(req), options.reseau));
      case "POST /connexion": return entrer(await C.connecter(await corps(req), options.reseau));
      case "POST /deconnexion": await corps(req); return json({ ok: true }, 200, { "Set-Cookie": cookie("af_session", "", 0) });
      case "POST /mot-de-passe": return entrer(await C.changerMotDePasse(jar.af_session, await corps(req)));
      case "POST /suppression": await C.supprimer(jar.af_session, await corps(req)); return json({ ok: true }, 200, { "Set-Cookie": cookie("af_session", "", 0) });
      case "POST /demande": return json({ compte: await C.demander(jar.af_session, await corps(req), options.commercial) });
      case "GET /pronostics": {
        if (!(await C.estAdmin(jar.af_admin))) { const c = await C.exiger(jar.af_session); if (!C.vue(c).abonne) throw new Refus(402, "Abonnement nécessaire."); }
        return new Response(await options.lireFichier("data/distribution/abonnes.json"), { headers: { ...COMMUNS, "Content-Type": TYPES.json } });
      }
      case "POST /admin/connexion": return json({ ok: true }, 200, { "Set-Cookie": cookie("af_admin", await C.connecterAdmin(await corps(req), options.reseau), DUREE.admin) });
      case "POST /admin/deconnexion": await corps(req); return json({ ok: true }, 200, { "Set-Cookie": cookie("af_admin", "", 0) });
      case "GET /admin/clients": await admin(); return json({ clients: await C.clients() });
      case "POST /admin/abonnement": await admin(); return json({ compte: await C.abonner(await corps(req)) });
      case "POST /admin/reinitialiser": await admin(); return json({ code: await C.reinitialiser(await corps(req)) });
      default: throw new Refus(404, "Adresse inconnue.");
    }
  } catch (e) {
    if (e instanceof Refus) return json({ erreur: e.message }, e.statut);
    console.error("api", route, e?.message); return json({ erreur: "Le service ne répond pas. Réessayez dans un instant." }, 500);
  }
}

// Contrôle technique du système : administrateur seulement, quel que soit l'accès.
const TECHNIQUE = /^(systeme\.(html|js)|etat_systeme\.json|controle_saisons\.json|data\/(audit_status|audit_telemetry)\.json|data\/controles\/.*)$/;

/** Pages d'origine des moteurs (Patrick, 30/12/2026 : consultables au choix). Même accès que les pronostics : `commercial.acces` « ouvert » = tout le
 *  monde, sinon abonnés et administrateur. `fichiers` = liste de ce qui peut être servi (une étoile = un nom de fichier simple). */
export async function atelier(req, options) {
  const C = new Comptes(options.stockage, options), url = new URL(req.url), jar = cookies(req), aller = (l) => new Response(null, { status: 302, headers: { ...COMMUNS, Location: l } });
  if (req.method !== "GET" && req.method !== "HEAD") return new Response("Méthode refusée", { status: 405, headers: COMMUNS });
  let chemin; try { chemin = decodeURIComponent(url.pathname.slice("/atelier/".length)); } catch { return new Response("Introuvable", { status: 404, headers: COMMUNS }); }
  // dans les pages d'origine, « Accueil » ramène au nouveau site ; l'ancien accueil (Ticket Accord) reste sur accueil.html
  if (!chemin || chemin === "index.html") return aller(chemin ? "/" : "/#moteurs");
  if (/^(compte|inscription|abonnement)\.html$/.test(chemin)) return aller("/#compte");
  const technique = TECHNIQUE.test(chemin), ouvert = !technique && options.commercial?.acces === "ouvert";
  if (!ouvert) {
    let ok = false;
    try { ok = await C.estAdmin(jar.af_admin); if (!ok && !technique) { const c = await C.session(jar.af_session); ok = !!c && C.vue(c).abonne; } } catch (e) { console.error("atelier", e?.message); }
    if (!ok) return /text\/html/.test(req.headers.get("accept") || "") ? aller(technique ? "/admin.html" : "/#compte") : new Response("Accès réservé", { status: 401, headers: COMMUNS });
  }
  if (chemin === "accueil.html") chemin = "index.html";
  const permis = options.fichiers.some((f) => f === chemin || (f.includes("*") && f.split("*").length === 2 && chemin.startsWith(f.split("*")[0]) && chemin.endsWith(f.split("*")[1]) && /^[\w-]+$/.test(chemin.slice(f.split("*")[0].length, -f.split("*")[1].length))));
  if (!permis) return new Response("Introuvable", { status: 404, headers: COMMUNS });
  const entetes = { ...COMMUNS, "Content-Type": TYPES[chemin.split(".").pop()] };
  // ouvert à tous : la réponse est la même pour chacun, Netlify peut la garder cinq minutes
  if (ouvert) Object.assign(entetes, { "Cache-Control": "no-cache", "Netlify-CDN-Cache-Control": "public, max-age=300", Vary: "Accept-Encoding" });
  let contenu = await options.lireFichier(chemin);
  if (contenu.length > 1024 && /\bgzip\b/.test(req.headers.get("accept-encoding") || "")) { contenu = gzipSync(contenu, { level: 6 }); entetes["Content-Encoding"] = "gzip"; }
  return new Response(contenu, { headers: entetes });
}
