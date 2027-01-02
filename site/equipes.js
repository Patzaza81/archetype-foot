/* Équipes sur la carte : affichage d'origine d'Analyse Verdict (archetype_verif.js) et du classement (af-classement.js), recopié tel quel
   (Patrick, 30/12/2026 : « utilise exactement l'ancienne présentation »). Présentation seule, aucun calcul de pronostic. */
(function () {
"use strict";
const e = (x) => String(x == null ? "" : x).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const num = (x) => (x != null && Number.isFinite(Number(x)) ? Number(x) : null);
const fr = (x, d) => (num(x) == null ? "—" : Number(x).toFixed(d == null ? 2 : d).replace(".", ","));
function jourCourt(iso) {
  const d = new Date(`${iso}T12:00:00`); if (Number.isNaN(d.getTime())) return e(iso || "");
  const annee = Date.now() - d.getTime() > 300 * 864e5 ? { year: "2-digit" } : {};      // confrontations d'une autre saison : l'année est écrite
  return e(d.toLocaleDateString("fr-FR", { day: "numeric", month: "short", ...annee }).replace(/\./g, ""));
}
function tableau(m) {
  const q = m.equipes || {}, d = q.dom || {}, x = q.ext || {}, c = q.championnat || {};
  const estime = m.xg_source === "estimé", ap = (q, v) => (v == null ? "—" : (q.xg_est ? "≈ " : "") + fr(v));
  const xgChamp = c.xg != null ? (c.xg_est ? "≈ " : "") + fr(c.xg) : "—";
  const signe = (q) => (q.ecart_xg == null ? "—" : (q.xg_est ? "≈ " : "") + (q.ecart_xg >= 0 ? "+" : "−") + fr(Math.abs(q.ecart_xg)));
  let h = `<div class="om-bloc"><div class="om-bloc-titre">Les deux équipes (saison entière, ${e(d.n ?? "—")} et ${e(x.n ?? "—")} matchs)</div><table class="om-table"><tr><th></th><th>${e(m.domicile)}</th><th>${e(m.exterieur)}</th><th>Moyenne du championnat</th></tr>` +
    `<tr><td>xG créés par match</td><td>${ap(d, d.xg_cree)}</td><td>${ap(x, x.xg_cree)}</td><td>${xgChamp}</td></tr>` +
    `<tr><td>xG concédés par match</td><td>${ap(d, d.xg_concede)}</td><td>${ap(x, x.xg_concede)}</td><td>—</td></tr>` +
    `<tr><td>Buts marqués par match</td><td>${fr(d.buts_marques, 1)}</td><td>${fr(x.buts_marques, 1)}</td><td>${fr(c.buts, 1)}</td></tr>` +
    `<tr><td>Buts encaissés par match</td><td>${fr(d.buts_encaisses, 1)}</td><td>${fr(x.buts_encaisses, 1)}</td><td>${fr(c.buts, 1)}</td></tr>` +
    `<tr><td>Écart xG (créés − concédés)</td><td><b>${signe(d)}</b></td><td><b>${signe(x)}</b></td><td></td></tr></table>`;
  if (m.buts_attendus) h += `<div class="om-info">${estime ? "xG estimé avec les buts de la saison (Matchendirect), formule apprise sur Football-Data" : "Buts attendus d'après le xG de la saison"}, avantage du terrain compris : <b>${fr(m.buts_attendus[0], 1)} – ${fr(m.buts_attendus[1], 1)}</b>.</div>`;
  else h += `<div class="om-info">xG indisponible : trop peu de matchs pour l'estimer.</div>`;
  if (estime || d.xg_est || x.xg_est) h += `<div class="om-info">≈ = xG estimé (le xG manque) : formule apprise sur les équipes Football-Data, appliquée aux buts de la saison.</div>`;
  return h + `</div>`;
}
const ONGLETS = [["dom", "À domicile"], ["ext", "À l'extérieur"], ["h2h", "H2H"]];
function derniers(m) {
  const d = m.derniers_matchs || {}, L = (k) => (Array.isArray(d[k]) ? d[k] : []);
  if (!["dom", "ext", "dom_ext", "ext_dom", "h2h"].some((k) => L(k).length)) return "";
  const lignes = (l) => l.map((x) => {
    const a = Number(x.marques), b = Number(x.encaisses), lettre = a > b ? "V" : a < b ? "D" : "N", cls = a > b ? "om-v" : a < b ? "om-d" : "om-n";
    const score = x.dom ? `<b>${a}</b> – ${b}` : `${b} – <b>${a}</b>`;
    return `<li class="om-dm" data-date="${e(x.date)}"><span class="om-dm-date">${jourCourt(x.date)}</span><span class="om-dm-adv">${e(x.adv || "Adversaire inconnu")}</span><span class="om-dm-score">${score}</span><span class="om-dm-res ${cls}">${lettre}</span></li>`;
  }).join("");
  const panneau = (l, vide) => {
    const moy = (k) => (l.length ? l.reduce((s, x) => s + Number(x[k] || 0), 0) / l.length : NaN);
    return l.length ? `<div class="om-dm-puces"><span>Marque <b>${fr(moy("marques"), 1)}</b></span><span>Encaisse <b>${fr(moy("encaisses"), 1)}</b></span><span>${l.length} match${l.length > 1 ? "s" : ""}</span></div><ul class="om-dm-liste">${lignes(l)}</ul>` : `<p class="om-vide">${vide}</p>`;
  };
  const eq = (nom, defaut, ens) => `<div class="om-dm-eq"><div class="om-dm-tete"><span class="om-dm-nom">${e(nom)}</span></div>` +
    `<div class="om-onglets" role="tablist">${ONGLETS.map(([k, t]) => `<button type="button" class="om-onglet${k === defaut ? " om-onglet-actif" : ""}" role="tab" aria-selected="${k === defaut}" data-onglet="${k}">${t}</button>`).join("")}</div>` +
    ONGLETS.map(([k]) => `<div class="om-dm-panneau" data-panneau="${k}"${k === defaut ? "" : " hidden"}>${panneau(ens[k], k === "h2h" ? "Aucune confrontation trouvée dans les données." : "Matchs indisponibles.")}</div>`).join("") + `</div>`;
  const li = (liste, dom) => liste.map((x) => ({ date: x.date, adv: x.adversaire, marques: x.marques, encaisses: x.encaisses, dom }));
  const h2h = L("h2h");
  const ensDom = { dom: li(L("dom"), true), ext: li(L("dom_ext"), false), h2h: h2h.map((x) => ({ date: x.date, adv: m.exterieur, marques: x.marques, encaisses: x.encaisses, dom: x.domicile })) };
  const ensExt = { dom: li(L("ext_dom"), true), ext: li(L("ext"), false), h2h: h2h.map((x) => ({ date: x.date, adv: m.domicile, marques: x.encaisses, encaisses: x.marques, dom: !x.domicile })) };
  return `<div class="om-bloc"><div class="om-bloc-titre">Derniers matchs</div><div class="om-dm-grille">${eq(m.domicile, "dom", ensDom)}${eq(m.exterieur, "ext", ensExt)}</div></div>`;
}
const MOIS = { January: "janvier", February: "février", March: "mars", April: "avril", May: "mai", June: "juin", July: "juillet", August: "août", September: "septembre", October: "octobre", November: "novembre", December: "décembre" };
function retourFr(t) {          // texte de FotMob traduit quand sa forme est connue, sinon laissé tel quel
  if (!t) return "";
  const m = String(t).match(/^(Early|Mid|Late)\s+(\w+)\s+(\d{4})$/);
  if (m && MOIS[m[2]]) return `${{ Early: "début", Mid: "mi-", Late: "fin" }[m[1]]}${m[1] === "Mid" ? "" : " "}${MOIS[m[2]]} ${m[3]}`;
  const fixes = { "Back in training": "de retour à l'entraînement", "Doubtful": "incertain", "Unknown": "inconnu", "Few weeks": "quelques semaines", "Few days": "quelques jours" };
  return fixes[t] || t;
}
const TYPE_ABSENT = { injury: "Blessé", suspension: "Suspendu", international_duty: "En sélection" };
const TYPE_COMPO = { predicted: "Composition probable", lastStarting11: "Dernier onze aligné (pas une prévision)", standard: "Composition officielle" };
function resumeRens(m) {       // une ligne sur la carte repliée
  const r = m.fotmob; if (!r || !r.equipes) return "";
  const n = (c) => ((r.equipes[c] || {}).absents || []).length;
  return `<div class="om-info om-rens-resume">Absents (FotMob) : ${e(m.domicile)} <b>${n("domicile")}</b> · ${e(m.exterieur)} <b>${n("exterieur")}</b>${r.type_composition === "predicted" ? " · composition probable publiée" : ""}</div>`;
}
function blocRens(m) {
  const r = m.fotmob; if (!r || !r.equipes) return "";
  const eq = (c, nom) => {
    const t = r.equipes[c] || {}, A = t.absents || [], tit = t.titulaires || [];
    const abs = A.length ? `<ul class="om-rens-liste">${A.map((a) => `<li><span class="om-rens-joueur">${e(a.joueur)}</span><span class="om-rens-type">${e(TYPE_ABSENT[a.type] || a.type || "Absent")}</span>${a.retour_prevu ? `<span class="om-rens-retour">retour : ${e(retourFr(a.retour_prevu))}</span>` : ""}</li>`).join("")}</ul>` : `<p class="om-vide">Aucun absent publié par FotMob (ce n'est pas la preuve d'un effectif complet).</p>`;
    const compo = tit.length ? `<div class="om-rens-compo"><b>${e(TYPE_COMPO[r.type_composition] || "Composition")}</b>${t.formation ? ` (${e(t.formation)})` : ""} : ${tit.map(e).join(" · ")}</div>` : `<div class="om-rens-compo">Composition non publiée.</div>`;
    return `<div class="om-dm-eq"><div class="om-dm-tete"><span class="om-dm-nom">${e(nom)}</span></div>${abs}${compo}</div>`;
  };
  const lu = r.consulte_le ? new Date(r.consulte_le) : null;
  const quand = lu && !Number.isNaN(lu.getTime()) ? lu.toLocaleString("fr-FR", { timeZone: "Africa/Douala", dateStyle: "medium", timeStyle: "short" }) : "";
  return `<div class="om-bloc om-rens"><div class="om-bloc-titre">Absents et composition (FotMob)</div><div class="om-dm-grille">${eq("domicile", m.domicile)}${eq("exterieur", m.exterieur)}</div>` +
    `<p class="om-rens-source">Lu ${quand ? `le ${e(quand)} (heure du Cameroun), ` : ""}avant le coup d'envoi · <a href="https://www.fotmob.com${e(String(r.lien || "").split("#")[0])}" target="_blank" rel="noopener noreferrer">page FotMob</a> · information affichée seulement : elle ne change aucun pronostic.</p></div>`;
}
  function rang(r) { return r === 1 ? "1<sup>er</sup>" : r + "<sup>e</sup>"; }
  function pts(n) { return n + (Math.abs(n) > 1 ? " pts" : " pt"); }
  function rangDiv(r) { return r === 1 ? "1<sup>re</sup>" : r + "<sup>e</sup>"; }
  // match de coupe : la division de chaque équipe à la place du classement ; les moteurs ont ramené les scores au niveau de l'adversaire (ecart_division.py)
  function bandeCoupe(m, court) {
    var e = Math.abs(m.div[0] - m.div[1]), b = document.createElement(court ? "span" : "div"), txt = e ? "écart " + e + " division" + (e > 1 ? "s" : "") : "même division";
    b.className = "afc" + (court ? " afc-court" : "");
    b.title = m.d + " : " + m.ch[0] + ", " + m.e + " : " + m.ch[1] + ", " + txt + (e ? ", buts ajustés au niveau de l'adversaire" : "");
    if (court) { b.innerHTML = "<b>" + rangDiv(m.div[0]) + "</b> div. · <b>" + rangDiv(m.div[1]) + '</b> div. · <span class="afc-e">' + txt + "</span>"; return b; }
    var eq = function (nom, d, ch, cote, tete) { return '<span class="afc-eq afc-' + cote + (tete ? " afc-tete" : "") + '"><span class="afc-nom">' + esc(nom) + "</span><b>" + rangDiv(d) + '<small> division</small></b><span class="afc-j">' + esc(ch) + "</span></span>"; };
    b.innerHTML = eq(m.d, m.div[0], m.ch[0], "dom", m.div[0] < m.div[1]) + '<span class="afc-ecart"><b>' + (m.div[0] < m.div[1] ? "◀ " : "") + (e ? e + " division" + (e > 1 ? "s" : "") : "Même") + (m.div[0] > m.div[1] ? " ▶" : "") + "</b><span>" + (e ? "d'écart" : "division") + "</span>" + (e ? '<span class="afc-au">buts ajustés</span>' : "") + "</span>" + eq(m.e, m.div[1], m.ch[1], "ext", m.div[0] > m.div[1]);
    return b;
  }
  function bande(m, court) {
    if (m.div) return bandeCoupe(m, court);
    var ecart = m.dom[1] - m.ext[1], b = document.createElement(court ? "span" : "div");
    var phrase = m.d + " " + m.dom[0] + "e avec " + pts(m.dom[1]) + ", " + m.e + " " + m.ext[0] + "e avec " + pts(m.ext[1]) + ", écart " + pts(Math.abs(ecart)) + " (classement du " + m.au.split("-").reverse().join("/") + ")";
    b.className = "afc" + (court ? " afc-court" : ""); b.title = phrase;
    if (court) {
      b.innerHTML = "<b>" + rang(m.dom[0]) + "</b> " + pts(m.dom[1]) + " · <b>" + rang(m.ext[0]) + "</b> " + pts(m.ext[1]) + ' · <span class="afc-e">écart ' + pts(Math.abs(ecart)) + "</span>";
      return b;
    }
    var eq = function (nom, t, cote, tete) { return '<span class="afc-eq afc-' + cote + (tete ? " afc-tete" : "") + '"><span class="afc-nom">' + esc(nom) + "</span><b>" + rang(t[0]) + "<small> / " + esc(m.n) + "</small></b><span>" + pts(t[1]) + '</span><span class="afc-j">' + t[2] + " match" + (t[2] > 1 ? "s" : "") + " joué" + (t[2] > 1 ? "s" : "") + "</span></span>"; };
    b.innerHTML = eq(m.d, m.dom, "dom", ecart > 0) + '<span class="afc-ecart"><b>' + (ecart > 0 ? "◀ " : "") + pts(Math.abs(ecart)) + (ecart < 0 ? " ▶" : "") + "</b><span>" + (ecart ? "d'écart" : "à égalité") + '</span><span class="afc-au">au ' + esc(m.au.slice(8, 10) + "/" + m.au.slice(5, 7)) + "</span></span>" + eq(m.e, m.ext, "ext", ecart < 0);
    return b;
  }
  const esc = e;
  function changerOnglet(bo) {
    const eq = bo.closest(".om-dm-eq");
    eq.querySelectorAll(".om-onglet").forEach((x) => { x.classList.toggle("om-onglet-actif", x === bo); x.setAttribute("aria-selected", String(x === bo)); });
    eq.querySelectorAll(".om-dm-panneau").forEach((x) => { x.hidden = x.dataset.panneau !== bo.dataset.onglet; });
  }
  const vue = (x) => ({ ...(x.equipes || {}), domicile: x.domicile, exterieur: x.exterieur, fotmob: x.fotmob });
  window.AF_EQUIPES = {
    changerOnglet,
    classement: (x) => (x.classement ? bande(x.classement).outerHTML : ""),
    repli: (x) => resumeRens(vue(x)),
    detail: (x) => { const m = vue(x); return blocRens(m) + (m.equipes ? tableau(m) : "") + derniers(m); }
  };
})();
