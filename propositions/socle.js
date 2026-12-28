/* Socle commun des 3 propositions : navigation, thème, textes. Aucune mise en forme ici, chaque proposition a la sienne. */
"use strict";
const D = window.D;
const e = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const fr = (n, d = 2) => Number(n).toFixed(d).replace(".", ",");
const mille = (n) => String(n).replace(/\B(?=(\d{3})+(?!\d))/g, "\u202f");
const jourLong = (j) => new Date(j + "T12:00:00").toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "long" });
const jourCourt = (j) => new Date(j + "T12:00:00").toLocaleDateString("fr-FR", { weekday: "short", day: "numeric" });
const maj = (s) => s[0].toUpperCase() + s.slice(1);
const rang = (n) => n + (n === 1 ? "er" : "e");
const issue = (f) => (f[0] > f[1] ? "V" : f[0] < f[1] ? "D" : "N");
const mot = { V: "victoire", N: "nul", D: "défaite" };
const drapeau = (c) => { try { const d = window.drapeauCompetition && window.drapeauCompetition(c); return d && d.symbole ? d.symbole : ""; } catch (x) { return ""; } };
const ligue = (c) => c.split(" : ").pop();
const pays = (c) => c.split(" : ")[0];
const parHeure = () => [...D.matchs].sort((a, b) => a.ko.localeCompare(b.ko) || a.rang - b.rang);
const raison = (m) => m.rd
  ? `Passé ${m.rd[0]} fois sur ${m.rd[1]} chez ${m.d}, et ${m.re[0]} fois sur ${m.re[1]} quand ${m.e} se déplace.`
  : `${m.d} marque ${fr(m.bd[0], 1)} but par match, ${m.e} en encaisse ${fr(m.be[1], 1)}.`;
const taux = D.bilan.g / D.bilan.n * 100;
const ICO = {
  accueil: '<path d="M4 11.2 12 4l8 7.2V20h-5.4v-5.4H9.4V20H4z"/>', verdict: '<circle cx="12" cy="12" r="8.2"/><path d="m8.4 12.2 2.5 2.5 4.8-5.2"/>',
  tickets: '<path d="M4 7h16v3.4a1.8 1.8 0 0 0 0 3.4V17H4v-3.2a1.8 1.8 0 0 0 0-3.4z"/><path d="M14 7.4v9.4" stroke-dasharray="1.8 2"/>',
  journal: '<path d="M5 19V11M12 19V5M19 19v-6"/>', moteurs: '<path d="M5 7h14M5 12h14M5 17h14"/>',
};
const ico = (n) => `<svg viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICO[n]}</svg>`;
const NOMS = { accueil: "Accueil", verdict: "Verdict", tickets: "Tickets", journal: "Journal", moteurs: "Moteurs" };
const PAGES = [["selector", "Selector"], ["pronostics_elites", "Élites"], ["pronostics_sigma", "Sigma"], ["pronostics_pat", "Pat sélection"], ["pronostics_trident", "Trident"], ["pronostics_moteurs", "Pronostics des moteurs"],
  ["pronostics_scenarios", "Scénarios"], ["pronostics_gemini", "Gemini pronostics"], ["pronostics_verif", "Analyse Verdict"], ["pronostics_selections", "Équipe nationale"], ["pronostics_v3", "V3"], ["pronostics_europe", "Europe"],
  ["corners_cartons", "Corners et cartons"], ["systeme", "Système"], ["compte", "Mon compte"]];

/* Grands titres : chaque [data-ajuste] remplit la largeur disponible, sans dépasser data-max. */
function ajuster() {
  document.querySelectorAll("[data-ajuste]").forEach((x) => {
    x.style.fontSize = "100px"; const l = x.scrollWidth, p = x.parentElement, s = getComputedStyle(p), dispo = p.clientWidth - parseFloat(s.paddingLeft) - parseFloat(s.paddingRight);
    x.style.fontSize = Math.min(+x.dataset.ajuste, Math.floor(100 * dispo / l)) + "px";
  });
}

function demarrer(vues, apres) {
  const cle = "proposition_nuit_" + document.body.dataset.prop, vue = document.getElementById("vue"), nav = document.getElementById("nav"), feuille = document.getElementById("feuille");
  let nuit = document.body.dataset.defaut === "nuit";
  try { const v = localStorage.getItem(cle); if (v) nuit = v === "1"; } catch (x) { /* stockage indisponible */ }
  const theme = () => { document.body.classList.toggle("nuit", nuit); document.querySelectorAll("[data-theme]").forEach((b) => { b.textContent = nuit ? "☀" : "☾"; b.setAttribute("aria-label", nuit ? "Passer en mode clair" : "Passer en mode nuit"); }); };
  nav.innerHTML = Object.keys(NOMS).map((k) => k === "moteurs" ? `<button type="button" data-feuille aria-haspopup="dialog">${ico(k)}<span>${NOMS[k]}</span></button>` : `<a href="#${k}" data-e="${k}">${ico(k)}<span>${NOMS[k]}</span></a>`).join("");
  feuille.innerHTML = `<div class="f-tete"><h2>Tous les moteurs</h2><button type="button" data-fermer aria-label="Fermer">✕</button></div><div class="f-liste">${PAGES.map(([p, n]) => `<a href="../${p}.html">${n}</a>`).join("")}</div>`;
  function montrer() {
    const k = vues[location.hash.slice(1)] ? location.hash.slice(1) : "accueil";
    document.body.dataset.ecran = k; vue.innerHTML = vues[k](); window.scrollTo(0, 0);
    nav.querySelectorAll("a").forEach((a) => a.dataset.e === k ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current"));
    theme(); ajuster(); if (apres) apres(k, vue);
  }
  document.addEventListener("click", (ev) => {
    if (ev.target.closest("[data-theme]")) { nuit = !nuit; try { localStorage.setItem(cle, nuit ? "1" : "0"); } catch (x) { /* ignoré */ } theme(); }
    else if (ev.target.closest("[data-feuille]")) feuille.showModal();
    else if (ev.target.closest("[data-fermer]") || ev.target === feuille) feuille.close();
  });
  window.addEventListener("hashchange", montrer); window.addEventListener("resize", ajuster);
  montrer(); if (document.fonts) document.fonts.ready.then(ajuster);
}
