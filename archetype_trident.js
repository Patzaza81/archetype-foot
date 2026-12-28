// Page TRIDENT (Patrick, 18/12/2026) : lecture seule de data/trident/pronostics.json (écrit par `python -m moteur_trident.suivi`).
// Trois repères validés sur une période jamais vue (profils de match, championnats réguliers, équipes fiables) ; un pari par match, le plus précis.
// Même page que Pat sélection (cartes d'Analyse Verdict, onglets, bilan réel) ; aucun calcul ici.
const PT_CLE_THEME = "archetype_theme_nuit";
let PT_DONNEES = null;
const PT_CAS = [["tout", "Tout"], ["Accord de sources", "Accord de sources"], ["Fort", "Fort"], ["Bon", "Bon"], ["sigma", "Trident + Sigma"]];
const PT_VIDE = { a_venir: [], en_cours: [], reglees: [], marches: [], bilan: {}, parametres: {} };
const ptSrc = (pal = PT_VARIANTE) => (pal === "sigma" ? (PT_DONNEES && PT_DONNEES.trident_sigma) || PT_VIDE : PT_DONNEES);   // onglet Trident + Sigma : ses propres données
let PT_VARIANTE = "tout";     // palier choisi
let PT_ONGLET = "tout";       // marché choisi
let PT_CAT = false;           // bouton « Catégories seulement »
function ptE(x) { return String(x == null ? "" : x).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])); }
function ptPct(x, d = 0) { const n = Number(x); return x != null && Number.isFinite(n) ? (n * 100).toFixed(d).replace(".", ",") + " %" : "—"; }
const fr = (x, d) => (x != null && Number.isFinite(Number(x)) ? Number(x).toFixed(d == null ? 2 : d).replace(".", ",") : "—");
function ptJourLong(iso) { if (!iso) return ""; const [a, m, j] = String(iso).split("-"); return `${j}/${m}/${a}`; }
function ptTable(titre, note, entetes, lignes) {
  return `<div class="om-bloc"><div class="om-bloc-titre">${titre}</div>${note ? `<div class="om-info">${note}</div>` : ""}<div class="mp-table-zone"><table class="om-table"><tr>${entetes.map((e) => `<th>${e}</th>`).join("")}</tr>${lignes.join("")}</table></div></div>`;
}
function jourFr(iso) {
  const d = new Date(`${iso}T12:00:00`); if (Number.isNaN(d.getTime())) return iso || "";
  const t = d.toLocaleDateString("fr-FR", { weekday: "short", day: "numeric", month: "short" }).replace(/\./g, "").trim(); return t.charAt(0).toUpperCase() + t.slice(1);
}
function jourCourt(iso) {
  const d = new Date(`${iso}T12:00:00`); if (Number.isNaN(d.getTime())) return ptE(iso || "");
  return ptE(d.toLocaleDateString("fr-FR", { day: "numeric", month: "short" }).replace(/\./g, ""));
}
function horaire(ko) {           // UTC -> heure du Cameroun (UTC+1)
  const d = ko ? new Date(ko) : null; if (!d || Number.isNaN(d.getTime())) return { heure: "—", date: "" };
  const c = new Date(d.getTime() + 3600000); return { heure: c.toISOString().slice(11, 16).replace(":", "h"), date: jourFr(c.toISOString().slice(0, 10)) };
}
const ptLibelle = (k) => (((PT_DONNEES && PT_DONNEES.marches) || []).find((m) => m.cle === k) || {}).libelle || k;
const PT_REPERE = { profil: ["Profil", "1"], championnat: ["Championnat", "2"], equipe: ["Équipe fiable", "3"] };
function ptSourcesSigma(f) {     // onglet Trident + Sigma : les paris des moteurs et la déduction
  const P = ((ptSrc("sigma").parametres || {}).scenarios) || {};
  return (f.paris || []).map((p) => { const S = P[p.scenario] || {};
    return `<div class="om-bloc"><div class="om-bloc-titre">Pourquoi ce pari (scénario ${ptE(p.scenario)})</div><ul class="el-regle">${(p.raisons || []).map((r) => `<li>${ptE(r)}</li>`).join("")}</ul>` +
      `<div class="om-info">Scénario ${ptE(p.scenario)} : ${ptE(S.texte)}. Sur la période de contrôle, que la recherche n'avait pas vue : ${ptE(S.controle)} gagnés (${ptE(S.precision)} %).</div></div>`; }).join("");
}
function ptSources(f) {          // les repères qui désignent le pari, en mots simples
  if ((f.paris || []).some((p) => p.scenario)) return ptSourcesSigma(f);
  const p = (f.paris || [])[0]; if (!p) return "";
  const L = (p.sources || []).map((s) => `<li><b>${ptE((PT_REPERE[s.repere] || [s.repere])[0])}</b> : ${ptE(s.texte)}${s.repere === "equipe" ? "" : ` <small>(${ptE(s.precision)} % sur la période de contrôle)</small>`}</li>`).join("");
  const pal = p.palier === "Accord de sources" ? `${(p.sources || []).length} repères désignent le même pari : c'est un <b>accord de sources</b>, le palier le plus sûr.` :
    `Un repère désigne ce pari : palier <b>${ptE(p.palier)}</b>.`;
  const autres = (f.autres || []).length ? `<div class="om-info">Autres pistes de ce match, moins précises : ${(f.autres || []).map((a) => `${ptE(a.libelle)} (cote ${fr(a.cote)}, ${ptE(a.precision)} %)`).join(" ; ")}.</div>` : "";
  return `<div class="om-bloc"><div class="om-bloc-titre">Pourquoi ce pari</div><div class="om-info">${pal}</div><ul class="el-regle">${L}</ul>${autres}</div>`;
}
// ---------- Cartes (format d'Analyse Verdict) ----------
function tableau(m) {
  const q = m.equipes; if (!q) return "";
  const d = q.dom || {}, x = q.ext || {}, c = q.championnat || {};
  const estime = m.xg_source === "estimé", ap = (q, v) => (v == null ? "—" : (q.xg_est ? "≈ " : "") + fr(v));
  const xgChamp = c.xg != null ? (c.xg_est ? "≈ " : "") + fr(c.xg) : "—";
  const signe = (q) => (q.ecart_xg == null ? "—" : (q.xg_est ? "≈ " : "") + (q.ecart_xg >= 0 ? "+" : "−") + fr(Math.abs(q.ecart_xg)));
  let h = `<div class="om-bloc"><div class="om-bloc-titre">Les deux équipes (saison entière, ${ptE(d.n ?? "—")} et ${ptE(x.n ?? "—")} matchs)</div><table class="om-table"><tr><th></th><th>${ptE(m.domicile)}</th><th>${ptE(m.exterieur)}</th><th>Moyenne du championnat</th></tr>` +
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
const ONGLETS_DM = [["dom", "À domicile"], ["ext", "À l'extérieur"], ["h2h", "H2H"]];
function derniers(m) {
  const d = m.derniers_matchs || {}, L = (k) => (Array.isArray(d[k]) ? d[k] : []);
  if (!["dom", "ext", "dom_ext", "ext_dom", "h2h"].some((k) => L(k).length)) return "";
  const lignes = (l) => l.map((x) => {
    const a = Number(x.marques), b = Number(x.encaisses), lettre = a > b ? "V" : a < b ? "D" : "N", cls = a > b ? "om-v" : a < b ? "om-d" : "om-n";
    const score = x.dom ? `<b>${a}</b> – ${b}` : `${b} – <b>${a}</b>`;
    return `<li class="om-dm" data-date="${ptE(x.date)}"><span class="om-dm-date">${jourCourt(x.date)}</span><span class="om-dm-adv">${ptE(x.adv || "Adversaire inconnu")}</span><span class="om-dm-score">${score}</span><span class="om-dm-res ${cls}">${lettre}</span></li>`;
  }).join("");
  const panneau = (l, vide) => {
    const moy = (k) => (l.length ? l.reduce((s, x) => s + Number(x[k] || 0), 0) / l.length : NaN);
    return l.length ? `<div class="om-dm-puces"><span>Marque <b>${fr(moy("marques"), 1)}</b></span><span>Encaisse <b>${fr(moy("encaisses"), 1)}</b></span><span>${l.length} match${l.length > 1 ? "s" : ""}</span></div><ul class="om-dm-liste">${lignes(l)}</ul>` : `<p class="om-vide">${vide}</p>`;
  };
  const eq = (nom, defaut, ens) => `<div class="om-dm-eq"><div class="om-dm-tete"><span class="om-dm-nom">${ptE(nom)}</span></div>` +
    `<div class="om-onglets" role="tablist">${ONGLETS_DM.map(([k, t]) => `<button type="button" class="om-onglet${k === defaut ? " om-onglet-actif" : ""}" role="tab" aria-selected="${k === defaut}" data-onglet="${k}">${t}</button>`).join("")}</div>` +
    ONGLETS_DM.map(([k]) => `<div class="om-dm-panneau" data-panneau="${k}"${k === defaut ? "" : " hidden"}>${panneau(ens[k], k === "h2h" ? "Aucune confrontation trouvée dans les données." : "Matchs indisponibles.")}</div>`).join("") + `</div>`;
  const li = (liste, dom) => liste.map((x) => ({ date: x.date, adv: x.adversaire, marques: x.marques, encaisses: x.encaisses, dom }));
  const h2h = L("h2h");
  const ensDom = { dom: li(L("dom"), true), ext: li(L("dom_ext"), false), h2h: h2h.map((x) => ({ date: x.date, adv: m.exterieur, marques: x.marques, encaisses: x.encaisses, dom: x.domicile })) };
  const ensExt = { dom: li(L("ext_dom"), true), ext: li(L("ext"), false), h2h: h2h.map((x) => ({ date: x.date, adv: m.domicile, marques: x.encaisses, encaisses: x.marques, dom: !x.domicile })) };
  return `<div class="om-bloc"><div class="om-bloc-titre">Derniers matchs</div><div class="om-dm-grille">${eq(m.domicile, "dom", ensDom)}${eq(m.exterieur, "ext", ensExt)}</div></div>`;
}
function ptMatch(f) {            // le « match » d'Analyse Verdict, reconstruit à partir de la fiche gelée (vf = carte d'Analyse Verdict)
  const vf = f.vf || {};
  return { domicile: f.domicile, exterieur: f.exterieur, competition: f.competition, coup_d_envoi_utc: f.coup_d_envoi_utc,
    statut: f.score ? "termine" : PT_DONNEES && (PT_DONNEES.en_cours || []).includes(f) ? "en_cours_ou_resultat_attendu" : "a_venir",
    resultat: f.score ? { buts_dom: f.score[0], buts_ext: f.score[1] } : null,
    equipes: vf.equipes, buts_attendus: vf.buts_attendus, xg_source: vf.xg_source, derniers_matchs: vf.derniers_matchs || {} };
}
function ptChips(f, fin) {
  return `<div class="vf-cat-marches" role="list" aria-label="Pari du match">${(f.paris || []).map((p) => {
    const g = p.resultat ? p.resultat === "WIN" : null;
    const badge = fin && g != null ? `<span class="om-badge om-${g ? "WIN" : "LOSS"}">${g ? "GAGNÉ" : "PERDU"}</span>` : "";
    const star = p.palier === "Accord de sources" ? `<span class="pt-etoile" title="Accord de sources" aria-label="Accord de sources">★</span> ` : "";
    return `<span class="vf-cat-chip${p.palier === "Accord de sources" ? " pt-chip-etoile" : ""}" role="listitem"><span class="vf-cat-nom">${star}${ptE(p.libelle || ptLibelle(p.marche))}</span><span class="vf-cat-cote"><span class="pm-cote">Cote <span class="pm-n">${fr(p.cote)}</span></span><span class="pm-sep"> · </span><span class="pm-source">${ptE(p.palier)} ${ptE(p.precision)} %</span></span>${badge}</span>`;
  }).join("")}</div>`;
}
function ptCle(f) {
  const p = (f.paris || [])[0]; if (!p) return "";
  if (p.scenario) return (p.raisons || [])[1] ? `<div class="pt-cle">${ptE(p.raisons[1].charAt(0).toUpperCase() + p.raisons[1].slice(1))}</div>` : "";
  const s = (p.sources || [])[0]; return s ? `<div class="pt-cle">${ptE(s.texte.charAt(0).toUpperCase() + s.texte.slice(1))}${(p.sources || []).length > 1 ? ` <small>(+ ${(p.sources || []).length - 1} autre repère)</small>` : ""}</div>` : "";
}
function ptCarte(f) {
  const m = ptMatch(f), h = horaire(m.coup_d_envoi_utc), fin = m.statut === "termine" && m.resultat;
  const section = document.createElement("section"); section.className = "ax-carte ax-replie"; section.setAttribute("aria-expanded", "false");
  let corps = ptChips(f, fin) + ptCle(f);
  if (m.statut === "en_cours_ou_resultat_attendu") corps += `<div class="om-info">Coup d'envoi passé : résultat pas encore enregistré.</div>`;
  corps += `<span class="pt-voir" aria-hidden="true">Toucher la plaque pour le détail ▾</span>` +
    `<div class="pt-detail">${f.categories ? `<span class="om-acc">Match de l'onglet Catégories</span>` : ""}${ptSources(f)}</div>`;
  section.innerHTML = `<div class="ax-match"><div class="ax-ligne-match"><span class="ax-equipe ax-dom">${ptE(m.domicile)}</span><div class="ax-horaire"><strong>${fin ? ptE(m.resultat.buts_dom + " - " + m.resultat.buts_ext) : ptE(h.heure)}</strong><span>${ptE(h.date)}</span></div><span class="ax-equipe ax-ext">${ptE(m.exterieur)}</span></div>` +
    `<div class="ax-match-bas"><p class="ax-competition">${ptE(String(m.competition || "").replace(/\s+/g, " ").trim())}</p><div class="ax-actions-tete"></div></div></div>` +
    `<div class="om-corps">${corps}</div><details class="ax-details" open><summary class="ax-summary-cache" tabindex="-1">Détails</summary><div class="ax-details-corps">${tableau(m)}${derniers(m)}</div></details>`;
  section.addEventListener("click", (ev) => {
    const bo = ev.target.closest(".om-onglet");
    if (bo) {
      const eq = bo.closest(".om-dm-eq");
      eq.querySelectorAll(".om-onglet").forEach((x) => { x.classList.toggle("om-onglet-actif", x === bo); x.setAttribute("aria-selected", String(x === bo)); });
      eq.querySelectorAll(".om-dm-panneau").forEach((x) => { x.hidden = x.dataset.panneau !== bo.dataset.onglet; });
      return;
    }
    if (ev.target.closest("button, a, summary")) return;
    const sel = window.getSelection && window.getSelection(); if (sel && String(sel).length) return;
    const avant = section.getBoundingClientRect().top, replie = !section.classList.contains("ax-replie");
    section.classList.toggle("ax-replie", replie); section.setAttribute("aria-expanded", String(!replie));
    const apres = section.getBoundingClientRect().top; if (Math.abs(apres - avant) > 1) window.scrollBy(0, apres - avant);
  });
  return section;
}
// ---------- Onglets (palier, marché), verdict, chiffres ----------
const ptDuPalier = (f, pal = PT_VARIANTE) => pal === "tout" || pal === "sigma" || (f.paris || []).some((p) => p.palier === pal);
function ptFiltre(liste, onglet, cat = PT_CAT, pal = PT_VARIANTE) { return (liste || []).filter((f) => ptDuPalier(f, pal) && (!cat || f.categories) && (onglet === "tout" || (f.paris || []).some((p) => p.marche === onglet))); }
function ptNbParis(liste, onglet, cat = PT_CAT, pal = PT_VARIANTE) { return ptFiltre(liste, onglet, cat, pal).reduce((s, f) => s + (f.paris || []).filter((p) => onglet === "tout" || p.marche === onglet).length, 0); }
function ptBarre(d) {
  const onglets = [{ cle: "tout", libelle: "Tout" }, ...(d.marches || [])].filter((o) => o.cle === "tout" || ptNbParis(d.a_venir, o.cle) || o.cle === PT_ONGLET);
  const cat = `<button type="button" class="om-onglet pt-cat${PT_CAT ? " om-onglet-actif" : ""}" aria-pressed="${PT_CAT}" data-ptcat="1">Catégories seulement <small>${ptNbParis(d.a_venir, "tout", true)}</small></button>`;
  return `<div class="om-onglets el-onglets" role="tablist">${cat}${onglets.map((o) => `<button type="button" class="om-onglet${o.cle === PT_ONGLET ? " om-onglet-actif" : ""}" role="tab" aria-selected="${o.cle === PT_ONGLET}" data-pt="${ptE(o.cle)}">${ptE(o.libelle)} <small>${ptNbParis(d.a_venir, o.cle)}</small></button>`).join("")}</div>`;
}
function ptListe(id, liste, vide) {
  const el = document.getElementById(id); if (!el) return;
  el.innerHTML = "";
  if (liste && liste.length) liste.forEach((f) => el.appendChild(ptCarte(f)));
  else el.innerHTML = `<p class="om-vide">${ptE(vide)}</p>`;
}
function ptVerdict(d) {
  const P = d.parametres || {}, Q = P.paliers || {}, F = P.equipe_fiable || {}, L = ptFiltre(d.a_venir, PT_ONGLET), n = ptNbParis(d.a_venir, PT_ONGLET);
  const prof = (d.profils || []).filter((p) => p.precision >= Q.bon_min).map((p) => `<li><b>${ptE(p.libelle)}</b> si ${ptE(p.texte)} <small>(${ptE(p.precision)} %)</small></li>`).join("");
  const ch = (d.championnats || []).filter((c) => c.precision >= Q.bon_min).map((c) => `<li><b>${ptE(c.competition)}</b> : ${ptE(c.libelle)} <small>(${ptE(c.precision)} %)</small></li>`).join("");
  const intro = `<p><b>Trident</b> fait passer chaque match dans trois repères tirés des matchs déjà joués cette saison. Un repère n'est gardé que s'il a marché ` +
    `sur octobre et novembre puis <b>encore</b> sur les trois dernières semaines, que la recherche n'avait pas vues.</p>` +
    `<details class="mp-det"><summary>1. Les profils de match : deux chiffres des équipes, pris ensemble</summary><ul class="el-regle">${prof}</ul></details>` +
    `<details class="mp-det"><summary>2. Les championnats réguliers</summary><ul class="el-regle">${ch}</ul></details>` +
    `<details class="mp-det"><summary>3. Les équipes fiables</summary><p class="om-info">L'équipe répète un marché à son lieu (${ptPct(F.taux_min)} ou plus sur ${ptE(F.n_min)} matchs ou plus), ` +
    `et ce signal s'est déjà confirmé à chaque fois, ${ptE(F.confirmations_min)} fois au moins. Seule, elle ne fait que ${ptE(P.precision_equipe_seule)} % : elle n'est jamais proposée seule, elle confirme un autre repère.</p></details>` +
    `<p><b>Un pari par match</b>, le plus précis. ★ <b>Accord de sources</b> : deux repères ou plus désignent le même pari (${ptE(P.precision_accord)} % sur la période de contrôle). ` +
    `<b>Fort</b> : repère à ${ptE(Q.fort_min)} % ou plus. <b>Bon</b> : ${ptE(Q.bon_min)} à ${ptE(Q.fort_min - 1)} %. En dessous, rien n'est proposé. Cote BetPawa ${fr(P.cote_min)} ou plus, figée avant le match.</p>`;
  const quoi = PT_CAT ? " (matchs de l'onglet Catégories)" : "";
  if (n) return `<div class="mp-verdict mp-ok"><b class="mp-gros">${n} pari${n > 1 ? "s" : ""} sur ${L.length} match${L.length > 1 ? "s" : ""}${quoi}</b>${intro}</div>`;
  return `<div class="mp-verdict"><b class="mp-gros">Aucun pari pour l'instant</b>${intro}</div>`;
}
function ptChiffres(d) {
  const B = d.bilan || {}, T = B.tout || {}, O = PT_ONGLET, PP = B.par_palier || {};
  const C = B.categories || {}, PM = PT_CAT ? B.par_marche_categories || {} : B.par_marche || {};
  const lignes = [["tout", "Tous les paris", T], ["tout", "Tous les paris (matchs Catégories)", C],
    ...(d.paliers || []).map((k) => ["palier", `Palier ${k}`, PP[k] || {}]),
    ...(d.marches || []).map((m) => [m.cle, `${m.libelle}${PT_CAT ? " (Catégories)" : ""}`, PM[m.cle] || {}])]
    .filter(([k, , b]) => (O === "tout" || k === O || k === "tout" || k === "palier") && b.paris > 0);
  if (!T.paris) return `<div class="om-bloc"><div class="om-bloc-titre">Résultats réels de Trident</div><div class="om-info">Aucun match terminé avec un pari enregistré avant le coup d'envoi pour l'instant.</div></div>`;
  const rd = (r) => (r == null ? "—" : (r >= 0 ? "+" : "−") + ptPct(Math.abs(r), 1));
  return ptTable("Résultats réels de Trident", `Paris enregistrés avant le coup d'envoi, matchs terminés (${ptE(ptJourLong(T.du))} → ${ptE(ptJourLong(T.au))}). Rendement = gain moyen pour une mise de 1.`,
    ["Paris", "Matchs", "Paris joués", "Gagnés", "Réussite", "Cote moyenne", "Rendement"],
    lignes.map(([k, t, b]) => `<tr${k === "tout" ? ' class="el-fort"' : ""}><td style="text-align:left">${ptE(t)}</td><td>${b.matchs}</td><td>${b.paris}</td><td>${b.gagnes}</td><td>${ptPct(b.reussite, 1)}</td><td>${fr(b.cote_moyenne)}</td><td>${rd(b.rendement)}</td></tr>`));
}
function ptBarreCas() {
  const d = PT_DONNEES;
  return `<div class="om-onglets pt-cas" role="tablist" aria-label="Paliers de Trident">${PT_CAS.map(([k, t]) =>
    `<button type="button" class="om-onglet${k === PT_VARIANTE ? " om-onglet-actif" : ""}" role="tab" aria-selected="${k === PT_VARIANTE}" data-ptcas="${ptE(k)}">${k === "Accord de sources" ? "★ " : ""}${ptE(t)} <small>${ptNbParis((k === "sigma" ? ptSrc("sigma") : d).a_venir, "tout", PT_CAT, k)}</small></button>`).join("")}</div>`;
}
function ptVerdictSigma(d) {
  const P = d.parametres || {}, S = P.scenarios || {}, L = ptFiltre(d.a_venir, PT_ONGLET), n = ptNbParis(d.a_venir, PT_ONGLET);
  const sc = Object.keys(S).map((k) => `<li><b>Scénario ${ptE(k)}</b> : ${ptE(S[k].texte)}. <small>(${ptE(S[k].controle)} gagnés sur la période de contrôle, ${ptE(S[k].precision)} %)</small></li>`).join("");
  const intro = `<p><b>Trident + Sigma</b> : quand Sigma ou Trident désigne un favori, on croise leurs paris avec les buts marqués et encaissés des deux équipes à leur lieu pour <b>déduire</b> un pari. ` +
    `Deux scénarios ont tenu sur une période que la recherche n'avait pas vue :</p><ul class="el-regle">${sc}</ul><p>Cote BetPawa ${fr(P.cote_min)} ou plus, figée avant le match. Journal et bilan à part de Trident.</p>`;
  if (n) return `<div class="mp-verdict mp-ok"><b class="mp-gros">${n} pari${n > 1 ? "s" : ""} sur ${L.length} match${L.length > 1 ? "s" : ""}</b>${intro}</div>`;
  return `<div class="mp-verdict"><b class="mp-gros">Aucun pari pour l'instant</b>${intro}</div>`;
}
function ptChiffresSigma(d) {
  const B = d.bilan || {}, T = B.tout || {}, PS = B.par_scenario || {};
  if (!T.paris) return `<div class="om-bloc"><div class="om-bloc-titre">Résultats réels de Trident + Sigma</div><div class="om-info">Aucun match terminé avec un pari enregistré avant le coup d'envoi pour l'instant.</div></div>`;
  const rd = (r) => (r == null ? "—" : (r >= 0 ? "+" : "−") + ptPct(Math.abs(r), 1));
  const lignes = [["Tous les paris", T], ...Object.keys(PS).map((k) => [`Scénario ${k}`, PS[k]])].filter(([, b]) => b.paris > 0);
  return ptTable("Résultats réels de Trident + Sigma", `Paris enregistrés avant le coup d'envoi, matchs terminés (${ptE(ptJourLong(T.du))} → ${ptE(ptJourLong(T.au))}). Rendement = gain moyen pour une mise de 1.`,
    ["Paris", "Matchs", "Paris joués", "Gagnés", "Réussite", "Cote moyenne", "Rendement"],
    lignes.map(([t, b], i) => `<tr${i === 0 ? ' class="el-fort"' : ""}><td style="text-align:left">${ptE(t)}</td><td>${b.matchs}</td><td>${b.paris}</td><td>${b.gagnes}</td><td>${ptPct(b.reussite, 1)}</td><td>${fr(b.cote_moyenne)}</td><td>${rd(b.rendement)}</td></tr>`));
}
function ptRendu() {
  const sig = PT_VARIANTE === "sigma", d = ptSrc();
  if (PT_ONGLET !== "tout" && !(d.marches || []).some((o) => o.cle === PT_ONGLET)) PT_ONGLET = "tout";
  document.getElementById("pt-cas").innerHTML = ptBarreCas();
  document.getElementById("pt-onglets").innerHTML = ptBarre(d);
  document.getElementById("pt-verdict").innerHTML = sig ? ptVerdictSigma(d) : ptVerdict(d);
  ptListe("pt-avenir", ptFiltre(d.a_venir, PT_ONGLET), "Aucun match à venir pour cet onglet.");
  ptListe("pt-encours", ptFiltre(d.en_cours, PT_ONGLET), "Aucun match en cours.");
  ptListe("pt-regles", ptFiltre(d.reglees, PT_ONGLET), "Aucun pari réglé ces 7 derniers jours.");
  document.getElementById("pt-chiffres").innerHTML = sig ? ptChiffresSigma(d) : ptChiffres(d);
}
function ptAffiche(d) {
  PT_DONNEES = d;
  const h = decodeURIComponent((location.hash || "").slice(1)), [cas, voulu] = h.includes("/") ? h.split("/") : ["", h];
  if (PT_CAS.some(([k]) => k === cas)) PT_VARIANTE = cas;
  if (voulu === "tout" || (ptSrc().marches || []).some((o) => o.cle === voulu)) PT_ONGLET = voulu;
  const hash = () => { try { history.replaceState(null, "", `#${encodeURIComponent(PT_VARIANTE)}/${PT_ONGLET}`); } catch (e) { /* ignoré */ } };
  document.getElementById("pt-cas").addEventListener("click", (ev) => {
    const b = ev.target.closest("[data-ptcas]"); if (!b) return;
    PT_VARIANTE = b.dataset.ptcas; hash(); ptRendu();
  });
  document.getElementById("pt-onglets").addEventListener("click", (ev) => {
    if (ev.target.closest("[data-ptcat]")) { PT_CAT = !PT_CAT; ptRendu(); return; }
    const b = ev.target.closest("[data-pt]"); if (!b) return;
    PT_ONGLET = b.getAttribute("data-pt"); hash(); ptRendu();
  });
  ptRendu();
  const g = d.genere_le ? new Date(d.genere_le) : null;
  document.getElementById("maj").textContent = g && !Number.isNaN(g.getTime())
    ? `Dernière analyse de Trident : ${g.toLocaleDateString("fr-FR")} à ${g.toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" })}` : "";
}
function ptTheme() {
  const bouton = document.getElementById("ax-bouton-theme"); if (!bouton) return;
  const applique = (nuit) => {
    document.body.classList.toggle("theme-nuit", nuit);
    bouton.textContent = nuit ? "☀" : "☾";
    bouton.setAttribute("aria-label", nuit ? "Activer le mode clair" : "Activer le mode nuit");
  };
  let nuit = false;
  try { nuit = localStorage.getItem(PT_CLE_THEME) === "1"; } catch (e) { /* stockage indisponible */ }
  applique(nuit);
  bouton.addEventListener("click", () => {
    const suivant = !document.body.classList.contains("theme-nuit");
    try { localStorage.setItem(PT_CLE_THEME, suivant ? "1" : "0"); } catch (e) { /* ignoré */ }
    applique(suivant);
  });
}
if (typeof document !== "undefined") {
  ptTheme();
  if (document.getElementById("pt-avenir")) {
    fetch(`data/trident/pronostics.json?_=${Date.now()}`).then((r) => (r.ok ? r.json() : null)).catch(() => null)
      .then((d) => { if (!d) throw new Error("données de Trident introuvables : le moteur n'a pas encore tourné"); ptAffiche(d); })
      .catch((e) => { document.getElementById("maj").textContent = "Erreur de chargement : " + e.message; console.error(e); });
  }
}
if (typeof module !== "undefined") module.exports = { ptCarte, ptVerdict, ptChiffres, ptVerdictSigma, ptChiffresSigma, ptFiltre, ptNbParis, horaire, PT_CAS };
