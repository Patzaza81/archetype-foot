// Page PRONOSTICS DES MOTEURS (Patrick, 20/12/2026) : lecture seule de data/moteurs/pronostics.json (écrit par `python -m moteur_moteurs.suivi`).
// Sur chaque marché, la source (moteur ou onglet d'ARCHETYPE) au meilleur bilan réel gelé ; ses pronostics passent les règles d'ARCHETYPE du
// marché et la vérification au même lieu ; un pari par match. Même cartes que Trident et Pat sélection (cartes d'Analyse Verdict) ; aucun calcul ici.
const PT_CLE_THEME = "archetype_theme_nuit";
let PT_DONNEES = null;
let PM_FAMILLE = "tout";      // famille de marchés choisie
let SCN = null;
// Page du moteur Scénarios (pronostics_scenarios.html, <body data-pm-mode="scenarios">) : elle n'affiche que le moteur Scénarios ;
// la page Pronostics des moteurs n'affiche que le sien (Patrick, 21/12/2026 : chacun son onglet, rien de mélangé).
const PM_PAGE_SCN = typeof document !== "undefined" && document.body && document.body.dataset.pmMode === "scenarios";              // moteur Scénarios (data/scenarios/pronostics.json), onglet « Scénarios »
// Page du moteur Écart de force (pronostics_ecart.html, <body data-pm-mode="ecart">, Patrick, 29/12/2026) : data/ecart/pronostics.json, rien de mélangé.
const PM_PAGE_ECART = typeof document !== "undefined" && document.body && document.body.dataset.pmMode === "ecart";
// Page du moteur Opportunités (pronostics_opportunites.html, <body data-pm-mode="opportunites">, Patrick, 01/01/2027) : data/opportunites/pronostics.json, rien de mélangé.
const PM_PAGE_OPP = typeof document !== "undefined" && document.body && document.body.dataset.pmMode === "opportunites";
let RENS = {};               // absents et compositions lus sur FotMob (data/renseignements/fotmob/page.json), par match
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
const pmBilan = (b) => (b ? `${ptE(b.gagnes)} sur ${ptE(b.paris)} (${ptPct(b.reussite)})` : "—");
function pmPourquoiScenario(f, p) {   // moteur Scénarios : le profil du match, le scénario et ses résultats
  const v = p.meme_lieu || {}, d = v.dom || {}, x = v.ext || {}, H = p.historique || [], S = p.saison || [], P = f.profil || {};
  const autres = (f.autres || []).length ? `<div class="om-info">Autres scénarios remplis : ${(f.autres || []).map((a) => `${ptE(a.libelle)} (cote ${fr(a.cote)})`).join(" ; ")}.</div>` : "";
  return `<div class="om-bloc"><div class="om-bloc-titre">Pourquoi ce pari</div><ul class="el-regle">` +
    `<li><b>Scénario ${ptE(p.scenario)}</b> : ${ptE(p.condition)}.</li>` +
    `<li><b>Sur les saisons passées</b> (Football-Data, 2018-2026, matchs jamais vus pendant la découverte) : ce pari a gagné <b>${ptE(H[0])} fois sur ${ptE(H[1])}</b> (${ptPct(H[1] ? H[0] / H[1] : null)}) dans ce profil de match.</li>` +
    `<li><b>Cette saison</b>, coté 1,26 ou plus sur BetPawa : <b>${ptE(S[0])} sur ${ptE(S[1])}</b> (${ptPct(S[1] ? S[0] / S[1] : null)}).</li>` +
    `<li><b>Ce match</b> : ${ptE(f.domicile)} marque ${fr(P.hM, 1)} et encaisse ${fr(P.hE, 1)} but par match chez lui (${fr(P.hP, 1)} point par match) ; ${ptE(f.exterieur)} marque ${fr(P.aM, 1)} et encaisse ${fr(P.aE, 1)} but dehors (${fr(P.aP, 1)} point par match). ` +
    `Le pari aurait gagné ${ptE(d.passe)} fois sur ${ptE(d.joues)} chez ${ptE(f.domicile)} et ${ptE(x.passe)} fois sur ${ptE(x.joues)} chez ${ptE(f.exterieur)}.</li></ul>${autres}</div>`;
}
function pmPourquoiEcart(f, p) {   // moteur Écart de force : l'explication écrite par le moteur, en phrases simples
  const autres = (f.autres || []).length ? `<div class="om-info">Autres paris possibles sur ce match : ${(f.autres || []).map((a) => `${ptE(a.libelle)} (cote ${fr(a.cote)})`).join(" ; ")}.</div>` : "";
  return `<div class="om-bloc"><div class="om-bloc-titre">Pourquoi ce pari</div><ul class="el-regle">${p.explication.map((t) => `<li>${ptE(t)}</li>`).join("")}</ul>${autres}</div>`;
}
function pmPourquoi(f) {         // la justification du pari, en mots simples, avec les chiffres réels
  const p = (f.paris || [])[0]; if (!p) return "";
  if (p.scenario) return pmPourquoiScenario(f, p);
  if (p.explication) return pmPourquoiEcart(f, p);
  const b = p.bilan_source || {}, v = p.meme_lieu || {}, d = v.dom || {}, x = v.ext || {};
  const regles = (p.regles || []).map((r) => r.regle === "avance au classement"
    ? `<li><b>Règle du classement</b> (Pat sélection) : l'équipe soutenue a <b>${fr(r.avance, 1).replace(/^(?!-)/, "+")}</b> point par match d'avance, il en faut ${fr(r.avance_min, 1).replace(/^(?!-)/, "+")}.</li>`
    : `<li><b>Filtre moins de 3,5 de Robustes</b> : ${ptE(f.domicile)} marque ${fr(r.dom_marque)} but par match à domicile (1,4 au plus), ${ptE(f.exterieur)} est attendu à ${fr(r.ext_attendus)} but (1,3 au plus).</li>`).join("");
  const autres = (f.autres || []).length ? `<div class="om-info">Autres pronostics qui passent aussi pour ce match : ${(f.autres || []).map((a) => `${ptE(a.libelle)} (cote ${fr(a.cote)}, ${ptE(a.source)})`).join(" ; ")}.</div>` : "";
  return `<div class="om-bloc"><div class="om-bloc-titre">Pourquoi ce pari</div><ul class="el-regle">` +
    (p.tel_quel ? `<li><b>Pris tel quel</b> : sur ce marché, l'onglet Catégories est la référence ; sa propre règle vérifie déjà les deux équipes à leur lieu.</li>` : "") +
    `<li><b>${ptE(p.source)}</b> est la meilleure source d'ARCHETYPE sur ce marché : ${pmBilan(b)} de ses paris gelés avant le match ont gagné, du ${ptE(ptJourLong(b.du))} au ${ptE(ptJourLong(b.au))}.</li>` +
    `<li><b>Au même lieu</b> : ce pari aurait gagné <b>${ptE(d.passe)} fois sur ${ptE(d.joues)}</b> dans les matchs de ${ptE(f.domicile)} à domicile et <b>${ptE(x.passe)} fois sur ${ptE(x.joues)}</b> dans ceux de ${ptE(f.exterieur)} à l'extérieur. ` +
    `${ptE(f.domicile)} marque ${fr(d.marques, 1)} but et en encaisse ${fr(d.encaisses, 1)} par match chez lui ; ${ptE(f.exterieur)} marque ${fr(x.marques, 1)} but et en encaisse ${fr(x.encaisses, 1)} dehors.</li>` +
    regles + `</ul>${autres}</div>`;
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
// ---------- Absents (FotMob), mêmes blocs que la carte d'Analyse Verdict ----------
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
  const r = RENS[m.match_id]; if (!r || !r.equipes) return `<div class="om-info om-rens-resume">Absents : pas encore lus sur FotMob pour ce match.</div>`;
  const n = (c) => ((r.equipes[c] || {}).absents || []).length;
  return `<div class="om-info om-rens-resume">Absents (FotMob) : ${ptE(m.domicile)} <b>${n("domicile")}</b> · ${ptE(m.exterieur)} <b>${n("exterieur")}</b>${r.type_composition === "predicted" ? " · composition probable publiée" : ""}</div>`;
}
function blocRens(m) {
  const r = RENS[m.match_id]; if (!r || !r.equipes) return "";
  const eq = (c, nom) => {
    const t = r.equipes[c] || {}, A = t.absents || [], tit = t.titulaires || [];
    const abs = A.length ? `<ul class="om-rens-liste">${A.map((a) => `<li><span class="om-rens-joueur">${ptE(a.joueur)}</span><span class="om-rens-type">${ptE(TYPE_ABSENT[a.type] || a.type || "Absent")}</span>${a.retour_prevu ? `<span class="om-rens-retour">retour : ${ptE(retourFr(a.retour_prevu))}</span>` : ""}</li>`).join("")}</ul>` : `<p class="om-vide">Aucun absent publié par FotMob (ce n'est pas la preuve d'un effectif complet).</p>`;
    const compo = tit.length ? `<div class="om-rens-compo"><b>${ptE(TYPE_COMPO[r.type_composition] || "Composition")}</b>${t.formation ? ` (${ptE(t.formation)})` : ""} : ${tit.map(ptE).join(" · ")}</div>` : `<div class="om-rens-compo">Composition non publiée.</div>`;
    return `<div class="om-dm-eq"><div class="om-dm-tete"><span class="om-dm-nom">${ptE(nom)}</span></div>${abs}${compo}</div>`;
  };
  const lu = r.consulte_le ? new Date(r.consulte_le) : null;
  const quand = lu && !Number.isNaN(lu.getTime()) ? lu.toLocaleString("fr-FR", { timeZone: "Africa/Douala", dateStyle: "medium", timeStyle: "short" }) : "";
  return `<div class="om-bloc om-rens"><div class="om-bloc-titre">Absents et composition (FotMob)</div><div class="om-dm-grille">${eq("domicile", m.domicile)}${eq("exterieur", m.exterieur)}</div>` +
    `<p class="om-rens-source">Lu ${quand ? `le ${ptE(quand)} (heure du Cameroun), ` : ""}avant le coup d'envoi · <a href="https://www.fotmob.com${ptE(String(r.lien || "").split("#")[0])}" target="_blank" rel="noopener noreferrer">page FotMob</a> · FotMob ne dit pas qui est titulaire : à juger avant de jouer.</p></div>`;
}
function pmChips(f, fin) {
  return `<div class="vf-cat-marches" role="list" aria-label="Pari du match">${(f.paris || []).map((p) => {
    const g = p.resultat ? p.resultat === "WIN" : null;
    const badge = fin && g != null ? `<span class="om-badge om-${g ? "WIN" : "LOSS"}">${g ? "GAGNÉ" : "PERDU"}</span>` : "";
    return `<span class="vf-cat-chip" role="listitem"><span class="vf-cat-nom">${ptE(p.libelle)}</span><span class="vf-cat-cote"><span class="pm-cote">Cote <span class="pm-n">${fr(p.cote)}</span></span>${p.explication ? "" : `<span class="pm-sep"> · </span><span class="pm-source">${p.scenario ? `Scénario ${ptE(p.scenario)} ${ptPct((p.historique || [])[1] ? p.historique[0] / p.historique[1] : null)}` : `${ptE(p.source)} ${ptPct((p.bilan_source || {}).reussite)}`}</span>`}</span>${badge}</span>`;
  }).join("")}</div>`;
}
function pmCle(f) {              // la phrase clé visible sans déplier : ce que disent les deux équipes à leur lieu
  const p = (f.paris || [])[0]; if (!p) return "";
  if (p.explication) return `<div class="pt-cle">${ptE(p.explication[2])}</div>`;
  const d = (p.meme_lieu || {}).dom || {}, x = (p.meme_lieu || {}).ext || {};
  return `<div class="pt-cle">Gagné ${ptE(d.passe)} fois sur ${ptE(d.joues)} chez ${ptE(f.domicile)} à domicile et ${ptE(x.passe)} fois sur ${ptE(x.joues)} chez ${ptE(f.exterieur)} à l'extérieur.</div>`;
}
function pmCarte(f) {
  const m = ptMatch(f), h = horaire(m.coup_d_envoi_utc), fin = m.statut === "termine" && m.resultat;
  const section = document.createElement("section"); section.className = "ax-carte ax-replie"; section.setAttribute("aria-expanded", "false");
  let corps = pmChips(f, fin) + pmCle(f) + resumeRens(m);
  if (m.statut === "en_cours_ou_resultat_attendu") corps += `<div class="om-info">Coup d'envoi passé : résultat pas encore enregistré.</div>`;
  corps += `<span class="pt-voir" aria-hidden="true">Toucher la plaque pour le détail ▾</span><div class="pt-detail">${pmPourquoi(f)}</div>`;
  section.innerHTML = `<div class="ax-match"><div class="ax-ligne-match"><span class="ax-equipe ax-dom">${ptE(m.domicile)}</span><div class="ax-horaire"><strong>${fin ? ptE(m.resultat.buts_dom + " - " + m.resultat.buts_ext) : ptE(h.heure)}</strong><span>${ptE(h.date)}</span></div><span class="ax-equipe ax-ext">${ptE(m.exterieur)}</span></div>` +
    `<div class="ax-match-bas"><p class="ax-competition">${ptE(String(m.competition || "").replace(/\s+/g, " ").trim())}</p><div class="ax-actions-tete"></div></div></div>` +
    `<div class="om-corps">${corps}</div><details class="ax-details" open><summary class="ax-summary-cache" tabindex="-1">Détails</summary><div class="ax-details-corps">${blocRens(m)}${tableau(m)}${derniers(m)}</div></details>`;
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
// ---------- Onglets (famille de marchés), méthode, chiffres ----------
// Onglet « Marchés confirmés » (Patrick, 01/01/2027) : paris dont le marché est retenu par le filtre (statut gelé avec le pari). La liste « Tout » ne change pas.
const PM_CONFIRMES = "confirmes";
const pmConfirme = (f) => ((f || {}).filtre || {}).statut === "retenu";
function pmFiltre(liste, fam = PM_FAMILLE) { return (liste || []).filter((f) => fam === "tout" || (fam === PM_CONFIRMES && pmConfirme(f)) || (f.paris || []).some((p) => p.famille === fam)); }
const pmScen = () => PM_FAMILLE === "scenarios" && SCN;
function pmBarre(d) {
  if (PM_PAGE_SCN || PM_PAGE_ECART || PM_PAGE_OPP) return "";
  const onglets = ["tout", ...(d.filtre ? [PM_CONFIRMES] : []), ...(d.familles || []), ...(SCN ? ["scenarios"] : [])];
  const nb = (k) => (k === "scenarios" ? (SCN.a_venir || []).length : pmFiltre(d.a_venir, k).length);
  return `<div class="om-onglets el-onglets" role="tablist">${onglets.map((k) => `<button type="button" class="om-onglet${k === PM_FAMILLE ? " om-onglet-actif" : ""}" role="tab" aria-selected="${k === PM_FAMILLE}" data-pm="${ptE(k)}">${k === "tout" ? "Tout" : k === PM_CONFIRMES ? "Marchés confirmés" : k === "scenarios" ? "Scénarios" : ptE(k)} <small>${nb(k)}</small></button>`).join("")}</div>`;
}
function pmListe(id, liste, vide) {
  const el = document.getElementById(id); if (!el) return;
  el.innerHTML = "";
  if (liste && liste.length) liste.forEach((f) => el.appendChild(pmCarte(f)));
  else el.innerHTML = `<p class="om-vide">${ptE(vide)}</p>`;
}
function pmMethode(d) {
  const P = d.parametres || {}, S = d.seuil || {}, n = pmFiltre(d.a_venir).length;
  const sur = (a, b) => `${ptE(a)} sur ${ptE(b)}`;
  const intro = `<p>La page compare les résultats réels des moteurs et onglets, puis retient la meilleure source pour chaque marché. Chaque match ne conserve qu'un seul pari, avec ses éléments de vérification.</p>` +
    `<div class="om-etapes" aria-label="Les étapes de sélection">` +
    `<div><span class="om-etape-ico">①</span><span><b>Comparer les résultats réels</b><small>Pronostics gelés avant match, matchs terminés et cote propre à chaque source.</small></span></div>` +
    `<div><span class="om-etape-ico">②</span><span><b>Retenir la meilleure source du marché</b><small>Réussite réelle supérieure à ${ptPct(P.reussite_min)}.</small></span></div>` +
    `<div><span class="om-etape-ico">③</span><span><b>Vérifier les deux équipes à leur lieu</b><small>${ptE(P.n_min_lieu)} matchs minimum chacune, avec une majorité de résultats favorables.</small></span></div>` +
    `<div><span class="om-etape-ico">④</span><span><b>Contrôler les règles et les absents</b><small>Filtres ARCHETYPE applicables et renseignements FotMob affichés sur chaque match.</small></span></div>` +
    `<div><span class="om-etape-ico">⑤</span><span><b>Ne garder que les paris solides</b><small>Seuil appris sur les résultats gelés : ${ptPct(S.seuil)} minimum pour l'équipe la moins favorable.</small></span></div></div>` +
    `<details class="mp-det"><summary>Règles complémentaires</summary><ul class="el-regle">` +
    `<li>Plus de 1,5 buts : sélection de l'onglet Catégories, prise telle quelle, cote 1,24 ou plus et prioritaire sur son match.</li>` +
    `<li>Marchés écartés : plus de 2,5 buts, les deux équipes marquent, pas de match nul et handicaps, seuls ou combinés.</li>` +
    `<li>Cote BetPawa minimale : ${fr(P.cote_min)}, figée avant le match.</li>` +
    (S.paris ? `<li>Seuil appris sur les paris gelés : ${sur(S.gagnes, S.paris)} gagnés (${ptPct(S.reussite, 1)}) contre ${ptPct(S.tous_reussite, 1)} pour l'ensemble, du ${ptE(ptJourLong(S.du))} au ${ptE(ptJourLong(S.au))}.</li>` : "") +
    `</ul></details>`;
  return n ? `<div class="mp-verdict mp-ok"><b class="mp-gros">${n} pronostic${n > 1 ? "s" : ""} à venir</b>${intro}</div>` : `<div class="mp-verdict"><b class="mp-gros">Aucun pronostic pour l'instant</b>${intro}</div>`;
}
function pmCartesSources(d) {
  const PS = (d.bilan || {}).par_source || {};
  const colors = ["#087F78","#6D4AA8","#B3541E","#8E6C1A","#1F5FA8","#2B8A3E","#9A3B5C","#A8660B"];
  const entries = Object.entries(PS).filter(([,b]) => b && b.paris > 0);
  const icons = ["<path d='M4 12h16M12 4v16'/>","<path d='M5 5h14v14H5z'/><path d='M8 9h8M8 13h5'/>","<path d='M4 6h16l-6 6v6l-4 2v-8z'/>","<path d='M4 18h16l1-10-5 4-4-7-4 7-5-4z'/>","<path d='M12 3v18M5 8l7-5 7 5M5 16l7 5 7-5'/>","<circle cx='12' cy='12' r='8'/><path d='m8 12 3 3 5-6'/>","<path d='M4 4h16v16H4z'/><path d='m7 15 3-3 2 2 5-6'/>","<circle cx='12' cy='12' r='8'/><path d='M12 7v5l3 2'/>"];
  const cartes = entries.map(([nom,b],i) => {
    const points = (d.specialites || []).filter(s => s.source === nom).sort((a,b) => (b.borne || 0) - (a.borne || 0));
    const point = points[0];
    const assez = b.paris >= 10;
    const taux = assez ? `<strong>${ptPct(b.reussite,1)}</strong><small>réussite réelle</small>` : `<strong>—</strong><small>${b.paris} pari${b.paris>1?"s":""} réglé${b.paris>1?"s":""} · échantillon insuffisant</small>`;
    return `<article class="om-source-carte" style="--om-source:${colors[i%colors.length]}"><div class="om-source-tete"><span class="om-source-icone" aria-hidden="true"><svg viewBox="0 0 24 24">${icons[i%icons.length]}</svg></span><b>${ptE(nom)}</b></div><div class="om-source-mesure">${taux}<span><strong>${b.gagnes}/${b.paris}</strong><small>paris gagnés</small></span></div><div class="om-source-point"><small>Marché observé</small><b>${point ? ptE(point.libelle) : "Pas de spécialité isolée"}</b></div></article>`;
  }).join("");
  if (!document.getElementById("pm-style-sources")) { const style = document.createElement("style"); style.id = "pm-style-sources"; style.textContent = PM_STYLE_SOURCES; document.head.appendChild(style); }
  let section = document.getElementById("pt-sources");
  if (!section) { section = document.createElement("section"); section.id = "pt-sources"; section.setAttribute("aria-label","Résultats réels par source"); const anchor = document.getElementById("pt-onglets"); anchor.parentNode.insertBefore(section,anchor); }
  section.innerHTML = `<div class="om-sources-entete"><h2>Résultats réels par moteur et onglet</h2><p>Chiffres des paris réglés de cette page. En dessous de 10 paris, le taux n'est pas mis en avant.</p></div><div class="om-sources-grille">${cartes || '<p class="om-vide">Aucun résultat réel disponible.</p>'}</div>`;
}
function pmMethodeScenarios(D) {
  const E = D.etude || {}, P = E.parametres || {}, n = (D.a_venir || []).length;
  const intro = `<p>Le moteur Scénarios repère les <b>profils de match qui amènent un pari</b> : quand les deux équipes, à leur lieu, ont tel niveau d'attaque, de défense ou de points, ce pari gagne presque toujours. ` +
    `Chaque scénario a été trouvé sur ${ptE(E.matchs_historiques)} matchs de plusieurs saisons, puis vérifié sur des saisons jamais vues et sur la saison en cours avec les vraies cotes BetPawa.</p>` +
    `<details class="mp-det"><summary>Comment les scénarios ont été choisis</summary><ul class="el-regle">` +
    `<li><b>Le profil</b> : buts marqués, buts encaissés et points par match de l'équipe qui reçoit à domicile et de celle qui se déplace à l'extérieur, sur leurs 10 derniers matchs de la saison à ce lieu (5 au moins).</li>` +
    `<li><b>Les essais</b> : ${ptE(E.profils_essayes)} profils (une ou deux conditions) sur chaque marché BetPawa, sans les marchés écartés.</li>` +
    `<li><b>Gardés</b> si le pari gagne ${ptPct(P.reussite_min)} ou plus sur 2005-${ptE(P.derniere_saison_decouverte)} ET sur ${ptE((P.derniere_saison_decouverte || 0) + 1)}-2026 (${ptE(P.n_min_hist)} matchs au moins chacun), au moins ${fr((P.ecart_min || 0) * 100, 0)} points au-dessus de sa fréquence normale, puis ${ptPct(P.reussite_min)} ou plus cette saison, coté ${fr(P.cote_min)} ou plus (${ptE(P.n_min_saison)} matchs au moins).</li>` +
    `<li><b>Un pari par match</b> : celui du scénario le plus sûr. Cote BetPawa ${fr(P.cote_min)} ou plus (${fr(1.23)} ou plus pour le plus de 1,5 buts et « l'équipe marque »), figée avant le match.</li></ul></details>`;
  return n ? `<div class="mp-verdict mp-ok"><b class="mp-gros">${n} pronostic${n > 1 ? "s" : ""} à venir</b>${intro}</div>` : `<div class="mp-verdict"><b class="mp-gros">Aucun match ne remplit un scénario pour l'instant</b>${intro}</div>`;
}
function pmChiffresScenarios(D) {
  const T = (D.bilan || {}).tout || {};
  const reel = T.paris ? ptTable("Résultats réels du moteur Scénarios", `Pronostics enregistrés avant le coup d'envoi, matchs terminés (${ptE(ptJourLong(T.du))} → ${ptE(ptJourLong(T.au))}).`,
    ["Paris", "Gagnés", "Réussite", "Cote moyenne"], [`<tr class="el-fort"><td>${T.paris}</td><td>${T.gagnes}</td><td>${ptPct(T.reussite, 1)}</td><td>${fr(T.cote_moyenne)}</td></tr>`])
    : `<div class="om-bloc"><div class="om-bloc-titre">Résultats réels du moteur Scénarios</div><div class="om-info">Aucun match terminé avec un pronostic enregistré avant le coup d'envoi pour l'instant.</div></div>`;
  const pc = (g) => ptPct(g && g[1] ? g[0] / g[1] : null);
  return reel + ptTable("Les scénarios", "Saisons 2018-2026 : matchs jamais vus pendant la découverte. Saison en cours : cote BetPawa 1,26 ou plus.",
    ["", "Si…", "Pari", "2018-2026", "Normal", "Cette saison"],
    (D.scenarios || []).map((s) => `<tr><td>${ptE(s.id)}</td><td style="text-align:left">${ptE(s.condition)}</td><td style="text-align:left">${ptE(s.libelle)}</td><td>${ptE(s.controle[0])}/${ptE(s.controle[1])} (${pc(s.controle)})</td><td>${ptPct(s.frequence_normale)}</td><td>${ptE(s.saison[0])}/${ptE(s.saison[1])} (${pc(s.saison)})</td></tr>`));
}
function pmMethodeEcart(D) {
  const P = D.parametres || {}, A = D.analyses || {}, n = (D.a_venir || []).length;
  const intro = `<p>Le moteur regarde ce que chaque équipe marque et ce qu'elle encaisse. Il voit ainsi laquelle est la plus forte, et de combien. ` +
    `Il choisit ensuite le pari le plus sûr du match, et explique pourquoi.</p><p>Matchs à venir analysés : <b>${ptE(A.a_venir)}</b>.</p>` +
    `<details class="mp-det"><summary>Comment ça marche</summary><ul class="el-regle">` +
    `<li><b>Note de l'équipe</b> : buts marqués par match moins buts encaissés par match, sur la saison.</li>` +
    `<li><b>Le match</b> : on compare les deux notes, et on regarde s'il y a beaucoup de buts dans le championnat.</li>` +
    `<li><b>Trois marchés seulement</b> : ${Object.keys(P.marches || {}).map((m) => ptE((D.libelles || {})[m] || m)).join(" ; ")}. Ce sont les plus réguliers sur 4 saisons passées.</li>` +
    `<li><b>La règle</b> : ${ptPct(P.chance_min)} de chances ou plus, et une cote de ${fr(P.cote_min)} à ${fr(P.cote_max)}.</li>` +
    `<li><b>Un pari par match</b>, enregistré avant le match.</li>` +
    Object.entries(A.sans_pari || {}).map(([r, k]) => `<li>${ptE(r)} : ${ptE(k)} match${k > 1 ? "s" : ""} sans pari.</li>`).join("") + `</ul></details>`;
  return `<div class="mp-verdict${n ? " mp-ok" : ""}"><b class="mp-gros">${n ? `${n} pronostic${n > 1 ? "s" : ""} à venir` : "Aucun pronostic pour l'instant"}</b>${intro}</div>`;
}
function pmChiffresEcart(D) {
  const B = D.bilan || {}, T = B.tout || {}, PMk = B.par_marche || {};
  if (!T.paris) return `<div class="om-bloc"><div class="om-bloc-titre">Journal de suivi</div><div class="om-info">Aucun match terminé pour l'instant.</div></div>`;
  return ptTable("Journal de suivi", `Pronostics enregistrés avant le match, matchs terminés (${ptE(ptJourLong(T.du))} → ${ptE(ptJourLong(T.au))}).`, ["Pari", "Gagnés", "Joués", "Réussite"],
    [["Tous", T], ...Object.entries(PMk)].map(([k, b], i) => `<tr${i ? "" : ' class="el-fort"'}><td style="text-align:left">${ptE(i ? (D.libelles || {})[k] || k : k)}</td><td>${b.gagnes}</td><td>${b.paris}</td><td>${ptPct(b.reussite, 1)}</td></tr>`));
}
function pmMethodeOpp(D) {
  const n = (D.a_venir || []).length, S = D.scenarios || [];
  const intro = `<p>Le moteur cherche les matchs qui remplissent l'un de ses ${S.length} scénarios. Matchs à venir analysés : <b>${ptE(D.analyses)}</b>.</p>` +
    `<details class="mp-det"><summary>Les ${S.length} scénarios</summary><ul class="el-regle">` +
    S.map((s) => `<li><b>${ptE(s.id)}. ${ptE(s.libelle)}</b>, cote ${fr(s.cote[0])} à ${fr(s.cote[1] - 0.01)}. ${(s.conditions || []).map(ptE).join(" ; ")}.</li>`).join("") +
    `<li><b>Un pari par match</b> : celui qui a le plus de chances de passer, d'après les cotes sans leur marge. Il est enregistré avant le match.</li></ul></details>`;
  return `<div class="mp-verdict${n ? " mp-ok" : ""}"><b class="mp-gros">${n ? `${n} pronostic${n > 1 ? "s" : ""} à venir` : "Aucun pronostic pour l'instant"}</b>${intro}</div>`;
}
function pmChiffresOpp(D) {
  const T = (D.bilan || {}).tout || {}, pc = (g) => `${ptE(g[0])} / ${ptE(g[1])} (${ptPct(g[1] ? g[0] / g[1] : null)})`;
  const reel = T.paris ? ptTable("Résultats réels", `Pronostics enregistrés avant le match, matchs terminés (${ptE(ptJourLong(T.du))} → ${ptE(ptJourLong(T.au))}). Attendus : ce que les cotes promettaient.`,
    ["Gagnés", "Attendus", "Réussite", "Cote moyenne"], [`<tr class="el-fort"><td>${ptE(T.gagnes)} / ${ptE(T.paris)}</td><td>${fr(T.attendus, 1)}</td><td>${ptPct(T.reussite, 1)}</td><td>${fr(T.cote_moyenne)}</td></tr>`])
    : `<div class="om-bloc"><div class="om-bloc-titre">Résultats réels</div><div class="om-info">Aucun match terminé pour l'instant.</div></div>`;
  return reel + ptTable("Scénario par scénario", "Attendu : scénarios choisis avec les saisons d'avant, joués sur la suivante (2013-2026). Étude : 2019-2026. Réel : depuis le lancement du moteur.", ["N°", "Pari", "Attendu", "Étude", "Réel"],
    (D.scenarios || []).map((s) => `<tr><td>${ptE(s.id)}</td><td style="text-align:left">${ptE(s.libelle)}</td><td>${pc(s.honnete)}</td><td>${pc(s.recent)}</td><td>${s.paris ? pc([s.gagnes, s.paris]) : "—"}</td></tr>`));
}
function pmChiffres(d) {
  const B = d.bilan || {}, T = B.tout || {}, PS = B.par_source || {};
  const rd = (r) => (r == null ? "—" : (r >= 0 ? "+" : "−") + ptPct(Math.abs(r), 1));
  const spec = ptTable("Ce que chaque moteur fait de mieux", "Pour chaque marché, le moteur ou l'onglet le plus sûr, celui qu'utilise la page, et son bilan réel (paris gelés avant le match, matchs terminés).",
    ["Marché", "Source", "Gagnés", "Réussite", "Période"],
    (d.specialites || []).map((s) => `<tr><td style="text-align:left">${ptE(s.libelle)}</td><td style="text-align:left">${ptE(s.source)}</td><td>${ptE(s.gagnes)} / ${ptE(s.paris)}</td><td>${ptPct(s.reussite, 1)}</td><td>${ptE(ptJourLong(s.du))} → ${ptE(ptJourLong(s.au))}</td></tr>`));
  if (!T.paris) return `<div class="om-bloc"><div class="om-bloc-titre">Résultats réels de la page</div><div class="om-info">Aucun match terminé avec un pronostic enregistré avant le coup d'envoi pour l'instant.</div></div>` + spec;
  const lignes = [["Tous les paris", T], ...Object.keys(PS).map((k) => [k, PS[k]])].filter(([, b]) => b.paris > 0);
  return ptTable("Résultats réels de la page", `Pronostics enregistrés avant le coup d'envoi, matchs terminés (${ptE(ptJourLong(T.du))} → ${ptE(ptJourLong(T.au))}). Rendement = gain moyen pour une mise de 1.`,
    ["Paris", "Matchs", "Paris joués", "Gagnés", "Réussite", "Cote moyenne", "Rendement"],
    lignes.map(([t, b], i) => `<tr${i === 0 ? ' class="el-fort"' : ""}><td style="text-align:left">${ptE(t)}</td><td>${b.matchs}</td><td>${b.paris}</td><td>${b.gagnes}</td><td>${ptPct(b.reussite, 1)}</td><td>${fr(b.cote_moyenne)}</td><td>${rd(b.rendement)}</td></tr>`)) + spec;
}
const PM_STATUTS = { retenu: ["Retenus", "à prendre pour les tickets", "el-ok"], observation: ["En observation", "pas encore assez de paris", ""], ecarte: ["Écartés pour l'instant", "ils reviennent si leur réussite remonte", "el-non"] };
function pmMethodeConfirmes(d) {
  const F = d.filtre || {}, n = pmFiltre(d.a_venir, PM_CONFIRMES).length;
  const intro = `<p>Ici, seulement les marchés qui <b>gagnent vraiment</b> sur cette page : plus de ${ptPct(F.reussite_min)} de paris gagnés, sur ${ptE(F.paris_min)} paris ou plus. ` +
    `Le plus de 1,5 buts de l'onglet Catégories est toujours gardé.</p><p>Aucun marché n'est éliminé pour toujours : la liste « Tout » continue de les suivre.</p>`;
  return `<div class="mp-verdict${n ? " mp-ok" : ""}"><b class="mp-gros">${n ? `${n} pronostic${n > 1 ? "s" : ""} à venir` : "Aucun pronostic pour l'instant"}</b>${intro}</div>`;
}
function pmChiffresConfirmes(d) {
  const F = d.filtre || {}, B = F.bilan || {}, C = F.liste_complete || {};
  const ligne = (t, b, fort) => `<tr${fort ? ' class="el-fort"' : ""}><td style="text-align:left">${t}</td><td>${ptE(b.gagnes)}</td><td>${ptE(b.paris)}</td><td>${ptPct(b.reussite, 1)}</td><td>${fr(b.cote_moyenne)}</td></tr>`;
  const reel = B.paris ? ptTable("Résultats réels des marchés confirmés", `Pronostics enregistrés avant le match, matchs terminés (${ptE(ptJourLong(B.du))} → ${ptE(ptJourLong(B.au))}).`,
    ["", "Gagnés", "Joués", "Réussite", "Cote moyenne"], [ligne("Marchés confirmés", B, true), ligne("Toute la page, mêmes jours", C)])
    : `<div class="om-bloc"><div class="om-bloc-titre">Résultats réels des marchés confirmés</div><div class="om-info">Le suivi a commencé le ${ptE(ptJourLong(F.depuis))} : aucun match terminé pour l'instant.</div></div>`;
  const marches = Object.keys(PM_STATUTS).map((s) => {
    const L = (F.marches || []).filter((m) => m.statut === s); if (!L.length) return "";
    return ptTable(`<span class="${PM_STATUTS[s][2]}">${ptE(PM_STATUTS[s][0])}</span>`, ptE(PM_STATUTS[s][1]), ["Marché", "Gagnés", "Réussite"],
      L.map((m) => `<tr><td style="text-align:left">${ptE(m.libelle)}</td><td>${ptE(m.gagnes)} / ${ptE(m.paris)}</td><td>${ptPct(m.reussite)}</td></tr>`));
  }).join("");
  return reel + marches + `<div class="om-info">Le bilan des marchés reprend les matchs joués depuis le 8 novembre 2026, rejoués jour par jour jusqu'au 31 décembre, puis les vrais paris de la page.</div>`;
}
function pmRendu() {
  const d = PT_DONNEES;
  if (PM_FAMILLE !== "tout" && !(PM_FAMILLE === PM_CONFIRMES && d.filtre) && !(d.familles || []).includes(PM_FAMILLE) && !pmScen()) PM_FAMILLE = "tout";
  if (!PM_PAGE_SCN && !PM_PAGE_ECART && !PM_PAGE_OPP) pmCartesSources(d);
  document.getElementById("pt-onglets").innerHTML = pmBarre(d);
  if (pmScen()) {
    document.getElementById("pt-verdict").innerHTML = PM_PAGE_OPP ? pmMethodeOpp(SCN) : PM_PAGE_ECART ? pmMethodeEcart(SCN) : pmMethodeScenarios(SCN);
    pmListe("pt-avenir", SCN.a_venir, PM_PAGE_ECART || PM_PAGE_OPP ? "Aucun pronostic à venir." : "Aucun match à venir ne remplit un scénario.");
    pmListe("pt-encours", SCN.en_cours, "Aucun match en cours.");
    pmListe("pt-regles", SCN.reglees, "Aucun pari réglé ces 7 derniers jours.");
    document.getElementById("pt-chiffres").innerHTML = PM_PAGE_OPP ? pmChiffresOpp(SCN) : PM_PAGE_ECART ? pmChiffresEcart(SCN) : pmChiffresScenarios(SCN);
    return;
  }
  const conf = PM_FAMILLE === PM_CONFIRMES;
  document.getElementById("pt-verdict").innerHTML = conf ? pmMethodeConfirmes(d) : pmMethode(d);
  pmListe("pt-avenir", pmFiltre(d.a_venir), "Aucun pronostic à venir pour cet onglet.");
  pmListe("pt-encours", pmFiltre(d.en_cours), "Aucun match en cours.");
  pmListe("pt-regles", pmFiltre(d.reglees), "Aucun pari réglé ces 7 derniers jours.");
  document.getElementById("pt-chiffres").innerHTML = conf ? pmChiffresConfirmes(d) : pmChiffres(d);
}
function pmAffiche(d) {
  PT_DONNEES = d;
  const h = decodeURIComponent((location.hash || "").slice(1));
  if ((d.familles || []).includes(h) || (h === "scenarios" && SCN) || (h === PM_CONFIRMES && d.filtre)) PM_FAMILLE = h;
  document.getElementById("pt-onglets").addEventListener("click", (ev) => {
    const b = ev.target.closest("[data-pm]"); if (!b) return;
    PM_FAMILLE = b.getAttribute("data-pm");
    try { history.replaceState(null, "", `#${encodeURIComponent(PM_FAMILLE)}`); } catch (e) { /* ignoré */ }
    pmRendu();
  });
  pmRendu();
  const g = d.genere_le ? new Date(d.genere_le) : null;
  document.getElementById("maj").textContent = g && !Number.isNaN(g.getTime())
    ? `Dernière analyse : ${g.toLocaleDateString("fr-FR")} à ${g.toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" })}` : "";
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
    const lire = (u) => fetch(`${u}?_=${Date.now()}`).then((r) => (r.ok ? r.json() : null)).catch(() => null);
    Promise.all([lire(PM_PAGE_OPP ? "data/opportunites/pronostics.json" : PM_PAGE_ECART ? "data/ecart/pronostics.json" : PM_PAGE_SCN ? "data/scenarios/pronostics.json" : "data/moteurs/pronostics.json"), lire("data/renseignements/fotmob/page.json")])
      .then(([d, rens]) => {
        if (!d) throw new Error("données introuvables : la page n'a pas encore tourné");
        RENS = (rens && rens.matchs) || {};
        if (PM_PAGE_SCN || PM_PAGE_ECART || PM_PAGE_OPP) { SCN = d; PM_FAMILLE = "scenarios"; }
        pmAffiche(d);
      })
      .catch((e) => { document.getElementById("maj").textContent = "Erreur de chargement : " + e.message; console.error(e); });
  }
}
if (typeof module !== "undefined") module.exports = { pmCarte, pmMethode, pmChiffres, pmFiltre, pmPourquoi, horaire, pmMethodeScenarios, pmChiffresScenarios, pmMethodeEcart, pmChiffresEcart, pmMethodeOpp, pmChiffresOpp, pmMethodeConfirmes, pmChiffresConfirmes };

const PM_STYLE_SOURCES = `/* Cartes de résultats réels par source — page Pronostics des moteurs */
.om-sources-entete{margin:18px 0 9px}.om-sources-entete h2{margin:0;font-size:17px}.om-sources-entete p{margin:4px 0 0;font-size:12px;opacity:.72}
.om-sources-grille{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:9px;margin:0 0 14px}
.om-source-carte{min-width:0;padding:11px;border:1px solid var(--ax-ligne);border-top:3px solid var(--om-source);border-radius:13px;background:var(--ax-surface);box-shadow:0 3px 12px rgba(0,0,0,.045)}
.om-source-tete{display:flex;align-items:center;gap:8px;min-height:38px;font-size:12px;line-height:1.25}.om-source-tete b{overflow-wrap:anywhere}
.om-source-icone{display:grid;place-items:center;flex:0 0 34px;width:34px;height:34px;border-radius:10px;background:color-mix(in srgb,var(--om-source) 14%,transparent);color:var(--om-source)}.om-source-icone svg{width:23px;height:23px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.om-source-mesure{display:flex;justify-content:space-between;gap:8px;margin:10px 0 8px}.om-source-mesure span{display:grid;align-content:start;min-width:0}.om-source-mesure strong{font-size:19px;line-height:1.1;font-variant-numeric:tabular-nums}.om-source-mesure small,.om-source-point small{font-size:10px;line-height:1.3;opacity:.68}.om-source-point{border-top:1px solid var(--ax-ligne);padding-top:7px;display:grid;gap:3px}.om-source-point b{font-size:11px;line-height:1.3;font-weight:650}
.om-etapes{display:grid;gap:8px;margin:12px 0}.om-etapes>div{display:flex;align-items:flex-start;gap:10px;padding:9px 10px;border:1px solid var(--ax-ligne);border-radius:11px;background:var(--ax-surface)}.om-etape-ico{display:grid;place-items:center;flex:0 0 27px;width:27px;height:27px;border-radius:50%;background:rgba(8,127,120,.13);color:#087F78;font-size:13px;font-weight:800}.om-etapes b,.om-etapes small{display:block}.om-etapes b{font-size:13px}.om-etapes small{font-size:11px;line-height:1.35;opacity:.72;margin-top:2px}
.theme-nuit .om-source-carte,.theme-nuit .om-etapes>div{background:var(--ax-surface)}
@media(max-width:360px){.om-sources-grille{gap:7px}.om-source-carte{padding:8px}.om-source-tete{font-size:11px}.om-source-mesure strong{font-size:17px}}`;
