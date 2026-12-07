// Page du moteur ÉLITES (onglets Tout, Victoire domicile, +1,5 buts, 1X −4,5 buts, 1X, −3,5 buts, X2) : lecture seule de data/elites/pronostics.json (écrit par `python -m moteur_elites.suivi`).
// Cartes construites exactement comme celles d'Analyse Verdict (onglet Catégories). Aucun calcul ici.
const EL_CLE_THEME = "archetype_theme_nuit";
let EL_DONNEES = null;
function elE(x) { return String(x == null ? "" : x).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])); }
function elPct(x, d = 0) { const n = Number(x); return x != null && Number.isFinite(n) ? (n * 100).toFixed(d).replace(".", ",") + " %" : "—"; }
function elNb(x, d = 2) { const n = Number(x); return x != null && Number.isFinite(n) ? n.toFixed(d).replace(".", ",") : "—"; }
function elSigne(x) { const n = Number(x); return x != null && Number.isFinite(n) ? (n >= 0 ? "+" : "−") + Math.abs(n).toFixed(2).replace(".", ",") : "—"; }
function elJourLong(iso) { if (!iso) return ""; const [a, m, j] = String(iso).split("-"); return `${j}/${m}/${a}`; }
function elTable(titre, note, entetes, lignes) {
  return `<div class="om-bloc"><div class="om-bloc-titre">${titre}</div>${note ? `<div class="om-info">${note}</div>` : ""}<div class="mp-table-zone"><table class="om-table"><tr>${entetes.map((e) => `<th>${e}</th>`).join("")}</tr>${lignes.join("")}</table></div></div>`;
}
let EL_PARAMS = null;
// ---------- Cartes : construites EXACTEMENT comme celles d'Analyse Verdict (archetype_verif.js : carte, ligne, tableau, derniers ; onglet Catégories) ----------
// Les données de carte (tableau des équipes, derniers matchs avec H2H, ligne de pari « réussi k sur n ») sont calculées par le code d'Analyse Verdict
// au moment du gel (moteur_elites/plus15.py) et lues ici telles quelles (fiche.vf, fiche.pari).
const fr = (x, d) => (x != null && Number.isFinite(Number(x)) ? Number(x).toFixed(d == null ? 2 : d).replace(".", ",") : "—");
const maj1 = (s) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : "");
function jourFr(iso) {
  const d = new Date(`${iso}T12:00:00`); if (Number.isNaN(d.getTime())) return iso || "";
  const t = d.toLocaleDateString("fr-FR", { weekday: "short", day: "numeric", month: "short" }).replace(/\./g, "").trim(); return t.charAt(0).toUpperCase() + t.slice(1);
}
function jourCourt(iso) {
  const d = new Date(`${iso}T12:00:00`); if (Number.isNaN(d.getTime())) return elE(iso || "");
  return elE(d.toLocaleDateString("fr-FR", { day: "numeric", month: "short" }).replace(/\./g, ""));
}
function horaire(ko) {           // UTC -> heure du Cameroun (UTC+1)
  const d = ko ? new Date(ko) : null; if (!d || Number.isNaN(d.getTime())) return { heure: "—", date: "" };
  const c = new Date(d.getTime() + 3600000); return { heure: c.toISOString().slice(11, 16).replace(":", "h"), date: jourFr(c.toISOString().slice(0, 10)) };
}
const EL_LIBELLES = { victoire_domicile: (f) => `${f.domicile} gagne`, plus_1_5: () => "Plus de 1,5 buts", dc_moins_4_5: (f) => `${f.domicile} ou nul et Moins de 4,5 buts`,
  double_chance_1x: (f) => `${f.domicile} ou nul`, moins_3_5: () => "Moins de 3,5 buts", double_chance_x2: (f) => `${f.exterieur} ou nul` };
// Marchés à règle de conditions (parametres.marches_regles) : marché BetPawa joué, et ce qui fait gagner le pari.
const EL_REGLES = {
  double_chance_1x: { nom: "1X", cote: "du handicap +0,5 domicile (même pari que la double chance 1X)", gagne: "l'équipe qui reçoit ne perd pas (victoire ou nul)" },
  moins_3_5: { nom: "−3,5 buts", cote: "du moins de 3,5 buts", gagne: "il y a 3 buts ou moins dans le match" },
  double_chance_x2: { nom: "X2", cote: "de la double chance X2", gagne: "l'équipe qui se déplace ne perd pas (victoire ou nul)" } };
function elRegleDe(marche) { const p = (EL_DONNEES && EL_DONNEES.parametres) || {}; return EL_REGLES[marche] && (p.marches_regles || {})[marche] ? p.marches_regles[marche] : null; }
function elEtudeRegle(marche) { const e = EL_DONNEES && EL_DONNEES.etude && EL_DONNEES.etude.marches_regles && EL_DONNEES.etude.marches_regles[marche]; return e && e.etapes ? e.etapes[e.etapes.length - 1] : null; }
function elMesure(k, v) {          // valeur d'une mesure : buts par match (2 décimales) ou part (en %)
  return ((EL_DONNEES && EL_DONNEES.mesures_en_buts) || []).includes(k) ? fr(v) : elPct(v);
}
function elCondition(k, op, s) {
  const lib = ((EL_DONNEES && EL_DONNEES.mesures) || {})[k] || k;
  return { lib, seuil: `${elMesure(k, s)} ${op === ">=" ? "ou plus" : "ou moins"}` };
}
function elPari(f) {             // ligne de pari au format d'Analyse Verdict ; la cote et le résultat sont ceux qu'Élites a gelés
  const p = { ...(f.pari || {}), libelle: (f.pari && f.pari.libelle) || EL_LIBELLES[f.marche](f), cote: f.cote };
  if (f.resultat) p.gagne = f.resultat === "WIN";
  return p;
}
function elLigne(p, fini) {
  const badge = fini && p.gagne != null ? `<span class="om-badge om-${p.gagne ? "WIN" : "LOSS"}">${p.gagne ? "GAGNÉ" : "PERDU"}</span>` : "";
  const R = Array.isArray(p.reussite_dom) && Array.isArray(p.reussite_ext), pct = R ? Math.round(Number(p.taux) * 100) : null;
  const sous = R ? `<small class="om-sous">Réussi ${p.reussite_dom[0]} sur ${p.reussite_dom[1]} (domicile) et ${p.reussite_ext[0]} sur ${p.reussite_ext[1]} (extérieur)${p.lecture_xg ? " · " + elE(maj1(p.lecture_xg)) : ""}</small>` : "";
  return `<div class="vf-pari"><div class="om-ligne"><span>${elE(p.libelle)}${sous}</span>` +
    `<span class="vf-droite"><span class="om-cote">Cote ${fr(p.cote)}</span> ${badge}</span></div>` +
    (R ? `<div class="vf-taux"><div class="om-jauge"><i style="width:${pct}%"></i></div><span>${pct} %</span></div>` : "") + `</div>`;
}
const bornes = (c) => (c.bas != null && c.haut != null ? `entre ${fr(c.bas)} et ${fr(c.haut)}` : c.bas != null ? `à partir de ${fr(c.bas)}` : `sous ${fr(c.haut)}`);
function elEtudeVD() { const e = EL_DONNEES && EL_DONNEES.etude; return e && e.etapes ? e.etapes[e.etapes.length - 1] : null; }
function elEtude1x45() { const e = EL_DONNEES && EL_DONNEES.etude && EL_DONNEES.etude.un_x_moins45; return e && e.etapes ? e.etapes[e.etapes.length - 1] : null; }
function elTauxEtude(marche) {   // réussite de l'étude de chaque marché : ordonne les marchés d'une carte, du plus sûr au moins sûr
  const x = marche === "victoire_domicile" ? elEtudeVD() : marche === "dc_moins_4_5" ? elEtude1x45() : EL_REGLES[marche] ? elEtudeRegle(marche) : EL_DONNEES && EL_DONNEES.etude_plus15 && EL_DONNEES.etude_plus15.avec_cote;
  return x ? Number(x.reussite) : 0;
}
function elPhrase(f) {           // la règle remplie, en une phrase (même présentation que l'onglet Catégories)
  const p = EL_PARAMS || {}, c = f.dom || {};
  if (f.marche === "plus_1_5") {
    const C = (f.pari && f.pari.categorie) || f.categorie; if (!C) return "";
    return `<div class="om-info">Ce match tombe dans un intervalle retenu (seuil ${elE(Math.round(C.seuil * 100))} % pour ce marché) : ${(C.conditions || []).map((k) => `${elE(k.libelle)} <b>${fr(k.valeur)}</b> (${bornes(k)})`).join(" ; ")}. ` +
      `Dans cet intervalle, matchs jamais vus : <b>${elE((C.vus || [])[0])}</b> réussis sur <b>${elE((C.vus || [])[1])}</b> (${C.taux_vu == null ? "—" : Math.round(C.taux_vu * 100) + " %"}, borne basse ${C.marge == null ? "—" : Math.round(C.marge * 100) + " %"}).</div>`;
  }
  const etude = (x, n) => (x ? ` Dans l'étude sur 5 saisons, ${n} : <b>${elE(x.gagnes)}</b> réussis sur <b>${elE(x.n)}</b> (${Math.round(x.reussite * 100)} %).` : "");
  const q = elRegleDe(f.marche);
  if (q) {
    const mes = f.mesures || {}, R = EL_REGLES[f.marche];
    const conds = q.conditions.map(([k, op, s]) => { const c = elCondition(k, op, s); return `${elE(c.lib)} <b>${mes[k] == null ? "—" : elMesure(k, mes[k])}</b> (${c.seuil})`; });
    return `<div class="om-info">Ce match remplit la règle Élites ${elE(R.nom)} : ${conds.join(" ; ")} ; cote BetPawa ${elE(R.cote)} <b>${fr(f.cote)}</b> (entre ${fr(q.cote_min)} et ${fr(q.cote_max)}).` +
      `${etude(elEtudeRegle(f.marche), R.nom)}${q.test ? ` Sur des saisons non utilisées pour choisir la règle : <b>${elPct(q.test[0])}</b> et <b>${elPct(q.test[1])}</b>.` : ""}</div>`;
  }
  if (f.marche === "dc_moins_4_5") {
    const r = p.un_x_moins45 || {}, x = f.ext || {};
    return `<div class="om-info">Ce match remplit la règle Élites du combiné : écart de buts encaissés <b>${elSigne(f.ecart_encaisses)}</b> (${elSigne(r.ecart_encaisses_max)} ou moins) ; ` +
      `${elE(f.domicile)} gagne chez lui <b>${elPct(c.victoires)}</b> (${elPct(r.victoires_domicile_min)} ou plus), y encaisse <b>${fr(c.encaisses)}</b> but par match (${fr(r.encaisses_domicile_max)} ou moins) et y marque <b>${fr(c.marques)}</b> buts par match (${fr(r.marques_domicile_max)} ou moins) ; ` +
      `moyenne de buts des deux équipes <b>${fr(f.moyenne_buts)}</b> (${fr(r.moyenne_buts_max)} ou moins) ; cote de la victoire à domicile <b>${fr(f.cote_domicile)}</b> (sous ${fr(r.cote_domicile_max_exclue)}) ; ` +
      `cote du plus de 2,5 buts <b>${fr(f.cote_plus_2_5)}</b> (${fr(r.cote_plus_2_5_min)} ou plus) ; cote du combiné <b>${fr(f.cote)}</b> (${fr(r.cote_combine_min)} ou plus).${etude(elEtude1x45(), "1X et moins de 4,5")}</div>`;
  }
  const base = `écart de buts marqués <b>${elSigne(f.ecart_marques)}</b> (à partir de ${elSigne(p.ecart_marques_min)}) ; écart de buts encaissés <b>${elSigne(f.ecart_encaisses)}</b> (${elSigne(p.ecart_encaisses_max)} ou moins) ; ` +
    `${elE(f.domicile)} gagne chez lui <b>${elPct(c.victoires)}</b> (${elPct(p.victoires_domicile_min)} ou plus) ; cote de la victoire à domicile <b>${fr(f.cote)}</b> (sous ${fr(p.cote_max_exclue)})`;
  return `<div class="om-info">Ce match remplit la règle Élites de la victoire à domicile : ${base}.${etude(elEtudeVD(), "victoire à domicile")}</div>`;
}
function elResume(m, L) {        // carte repliée : les marchés retenus (bandeau), la règle du plus sûr, sa ligne de pari
  const fini = m.statut === "termine", P = L.map(elPari), p = P[0];
  const badge = (q) => (fini && q.gagne != null ? ` <span class="om-badge om-${q.gagne ? "WIN" : "LOSS"}">${q.gagne ? "GAGNÉ" : "PERDU"}</span>` : "");
  const bandeau = `<div class="vf-cat-marches" role="list" aria-label="Marchés retenus pour ce match">${P.map((q) => `<span class="vf-cat-chip" role="listitem"><span class="vf-cat-nom">${elE(q.libelle)}</span><span class="vf-cat-cote">Cote ${fr(q.cote)}</span>${badge(q)}</span>`).join("")}</div>`;
  return bandeau + elPhrase(L[0]) + `<div class="om-bloc vf-famille vf-meilleur"><div class="om-bloc-titre">Marché le plus sûr d'Élites</div>${elLigne(p, fini)}</div>`;
}
function elListes(m, L) {        // carte dépliée : tous les marchés retenus du match, du plus sûr au moins sûr
  return L.length > 1 ? `<div class="om-bloc vf-famille"><div class="om-bloc-titre">Marchés retenus par Élites (${L.length}) · du plus sûr au moins sûr</div>${L.map((f) => elLigne(elPari(f), m.statut === "termine") + elPhrase(f)).join("")}</div>` : "";
}
function tableau(m) {
  const q = m.equipes; if (!q) return "";
  const d = q.dom || {}, x = q.ext || {}, c = q.championnat || {};
  const estime = m.xg_source === "estimé", ap = (q, v) => (v == null ? "—" : (q.xg_est ? "≈ " : "") + fr(v));
  const xgChamp = c.xg != null ? (c.xg_est ? "≈ " : "") + fr(c.xg) : "—";
  const signe = (q) => (q.ecart_xg == null ? "—" : (q.xg_est ? "≈ " : "") + (q.ecart_xg >= 0 ? "+" : "−") + fr(Math.abs(q.ecart_xg)));
  let h = `<div class="om-bloc"><div class="om-bloc-titre">Les deux équipes (saison entière, ${elE(d.n ?? "—")} et ${elE(x.n ?? "—")} matchs)</div><table class="om-table"><tr><th></th><th>${elE(m.domicile)}</th><th>${elE(m.exterieur)}</th><th>Moyenne du championnat</th></tr>` +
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
    return `<li class="om-dm" data-date="${elE(x.date)}"><span class="om-dm-date">${jourCourt(x.date)}</span><span class="om-dm-adv">${elE(x.adv || "Adversaire inconnu")}</span><span class="om-dm-score">${score}</span><span class="om-dm-res ${cls}">${lettre}</span></li>`;
  }).join("");
  const panneau = (l, vide) => {
    const moy = (k) => (l.length ? l.reduce((s, x) => s + Number(x[k] || 0), 0) / l.length : NaN);
    return l.length ? `<div class="om-dm-puces"><span>Marque <b>${fr(moy("marques"), 1)}</b></span><span>Encaisse <b>${fr(moy("encaisses"), 1)}</b></span><span>${l.length} match${l.length > 1 ? "s" : ""}</span></div><ul class="om-dm-liste">${lignes(l)}</ul>` : `<p class="om-vide">${vide}</p>`;
  };
  const eq = (nom, defaut, ens) => `<div class="om-dm-eq"><div class="om-dm-tete"><span class="om-dm-nom">${elE(nom)}</span></div>` +
    `<div class="om-onglets" role="tablist">${ONGLETS_DM.map(([k, t]) => `<button type="button" class="om-onglet${k === defaut ? " om-onglet-actif" : ""}" role="tab" aria-selected="${k === defaut}" data-onglet="${k}">${t}</button>`).join("")}</div>` +
    ONGLETS_DM.map(([k]) => `<div class="om-dm-panneau" data-panneau="${k}"${k === defaut ? "" : " hidden"}>${panneau(ens[k], k === "h2h" ? "Aucune confrontation trouvée dans les données." : "Matchs indisponibles.")}</div>`).join("") + `</div>`;
  const li = (liste, dom) => liste.map((x) => ({ date: x.date, adv: x.adversaire, marques: x.marques, encaisses: x.encaisses, dom }));
  const h2h = L("h2h");
  const ensDom = { dom: li(L("dom"), true), ext: li(L("dom_ext"), false), h2h: h2h.map((x) => ({ date: x.date, adv: m.exterieur, marques: x.marques, encaisses: x.encaisses, dom: x.domicile })) };
  const ensExt = { dom: li(L("ext_dom"), true), ext: li(L("ext"), false), h2h: h2h.map((x) => ({ date: x.date, adv: m.domicile, marques: x.encaisses, encaisses: x.marques, dom: !x.domicile })) };
  return `<div class="om-bloc"><div class="om-bloc-titre">Derniers matchs</div><div class="om-dm-grille">${eq(m.domicile, "dom", ensDom)}${eq(m.exterieur, "ext", ensExt)}</div></div>`;
}
function elMatch(L) {            // le « match » d'Analyse Verdict, reconstruit à partir des fiches gelées d'Élites (vf = carte d'Analyse Verdict)
  const f = L[0], vf = (L.find((x) => x.vf) || {}).vf || {}, avec = L.find((x) => x.score);
  return { domicile: f.domicile, exterieur: f.exterieur, competition: f.competition, coup_d_envoi_utc: f.coup_d_envoi_utc,
    statut: avec ? "termine" : EL_DONNEES && L.some((x) => (EL_DONNEES.en_cours || []).includes(x)) ? "en_cours_ou_resultat_attendu" : "a_venir",
    resultat: avec ? { buts_dom: avec.score[0], buts_ext: avec.score[1] } : null,
    equipes: vf.equipes, buts_attendus: vf.buts_attendus, xg_source: vf.xg_source, derniers_matchs: vf.derniers_matchs || (f.derniers_matchs || f.derniers || {}) };
}
function elCarte(groupe) {
  const L = (Array.isArray(groupe) ? groupe : [groupe]).slice().sort((a, b) => elTauxEtude(b.marche) - elTauxEtude(a.marche));
  const m = elMatch(L), h = horaire(m.coup_d_envoi_utc), fin = m.statut === "termine" && m.resultat;
  const section = document.createElement("section"); section.className = "ax-carte ax-replie"; section.setAttribute("aria-expanded", "false");
  let corps = elResume(m, L); if (m.statut === "en_cours_ou_resultat_attendu") corps += `<div class="om-info">Coup d'envoi passé : résultat pas encore enregistré.</div>`;
  section.innerHTML = `<div class="ax-match"><div class="ax-ligne-match"><span class="ax-equipe ax-dom">${elE(m.domicile)}</span><div class="ax-horaire"><strong>${fin ? elE(m.resultat.buts_dom + " - " + m.resultat.buts_ext) : elE(h.heure)}</strong><span>${elE(h.date)}</span></div><span class="ax-equipe ax-ext">${elE(m.exterieur)}</span></div>` +
    `<div class="ax-match-bas"><p class="ax-competition">${elE(String(m.competition || "").replace(/\s+/g, " ").trim())}</p><div class="ax-actions-tete"></div></div></div>` +
    `<div class="om-corps">${corps}</div><details class="ax-details" open><summary class="ax-summary-cache" tabindex="-1">Détails</summary><div class="ax-details-corps">${elListes(m, L)}${tableau(m)}${derniers(m)}</div></details>`;
  section.addEventListener("click", (ev2) => {
    const bo = ev2.target.closest(".om-onglet");
    if (bo) {
      const eq = bo.closest(".om-dm-eq");
      eq.querySelectorAll(".om-onglet").forEach((x) => { x.classList.toggle("om-onglet-actif", x === bo); x.setAttribute("aria-selected", String(x === bo)); });
      eq.querySelectorAll(".om-dm-panneau").forEach((x) => { x.hidden = x.dataset.panneau !== bo.dataset.onglet; });
      return;
    }
    if (ev2.target.closest("button, a, summary")) return;
    const sel = window.getSelection && window.getSelection(); if (sel && String(sel).length) return;
    const avant = section.getBoundingClientRect().top, replie = !section.classList.contains("ax-replie");
    section.classList.toggle("ax-replie", replie); section.setAttribute("aria-expanded", String(!replie));
    const apres = section.getBoundingClientRect().top; if (Math.abs(apres - avant) > 1) window.scrollBy(0, apres - avant);
  });
  return section;
}
// Onglets : « tout » = une carte par match (un bandeau par marché retenu) ; sinon une carte par match pour le seul marché de l'onglet.
let EL_ONGLET = "tout";
function elGroupes(liste, onglet) {
  const L = (liste || []).filter((f) => onglet === "tout" || f.marche === onglet), g = new Map();
  L.forEach((f) => { const k = f.match_id; if (!g.has(k)) g.set(k, []); g.get(k).push(f); });
  return [...g.values()];
}
function elBarre(d) {
  const n = (o) => elGroupes(d.a_venir, o).length;
  return `<div class="om-onglets el-onglets" role="tablist">${(d.onglets || []).map((o) => `<button type="button" class="om-onglet${o.cle === EL_ONGLET ? " om-onglet-actif" : ""}" role="tab" aria-selected="${o.cle === EL_ONGLET}" data-el="${elE(o.cle)}">${elE(o.titre)} <small>${n(o.cle)}</small></button>`).join("")}</div>`;
}
function elListe(id, liste, vide) {
  const el = document.getElementById(id); if (!el) return;
  el.innerHTML = "";
  if (liste && liste.length) liste.forEach((g) => el.appendChild(elCarte(g)));
  else el.innerHTML = `<p class="om-vide">${elE(vide)}</p>`;
}
function elRegleVD(p) {
  return `<ul class="el-regle"><li>l'équipe à domicile marque au moins <b>${elSigne(p.ecart_marques_min)}</b> but de plus par match que la visiteuse ;</li>` +
    `<li>elle encaisse au moins <b>${elNb(Math.abs(p.ecart_encaisses_max))}</b> but de moins par match ;</li>` +
    `<li>elle gagne au moins <b>${elPct(p.victoires_domicile_min)}</b> de ses matchs à domicile ;</li><li>la cote BetPawa est <b>sous ${elNb(p.cote_max_exclue)}</b>.</li></ul>`;
}
const EL_REGLE_P15 = `<ul class="el-regle"><li>même sélection que l'onglet <b>Catégories</b> d'Analyse Verdict pour le plus de 1,5 buts (saison en cours, matchs avant celui-ci) ;</li>` +
  `<li>chaque équipe a joué <b>au moins 5 matchs</b> à son lieu (le domicile chez lui, l'extérieur dehors) ;</li>` +
  `<li>l'équipe à domicile a marqué <b>2 buts ou plus</b> dans au moins <b>47 %</b> de ses matchs à domicile (3 sur 5, 3 sur 6, 4 sur 7, 4 sur 8) ;</li>` +
  `<li>l'équipe à l'extérieur a marqué <b>2 buts ou plus</b> dans au moins <b>44 %</b> de ses matchs à l'extérieur (3 sur 5, 3 sur 6, 4 sur 7, 4 sur 8, 4 sur 9) ;</li>` +
  `<li>l'équipe à domicile encaisse en moyenne <b>0,86 but ou plus</b> par match à domicile ;</li>` +
  `<li>l'équipe à l'extérieur encaisse en moyenne <b>1 but ou plus</b> par match à l'extérieur ;</li>` +
  `<li>la cote BetPawa est de <b>1,24 ou plus</b>.</li></ul>`;
function elRegle1x45(p) {
  const r = p.un_x_moins45 || {};
  return `<ul class="el-regle"><li>l'équipe qui reçoit encaisse au moins <b>${fr(Math.abs(r.ecart_encaisses_max))}</b> but de moins par match que la visiteuse, et au plus <b>${fr(r.encaisses_domicile_max)}</b> but par match chez elle ;</li>` +
    `<li>elle gagne au moins <b>${elPct(r.victoires_domicile_min)}</b> de ses matchs à domicile, sans trop marquer : <b>${fr(r.marques_domicile_max)} buts ou moins</b> par match chez elle ;</li>` +
    `<li>les matchs des deux équipes (chacune à son lieu) font en moyenne <b>${fr(r.moyenne_buts_max)} buts ou moins</b> ;</li>` +
    `<li>cote BetPawa de la victoire à domicile <b>sous ${fr(r.cote_domicile_max_exclue)}</b> et du plus de 2,5 buts <b>${fr(r.cote_plus_2_5_min)} ou plus</b> ;</li><li>la cote BetPawa du <b>combiné</b> est de <b>${fr(r.cote_combine_min)} ou plus</b>.</li></ul>` +
    `<p>Gagné si l'équipe qui reçoit ne perd pas <b>et</b> s'il y a 4 buts ou moins.</p>`;
}
function elRegleCond(marche) {
  const q = elRegleDe(marche), R = EL_REGLES[marche];
  if (!q) return "";
  return `<ul class="el-regle">${q.conditions.map(([k, op, s]) => { const c = elCondition(k, op, s); return `<li>${elE(c.lib)} : <b>${elE(c.seuil)}</b> (12 derniers matchs au même lieu, 5 au moins) ;</li>`; }).join("")}` +
    `<li>la cote BetPawa ${elE(R.cote)} est <b>entre ${fr(q.cote_min)} et ${fr(q.cote_max)}</b> (sans cote, pas de pari).</li></ul><p>Gagné si ${elE(R.gagne)}.</p>`;
}
function elVerdict(d) {
  const n = elGroupes(d.a_venir, EL_ONGLET).length, p = d.parametres || {};
  const regle = EL_ONGLET === "victoire_domicile" ? `<p>La règle :</p>${elRegleVD(p)}` : EL_ONGLET === "plus_1_5" ? `<p>La règle :</p>${EL_REGLE_P15}`
    : EL_ONGLET === "dc_moins_4_5" ? `<p>La règle :</p>${elRegle1x45(p)}` : EL_REGLES[EL_ONGLET] ? `<p>La règle :</p>${elRegleCond(EL_ONGLET)}`
    : `<p><b>Victoire domicile</b> :</p>${elRegleVD(p)}<p><b>+1,5 buts</b> :</p>${EL_REGLE_P15}<p><b>1X −4,5 buts</b> :</p>${elRegle1x45(p)}` +
      Object.keys(EL_REGLES).filter((k) => elRegleDe(k)).map((k) => `<p><b>${elE(EL_REGLES[k].nom)}</b> :</p>${elRegleCond(k)}`).join("");
  if (n) return `<div class="mp-verdict mp-ok"><b class="mp-gros">${n} match${n > 1 ? "s" : ""} retenu${n > 1 ? "s" : ""}</b>${regle}</div>`;
  return `<div class="mp-verdict"><b class="mp-gros">Aucun match retenu pour l'instant</b><p>Le moteur est rare par construction.</p>${regle}</div>`;
}
function elChiffres(d) {
  const B = d.bilan || {}, e = d.etude, e15 = d.etude_plus15, blocs = [], O = EL_ONGLET;
  const lignes = [["tout", "Tous les marchés"], ["victoire_domicile", "Victoire domicile"], ["plus_1_5", "+1,5 buts"], ["dc_moins_4_5", "1X −4,5 buts"], ["double_chance_1x", "1X"], ["moins_3_5", "−3,5 buts"], ["double_chance_x2", "X2"]].filter(([k]) => O === "tout" || k === O);
  const avec = lignes.filter(([k]) => B[k] && B[k].matchs > 0);
  if (avec.length) {
    const du = avec.map(([k]) => B[k].du).sort()[0], au = avec.map(([k]) => B[k].au).sort().slice(-1)[0];
    blocs.push(elTable("Résultats réels d'Élites", `Pronostics enregistrés avant le coup d'envoi, matchs terminés (${elE(elJourLong(du))} → ${elE(elJourLong(au))}).`,
      ["Marché", "Pronostics", "Gagnés", "Réussite", "Cote moyenne"],
      avec.map(([k, t]) => `<tr${k === "tout" ? ' class="el-fort"' : ""}><td style="text-align:left">${t}</td><td>${B[k].matchs}</td><td>${B[k].gagnes}</td><td>${elPct(B[k].reussite, 1)}</td><td>${elNb(B[k].cote_moyenne)}</td></tr>`)));
  } else {
    blocs.push(`<div class="om-bloc"><div class="om-bloc-titre">Résultats réels d'Élites</div><div class="om-info">Aucun match terminé avec un pronostic enregistré à l'avance pour l'instant.</div></div>`);
  }
  if (e && (O === "tout" || O === "victoire_domicile")) {
    const nb = e.etapes.length;
    blocs.push(elTable(`Victoire domicile : étude sur 5 saisons (${elE(elJourLong(e.du))} → ${elE(elJourLong(e.au))})`,
      `${e.divisions} championnats européens (Football-Data). Matchs rejoués après coup : ce n'est pas un résultat réel. Environ ${e.par_saison_moyenne} matchs retenus par saison ; pire série : ${e.pire_serie_echecs} échecs d'affilée.`,
      ["Règle", "Matchs", "Victoire à domicile"],
      e.etapes.map((x, i) => `<tr${i === nb - 1 ? ' class="el-fort"' : ""}><td style="text-align:left">${elE(x.regle)}</td><td>${x.n}</td><td>${elPct(x.reussite, 1)}</td></tr>`)));
    if (O === "victoire_domicile") {
      blocs.push(elTable("Victoire domicile : réussite par saison", "", ["Saison", "Matchs", "Réussite"],
        e.par_saison.map((x) => `<tr><td>${elE(x.saison.slice(0, 2))}-${elE(x.saison.slice(2))}</td><td>${x.n}</td><td>${elPct(x.reussite, 1)}</td></tr>`)));
      blocs.push(elTable("Victoire domicile : réussite par championnat", "Championnats avec 20 matchs retenus ou plus.", ["Championnat", "Matchs", "Réussite"],
        e.par_championnat.map((x) => `<tr><td style="text-align:left">${elE(x.nom)}</td><td>${x.n}</td><td>${elPct(x.reussite, 1)}</td></tr>`)));
      blocs.push(`<div class="om-bloc"><div class="om-info">${(e.avertissements || []).map(elE).join("<br>")}</div></div>`);
    }
  }
  const combine = (x, cle, nom, perdus, test) => {
    if (!x || !(O === "tout" || O === cle)) return;
    const nb = x.etapes.length;
    blocs.push(elTable(`${nom} : étude sur 5 saisons (${elE(elJourLong(e.du))} → ${elE(elJourLong(e.au))})`,
      `Mêmes matchs que l'étude de la victoire à domicile (${e.divisions} championnats européens, Football-Data), rejoués après coup : ce n'est pas un résultat réel. Environ ${x.par_saison_moyenne} matchs retenus par saison ; pire série : ${x.pire_serie_echecs} échecs d'affilée.`,
      ["Règle", "Matchs", "Réussi"],
      x.etapes.map((y, i) => `<tr${i === nb - 1 ? ' class="el-fort"' : ""}><td style="text-align:left">${elE(y.regle)}</td><td>${y.n}</td><td>${elPct(y.reussite, 1)}</td></tr>`)));
    if (O !== cle) return;
    const note = test ? `Règle choisie sur les 5 saisons. Recherche refaite deux fois, sur 3 saisons, puis testée sur les 2 autres : <b>${elPct(test[0], 1)}</b> (21-24 → 24-26) et <b>${elPct(test[1], 1)}</b> (23-26 → 21-23). C'est le taux à attendre.`
      : `Saisons 21-22 à 23-24 : ${elPct(x.choix.reussite, 1)} sur ${x.choix.n} ; 24-25 et 25-26 : ${elPct(x.verification.reussite, 1)} sur ${x.verification.n}.`;
    blocs.push(elTable(`${nom} : réussite par saison`, note, ["Saison", "Matchs", "Réussite"],
      x.par_saison.map((y) => `<tr><td>${elE(y.saison.slice(0, 2))}-${elE(y.saison.slice(2))}</td><td>${y.n}</td><td>${elPct(y.reussite, 1)}</td></tr>`)));
    blocs.push(elTable(`${nom} : réussite par championnat`, "Championnats avec 20 matchs retenus ou plus.", ["Championnat", "Matchs", "Réussite"],
      x.par_championnat.map((y) => `<tr><td style="text-align:left">${elE(y.nom)}</td><td>${y.n}</td><td>${elPct(y.reussite, 1)}</td></tr>`)));
    blocs.push(`<div class="om-bloc"><div class="om-info">Matchs perdus de l'étude : ${perdus(x.issues_perdues || {})}.<br>Cotes : moyenne du marché (Football-Data), pas BetPawa. Championnats européens seulement.</div></div>`);
  };
  combine(e && e.un_x_moins45, "dc_moins_4_5", "1X −4,5 buts", (pp) => `${pp.defaite} défaites de l'équipe qui reçoit, ${pp.cinq_buts} matchs à 5 buts ou plus`);
  for (const k of Object.keys(EL_REGLES)) {
    const x = e && e.marches_regles && e.marches_regles[k], q = elRegleDe(k);
    if (x && q) combine(x, k, EL_REGLES[k].nom, () => `scores les plus fréquents ${(x.scores_perdus || []).map(([s, n]) => `${s} (${n})`).join(", ") || "—"}`, q.test);
  }
  if (e15 && (O === "tout" || O === "plus_1_5")) {
    const l = (e15.periodes || []).map((x) => `<tr><td style="text-align:left">${elE(x.periode)}</td><td>${x.n}</td><td>${elPct(x.reussite, 1)}</td></tr>`);
    if (e15.avec_cote) l.push(`<tr class="el-fort"><td style="text-align:left">Avec la cote 1,24 ou plus</td><td>${e15.avec_cote.n}</td><td>${elPct(e15.avec_cote.reussite, 1)}</td></tr>`);
    blocs.push(elTable("+1,5 buts : étude de l'onglet Catégories", `Seuil du marché : ${elPct(e15.seuil)}. Chiffres de l'étude d'Analyse Verdict (docs/CATEGORIES_INTERVALLES.md), pas un résultat réel d'Élites.`,
      ["Période", "Matchs", "Plus de 1,5 réussi"], l));
  }
  return blocs.join("<br>");
}
function elRendu() {
  const d = EL_DONNEES;
  document.getElementById("el-onglets").innerHTML = elBarre(d);
  document.getElementById("el-verdict").innerHTML = elVerdict(d);
  elListe("el-avenir", elGroupes(d.a_venir, EL_ONGLET), "Aucun match à venir pour cet onglet.");
  elListe("el-encours", elGroupes(d.en_cours, EL_ONGLET), "Aucun match en cours.");
  elListe("el-regles", elGroupes(d.reglees, EL_ONGLET), "Aucun pronostic réglé ces 7 derniers jours.");
  document.getElementById("el-chiffres").innerHTML = elChiffres(d);
}
function elAffiche(d) {
  EL_DONNEES = d; EL_PARAMS = d.parametres || null;
  const voulu = (location.hash || "").slice(1);
  if ((d.onglets || []).some((o) => o.cle === voulu)) EL_ONGLET = voulu;
  document.getElementById("el-onglets").addEventListener("click", (ev) => {
    const b = ev.target.closest("[data-el]"); if (!b) return;
    EL_ONGLET = b.getAttribute("data-el");
    try { history.replaceState(null, "", "#" + EL_ONGLET); } catch (e) { /* ignoré */ }
    elRendu();
  });
  elRendu();
  const g = d.genere_le ? new Date(d.genere_le) : null;
  document.getElementById("maj").textContent = g && !Number.isNaN(g.getTime())
    ? `Dernière analyse du moteur Élites : ${g.toLocaleDateString("fr-FR")} à ${g.toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" })}` : "";
}
function elTheme() {
  const bouton = document.getElementById("ax-bouton-theme"); if (!bouton) return;
  const applique = (nuit) => {
    document.body.classList.toggle("theme-nuit", nuit);
    bouton.textContent = nuit ? "☀" : "☾";
    bouton.setAttribute("aria-label", nuit ? "Activer le mode clair" : "Activer le mode nuit");
  };
  let nuit = false;
  try { nuit = localStorage.getItem(EL_CLE_THEME) === "1"; } catch (e) { /* stockage indisponible */ }
  applique(nuit);
  bouton.addEventListener("click", () => {
    const suivant = !document.body.classList.contains("theme-nuit");
    try { localStorage.setItem(EL_CLE_THEME, suivant ? "1" : "0"); } catch (e) { /* ignoré */ }
    applique(suivant);
  });
}
if (typeof document !== "undefined") {
  elTheme();
  if (document.getElementById("el-avenir")) {
    fetch(`data/elites/pronostics.json?_=${Date.now()}`)
      .then((r) => { if (!r.ok) throw new Error(`données Élites introuvables (${r.status}) : le moteur n'a pas encore tourné`); return r.json(); })
      .then(elAffiche)
      .catch((e) => { document.getElementById("maj").textContent = "Erreur de chargement : " + e.message; console.error(e); });
  }
}
if (typeof module !== "undefined") module.exports = { elCarte, elVerdict, elChiffres, elLigne, horaire, elGroupes };
