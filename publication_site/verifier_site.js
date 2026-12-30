// Non-régression de la publication limitée : charge chaque page sur DEUX sites servis en local
// (A = dépôt complet, comme aujourd'hui sur Netlify ; B = dossier limité construit par construire_site.py)
// et compare : requêtes locales et leur statut, erreurs de console, texte affiché. Bureau + mobile 414 px.
//
// Aucune requête externe n'est envoyée (Supabase, BetPawa, GitHub, fonctions Netlify : bloquées), pour
// qu'aucun clic ne déclenche quoi que ce soit hors de la machine. Les deux sites subissent le même blocage.
//
// Usage : node publication_site/verifier_site.js http://127.0.0.1:8001 http://127.0.0.1:8002 sortie_dir [pages...]
const { chromium } = require("playwright");
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");

const [, , SITE_A, SITE_B, SORTIE, ...PAGES_ARG] = process.argv;
const PAGES = PAGES_ARG.length ? PAGES_ARG : fs.readdirSync(".").filter((f) => f.endsWith(".html")).sort();
// Pages où un clic peut agir sur un compte, un paiement ou lancer le pipeline : chargées, jamais cliquées.
const SANS_CLIC = new Set(["abonnement.html", "compte.html", "inscription.html", "admin.html", "panier.html"]);
const VUES = [
  { nom: "bureau", viewport: { width: 1280, height: 900 } },
  { nom: "mobile414", viewport: { width: 414, height: 896 }, isMobile: true, hasTouch: true },
];

async function visite(browser, base, page, vue, dossierCaptures) {
  const ctx = await browser.newContext({ viewport: vue.viewport, isMobile: !!vue.isMobile, hasTouch: !!vue.hasTouch, deviceScaleFactor: 1 });
  const hote = new URL(base).host;
  const requetes = {};
  const erreurs = [];
  await ctx.route("**/*", (route) => {
    const u = new URL(route.request().url());
    if (u.host !== hote || u.pathname.startsWith("/.netlify/")) return route.abort();
    return route.continue();
  });
  const p = await ctx.newPage();
  p.on("response", (r) => {
    const u = new URL(r.url());
    if (u.host === hote) requetes[decodeURIComponent(u.pathname)] = r.status();
  });
  p.on("requestfailed", (r) => {
    const u = new URL(r.url());
    if (u.host === hote) requetes[decodeURIComponent(u.pathname)] = "echec";
  });
  p.on("console", (m) => { if (m.type() === "error") erreurs.push(m.text().replace(/127\.0\.0\.1:\d+/g, "HOTE").slice(0, 200)); });
  p.on("pageerror", (e) => erreurs.push("pageerror: " + String(e.message).slice(0, 200)));
  await p.goto(base + "/" + page, { waitUntil: "load", timeout: 60000 });
  await p.waitForLoadState("networkidle", { timeout: 30000 }).catch(() => {});
  await p.waitForTimeout(1500);
  let clics = 0;
  if (!SANS_CLIC.has(page)) {
    // onglets et navigation : boutons courts, jamais de soumission de formulaire ni de lien sortant
    const boutons = await p.$$("button:not([type=submit]), [role=tab], .onglet, .tab");
    for (const b of boutons.slice(0, 30)) {
      try {
        const txt = ((await b.innerText()) || "").trim();
        if (!txt || txt.length > 40 || !(await b.isVisible())) continue;
        await b.click({ timeout: 2000 });
        clics++;
        await p.waitForTimeout(300);
      } catch (e) { /* bouton masqué ou détaché : ignoré des deux côtés */ }
    }
    await p.waitForLoadState("networkidle", { timeout: 15000 }).catch(() => {});
  }
  // texte stabilisé : relu toutes les 500 ms jusqu'à deux lectures identiques (10 s au plus)
  let texte = "", precedent = null;
  for (let i = 0; i < 20 && texte !== precedent; i++) {
    precedent = texte;
    await p.waitForTimeout(500);
    texte = await p.evaluate(() => document.body ? document.body.innerText : "");
  }
  const nomCapture = `${page.replace(".html", "")}_${vue.nom}.png`;
  await p.screenshot({ path: path.join(dossierCaptures, nomCapture), fullPage: false });
  await ctx.close();
  return { texte, requetes, erreurs, clics, texte_sha256: crypto.createHash("sha256").update(texte).digest("hex"), texte_longueur: texte.length, capture: nomCapture };
}

(async () => {
  const browser = await chromium.launch();
  fs.mkdirSync(path.join(SORTIE, "A_complet"), { recursive: true });
  fs.mkdirSync(path.join(SORTIE, "B_limite"), { recursive: true });
  const resultats = [];
  let regressions = 0;
  for (const page of PAGES) {
    for (const vue of VUES) {
      const a = await visite(browser, SITE_A, page, vue, path.join(SORTIE, "A_complet"));
      const b = await visite(browser, SITE_B, page, vue, path.join(SORTIE, "B_limite"));
      const ok = (s) => s === 200 || s === 304;
      const perdus = Object.keys(a.requetes).filter((k) => ok(a.requetes[k]) && !ok(b.requetes[k]));
      const nouvellesErreurs = b.erreurs.filter((e) => !a.erreurs.includes(e));
      const r = {
        page, vue: vue.nom, clics_A: a.clics, clics_B: b.clics,
        requetes_locales_A: Object.keys(a.requetes).length, requetes_locales_B: Object.keys(b.requetes).length,
        fichiers_charges: Object.keys(a.requetes).filter((k) => ok(a.requetes[k])).sort(),
        ressources_perdues: perdus, erreurs_A: a.erreurs.length, erreurs_B: b.erreurs.length,
        nouvelles_erreurs_B: nouvellesErreurs, texte_identique: a.texte_sha256 === b.texte_sha256,
        texte_longueur_A: a.texte_longueur, texte_longueur_B: b.texte_longueur,
      };
      if (!r.texte_identique) {
        // lignes qui diffèrent, pour expliquer l'écart (horloge, ordre de chargement…) au lieu de le supposer
        const la = a.texte.split("\n"), lb = b.texte.split("\n");
        r.lignes_differentes = [];
        for (let i = 0; i < Math.max(la.length, lb.length) && r.lignes_differentes.length < 10; i++)
          if (la[i] !== lb[i]) r.lignes_differentes.push({ ligne: i, A: (la[i] || "").slice(0, 160), B: (lb[i] || "").slice(0, 160) });
      }
      // Même lignes dans un autre ordre = blocs affichés dans l'ordre d'arrivée des réponses (systeme.js lance trois
      // fetch en parallèle) : comportement existant, identique en production, pas une perte de contenu.
      r.texte_meme_contenu_autre_ordre = !r.texte_identique &&
        a.texte.split("\n").sort().join("\n") === b.texte.split("\n").sort().join("\n");
      const texteOk = r.texte_identique || r.texte_meme_contenu_autre_ordre;
      if (perdus.length || nouvellesErreurs.length || !texteOk) regressions++;
      resultats.push(r);
      console.log(`${(r.texte_identique || r.texte_meme_contenu_autre_ordre) && !perdus.length && !nouvellesErreurs.length ? "OK " : "DIF"} ${page.padEnd(28)} ${vue.nom.padEnd(9)} req ${r.requetes_locales_A}/${r.requetes_locales_B} clics ${a.clics}/${b.clics} perdues ${perdus.length} erreurs+ ${nouvellesErreurs.length} texte ${r.texte_identique ? "=" : r.texte_meme_contenu_autre_ordre ? "= (ordre)" : "≠"}`);
    }
  }
  await browser.close();
  fs.writeFileSync(path.join(SORTIE, "comparaison.json"), JSON.stringify({ site_A: "dépôt complet", site_B: "publication limitée", regressions, resultats }, null, 1));
  console.log(`\nRégressions : ${regressions} sur ${resultats.length} visites.`);
  process.exit(regressions ? 1 : 0);
})();
