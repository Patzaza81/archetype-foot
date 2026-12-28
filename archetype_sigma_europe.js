// Onglet « Sigma Europe » du moteur Europe (pronostics_europe.html#sigma), coupes d'Europe (onglets Tout, Ligue des champions, Ligue Europa, Ligue Conférence) : lecture seule de data/sigma_europe/pronostics.json
// (écrit par `python -m moteur_sigma_europe.suivi`). Cartes construites comme celles d'Analyse Verdict (archetype_verif.js) ; aucun calcul ici.
const SG_CLE_THEME = "archetype_theme_nuit";
let SG_DONNEES = null;
let SG_ONGLET = "tout";
function sgE(x) { return String(x == null ? "" : x).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])); }
function sgPct(x, d = 0) { const n = Number(x); return x != null && Number.isFinite(n) ? (n * 100).toFixed(d).replace(".", ",") + " %" : "—"; }
const fr = (x, d) => (x != null && Number.isFinite(Number(x)) ? Number(x).toFixed(d == null ? 2 : d).replace(".", ",") : "—");
const maj1 = (s) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : "");
function sgJourLong(iso) { if (!iso) return ""; const [a, m, j] = String(iso).split("-"); return `${j}/${m}/${a}`; }
function sgTable(titre, note, entetes, lignes) {
  return `<div class="om-bloc"><div class="om-bloc-titre">${titre}</div>${note ? `<div class="om-info">${note}</div>` : ""}<div class="mp-table-zone"><table class="om-table"><tr>${entetes.map((e) => `<th>${e}</th>`).join("")}</tr>${lignes.join("")}</table></div></div>`;
}
function jourFr(iso) {
  const d = new Date(`${iso}T12:00:00`); if (Number.isNaN(d.getTime())) return iso || "";
  const t = d.toLocaleDateString("fr-FR", { weekday: "short", day: "numeric", month: "short" }).replace(/\./g, "").trim(); return t.charAt(0).toUpperCase() + t.slice(1);
}
function jourCourt(iso) {
  const d = new Date(`${iso}T12:00:00`); if (Number.isNaN(d.getTime())) return sgE(iso || "");
  return sgE(d.toLocaleDateString("fr-FR", { day: "numeric", month: "short" }).replace(/\./g, ""));
}
function horaire(ko) {           // UTC -> heure du Cameroun (UTC+1)
  const d = ko ? new Date(ko) : null; if (!d || Number.isNaN(d.getTime())) return { heure: "—", date: "" };
  const c = new Date(d.getTime() + 3600000); return { heure: c.toISOString().slice(11, 16).replace(":", "h"), date: jourFr(c.toISOString().slice(0, 10)) };
}
// ---------- Mesures et conditions ----------
function sgMesure(k, v) { return ((SG_DONNEES && SG_DONNEES.mesures_en_buts) || []).includes(k) ? (Number(v) < 0 ? "−" + fr(-v) : fr(v)) : sgPct(v); }
function sgCondition(k, op, s) {
  const lib = ((SG_DONNEES && SG_DONNEES.mesures) || {})[k] || k;
  return { lib, seuil: `${sgMesure(k, s)} ${op === ">=" ? "ou plus" : "ou moins"}` };
}
const sgRegles = () => ((SG_DONNEES && SG_DONNEES.parametres && SG_DONNEES.parametres.regles) || []);
// ---------- Cartes (format d'Analyse Verdict) ----------
function sgLigne(f, fini) {
  const g = f.resultat ? f.resultat === "WIN" : null;
  const badge = fini && g != null ? `<span class="om-badge om-${g ? "WIN" : "LOSS"}">${g ? "GAGNÉ" : "PERDU"}</span>` : "";
  const E = Array.isArray(f.etude) ? f.etude : null, A = Array.isArray(f.archive) ? f.archive : null;
  const pct = E && E[1] ? Math.round((E[0] / E[1]) * 100) : null;
  const sous = f.source === "moteur_europe" && A ? `<small class="om-sous">Règle 2 (moteur Europe) : réussie ${A[0]} fois sur ${A[1]} avec les vraies cotes BetPawa (coupes d'Europe 2026-27)${E ? ` ; ${E[0]} sur ${E[1]} rejouée sur les coupes d'Europe 2006-2026` : ""}</small>`
    : E ? `<small class="om-sous">${A ? `Réussi ${A[0]} fois sur ${A[1]} avec les vraies cotes BetPawa (coupes d'Europe 2026-27) ; ` : ""}${E[0]} sur ${E[1]} dans l'historique des coupes d'Europe 2016-2026</small>` : "";
  return `<div class="vf-pari"><div class="om-ligne"><span>${sgE(f.libelle || f.marche)}${sous}</span>` +
    `<span class="vf-droite"><span class="om-cote">Cote ${fr(f.cote)}</span> ${badge}</span></div>` +
    (pct != null ? `<div class="vf-taux"><div class="om-jauge"><i style="width:${pct}%"></i></div><span>${pct} %</span></div>` : "") + `</div>`;
}
function sgPhrase(f) {           // la règle remplie, en une phrase (même présentation qu'Élites et l'onglet Catégories)
  const mes = f.mesures || {};
  if (f.source === "moteur_europe") return `<div class="om-info">Règle 2 : le « pas de match nul » n'est pas dans sa fenêtre de cote, alors Sigma Europe prend le pari le plus probable du <b>moteur Europe</b> ` +
    `(6 derniers matchs européens de chaque club pour 70 %, 6 derniers de championnat pour 30 %, au même lieu) : <b>${sgPct(f.proba)}</b> (seuil ${sgPct(f.proba_min)}), cote BetPawa <b>${fr(f.cote)}</b> (entre ${fr(f.cote_min)} et ${fr(f.cote_max)}).</div>`;
  if (!(f.conditions || []).length) return `<div class="om-info">Coupe d'Europe, cote BetPawa du « pas de match nul » <b>${fr(f.cote)}</b> (entre ${fr(f.cote_min)} et ${fr(f.cote_max)}). ` +
    `À niveau d'équipes égal, les coupes d'Europe font moins de nuls que les championnats ; BetPawa cote le nul comme en championnat.</div>`;
  const conds = (f.conditions || []).map(([k, op, s]) => { const c = sgCondition(k, op, s); return `${sgE(c.lib)} <b>${mes[k] == null ? "—" : sgMesure(k, mes[k])}</b> (${c.seuil})`; });
  return `<div class="om-info">Ce match remplit la règle Sigma n° ${sgE((f.regle ?? 0) + 1)} : ${conds.join(" ; ")} ; cote BetPawa <b>${fr(f.cote)}</b> (entre ${fr(f.cote_min)} et ${fr(f.cote_max)}). ` +
    `12 derniers matchs de chaque équipe à son lieu (${sgE(mes.n_dom)} et ${sgE(mes.n_ext)} ici).</div>`;
}
function tableau(m) {
  const q = m.equipes; if (!q) return "";
  const d = q.dom || {}, x = q.ext || {}, c = q.championnat || {};
  const estime = m.xg_source === "estimé", ap = (q, v) => (v == null ? "—" : (q.xg_est ? "≈ " : "") + fr(v));
  const xgChamp = c.xg != null ? (c.xg_est ? "≈ " : "") + fr(c.xg) : "—";
  const signe = (q) => (q.ecart_xg == null ? "—" : (q.xg_est ? "≈ " : "") + (q.ecart_xg >= 0 ? "+" : "−") + fr(Math.abs(q.ecart_xg)));
  let h = `<div class="om-bloc"><div class="om-bloc-titre">Les deux équipes (saison entière, ${sgE(d.n ?? "—")} et ${sgE(x.n ?? "—")} matchs)</div><table class="om-table"><tr><th></th><th>${sgE(m.domicile)}</th><th>${sgE(m.exterieur)}</th><th>Moyenne du championnat</th></tr>` +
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
    return `<li class="om-dm" data-date="${sgE(x.date)}"><span class="om-dm-date">${jourCourt(x.date)}</span><span class="om-dm-adv">${sgE(x.adv || "Adversaire inconnu")}</span><span class="om-dm-score">${score}</span><span class="om-dm-res ${cls}">${lettre}</span></li>`;
  }).join("");
  const panneau = (l, vide) => {
    const moy = (k) => (l.length ? l.reduce((s, x) => s + Number(x[k] || 0), 0) / l.length : NaN);
    return l.length ? `<div class="om-dm-puces"><span>Marque <b>${fr(moy("marques"), 1)}</b></span><span>Encaisse <b>${fr(moy("encaisses"), 1)}</b></span><span>${l.length} match${l.length > 1 ? "s" : ""}</span></div><ul class="om-dm-liste">${lignes(l)}</ul>` : `<p class="om-vide">${vide}</p>`;
  };
  const eq = (nom, defaut, ens) => `<div class="om-dm-eq"><div class="om-dm-tete"><span class="om-dm-nom">${sgE(nom)}</span></div>` +
    `<div class="om-onglets" role="tablist">${ONGLETS_DM.map(([k, t]) => `<button type="button" class="om-onglet${k === defaut ? " om-onglet-actif" : ""}" role="tab" aria-selected="${k === defaut}" data-onglet="${k}">${t}</button>`).join("")}</div>` +
    ONGLETS_DM.map(([k]) => `<div class="om-dm-panneau" data-panneau="${k}"${k === defaut ? "" : " hidden"}>${panneau(ens[k], k === "h2h" ? "Aucune confrontation trouvée dans les données." : "Matchs indisponibles.")}</div>`).join("") + `</div>`;
  const li = (liste, dom) => liste.map((x) => ({ date: x.date, adv: x.adversaire, marques: x.marques, encaisses: x.encaisses, dom }));
  const h2h = L("h2h");
  const ensDom = { dom: li(L("dom"), true), ext: li(L("dom_ext"), false), h2h: h2h.map((x) => ({ date: x.date, adv: m.exterieur, marques: x.marques, encaisses: x.encaisses, dom: x.domicile })) };
  const ensExt = { dom: li(L("ext_dom"), true), ext: li(L("ext"), false), h2h: h2h.map((x) => ({ date: x.date, adv: m.domicile, marques: x.encaisses, encaisses: x.marques, dom: !x.domicile })) };
  return `<div class="om-bloc"><div class="om-bloc-titre">Derniers matchs</div><div class="om-dm-grille">${eq(m.domicile, "dom", ensDom)}${eq(m.exterieur, "ext", ensExt)}</div></div>`;
}
function sgMatch(f) {            // le « match » d'Analyse Verdict, reconstruit à partir de la fiche gelée (vf = carte d'Analyse Verdict)
  const vf = f.vf || {};
  return { domicile: f.domicile, exterieur: f.exterieur, competition: f.competition, coup_d_envoi_utc: f.coup_d_envoi_utc,
    statut: f.score ? "termine" : SG_DONNEES && (SG_DONNEES.en_cours || []).includes(f) ? "en_cours_ou_resultat_attendu" : "a_venir",
    resultat: f.score ? { buts_dom: f.score[0], buts_ext: f.score[1] } : null,
    equipes: vf.equipes, buts_attendus: vf.buts_attendus, xg_source: vf.xg_source, derniers_matchs: vf.derniers_matchs || f.derniers_matchs || {} };
}
function sgCarte(f) {
  const m = sgMatch(f), h = horaire(m.coup_d_envoi_utc), fin = m.statut === "termine" && m.resultat;
  const section = document.createElement("section"); section.className = "ax-carte ax-replie"; section.setAttribute("aria-expanded", "false");
  const g = f.resultat ? f.resultat === "WIN" : null;
  const badge = fin && g != null ? ` <span class="om-badge om-${g ? "WIN" : "LOSS"}">${g ? "GAGNÉ" : "PERDU"}</span>` : "";
  let corps = `<div class="vf-cat-marches" role="list" aria-label="Pari retenu pour ce match"><span class="vf-cat-chip" role="listitem"><span class="vf-cat-nom">${sgE(f.libelle)}</span><span class="vf-cat-cote"><span class="pm-cote">Cote <span class="pm-n">${fr(f.cote)}</span></span></span>${badge}</span></div>` +
    sgPhrase(f) + `<div class="om-bloc vf-famille"><div class="om-bloc-titre">Pari Sigma Europe</div>${sgLigne(f, fin)}</div>`;
  if (m.statut === "en_cours_ou_resultat_attendu") corps += `<div class="om-info">Coup d'envoi passé : résultat pas encore enregistré.</div>`;
  section.innerHTML = `<div class="ax-match"><div class="ax-ligne-match"><span class="ax-equipe ax-dom">${sgE(m.domicile)}</span><div class="ax-horaire"><strong>${fin ? sgE(m.resultat.buts_dom + " - " + m.resultat.buts_ext) : sgE(h.heure)}</strong><span>${sgE(h.date)}</span></div><span class="ax-equipe ax-ext">${sgE(m.exterieur)}</span></div>` +
    `<div class="ax-match-bas"><p class="ax-competition">${sgE(String(m.competition || "").replace(/\s+/g, " ").trim())}</p><div class="ax-actions-tete"></div></div></div>` +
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
// ---------- Onglets, verdict, chiffres ----------
function sgFiltre(liste, onglet) { return (liste || []).filter((f) => onglet === "tout" || f.famille === onglet); }
function sgBarre(d) {
  return `<div class="om-onglets el-onglets" role="tablist">${(d.onglets || []).map((o) => `<button type="button" class="om-onglet${o.cle === SG_ONGLET ? " om-onglet-actif" : ""}" role="tab" aria-selected="${o.cle === SG_ONGLET}" data-sg="${sgE(o.cle)}">${sgE(o.titre)} <small>${sgFiltre(d.a_venir, o.cle).length}</small></button>`).join("")}</div>`;
}
function sgListe(id, liste, vide) {
  const el = document.getElementById(id); if (!el) return;
  el.innerHTML = "";
  if (liste && liste.length) liste.forEach((f) => el.appendChild(sgCarte(f)));
  else el.innerHTML = `<p class="om-vide">${sgE(vide)}</p>`;
}
function sgRegleTexte(r) {
  if (r.marche === "moteur_europe") return `si la règle 1 ne s'applique pas : le pari le plus probable du moteur Europe (sauf « pas de nul »), <b>probabilité ${sgPct(r.proba_min)} ou plus</b> ; cote BetPawa <b>entre ${fr(r.cote_min)} et ${fr(r.cote_max)}</b>`;
  if (!r.conditions.length) return `aucune condition sur les équipes ; cote BetPawa <b>entre ${fr(r.cote_min)} et ${fr(r.cote_max)}</b>`;
  return r.conditions.map(([k, op, s]) => { const c = sgCondition(k, op, s); return `${sgE(c.lib)} : <b>${sgE(c.seuil)}</b>`; }).join(" ; ") + ` ; cote BetPawa <b>entre ${fr(r.cote_min)} et ${fr(r.cote_max)}</b>`;
}
function sgVerdict(d) {
  const n = sgFiltre(d.a_venir, SG_ONGLET).length, e = d.etude || {};
  const a = e.archive || {}, hi = e.historique || {};
  const me = e.moteur_europe || {};
  const intro = `<p>Ligue des champions, Ligue Europa, Ligue Conférence. Un pari par match. Règle 1 : <b>pas de match nul</b> (double chance 12), cote BetPawa <b>entre 1,26 et 1,35</b>.` +
    (a.n ? ` Vraies cotes BetPawa : <b>${sgE(a.gagnes)} sur ${sgE(a.n)}</b> (${sgPct(a.reussite, 1)}) ; historique 2003-2026 : ${sgPct(hi.reussite, 1)} sur ${sgE(hi.n)} matchs équilibrés.` : "") +
    ` Règle 2, sinon : <b>le pari le plus probable du moteur Europe</b> (tous marchés, 80 % ou plus), cote <b>entre 1,26 et 1,60</b>` +
    (me.n ? ` : <b>${sgE(me.gagnes)} sur ${sgE(me.n)}</b> (${sgPct(me.reussite, 1)}) avec les vraies cotes BetPawa ; les deux règles ensemble : ${sgPct((me.ensemble || {}).reussite, 1)} sur ${sgE((me.ensemble || {}).n)}.` : ".") +
    ` Taux attendu : 76 à 80 %.</p>`;
  if (n) return `<div class="mp-verdict mp-ok"><b class="mp-gros">${n} match${n > 1 ? "s" : ""} retenu${n > 1 ? "s" : ""}</b>${intro}</div>`;
  return `<div class="mp-verdict"><b class="mp-gros">Aucun match retenu pour l'instant</b>${intro}</div>`;
}
function sgChiffres(d) {
  const B = d.bilan || {}, e = d.etude, O = SG_ONGLET, blocs = [], fam = (d.parametres && d.parametres.familles) || {};
  const lignes = [["tout", "Tous les paris"], ...Object.entries(fam)].filter(([k]) => O === "tout" || k === O).filter(([k]) => B[k] && B[k].matchs > 0);
  const regles = sgRegles().map((r, i) => ({ ...r, i })).filter((r) => O === "tout" || r.famille === O);
  if (lignes.length) {
    const du = lignes.map(([k]) => B[k].du).sort()[0], au = lignes.map(([k]) => B[k].au).sort().slice(-1)[0];
    const parM = sgRegles().length < 2 ? [] : regles.map((r) => [r, (B.par_marche || {})[`${r.marche}|${r.issue}`]]).filter(([, b]) => b && b.matchs > 0);
    blocs.push(sgTable("Résultats réels de Sigma", `Pronostics enregistrés avant le coup d'envoi, matchs terminés (${sgE(sgJourLong(du))} → ${sgE(sgJourLong(au))}). Rendement = gain moyen pour une mise de 1.`,
      ["Paris", "Pronostics", "Gagnés", "Réussite", "Cote moyenne", "Rendement"],
      lignes.map(([k, t]) => `<tr${k === "tout" ? ' class="el-fort"' : ""}><td style="text-align:left">${sgE(t)}</td><td>${B[k].matchs}</td><td>${B[k].gagnes}</td><td>${sgPct(B[k].reussite, 1)}</td><td>${fr(B[k].cote_moyenne)}</td><td>${B[k].rendement == null ? "—" : (B[k].rendement >= 0 ? "+" : "−") + sgPct(Math.abs(B[k].rendement), 1)}</td></tr>`)
        .concat(parM.map(([r, b]) => `<tr><td style="text-align:left">· ${sgE(r.nom)}</td><td>${b.matchs}</td><td>${b.gagnes}</td><td>${sgPct(b.reussite, 1)}</td><td>${fr(b.cote_moyenne)}</td><td>${b.rendement == null ? "—" : (b.rendement >= 0 ? "+" : "−") + sgPct(Math.abs(b.rendement), 1)}</td></tr>`))));
  } else {
    blocs.push(`<div class="om-bloc"><div class="om-bloc-titre">Résultats réels de Sigma</div><div class="om-info">Aucun match terminé avec un pronostic enregistré à l'avance pour l'instant.</div></div>`);
  }
  if (e && e.archive) {
    const a = e.archive, c = e.championnats || {}, hi = e.historique || {};
    const pc = (a.par_competition || []).filter((x) => O === "tout" || x.cle === O);
    blocs.push(sgTable("Règle 1 : « pas de match nul » avec les vraies cotes BetPawa", `Double chance 12, cote BetPawa 1,26 à 1,35. Archive ARCHETYPE, matchs joués (${sgE(sgJourLong(a.du))} → ${sgE(sgJourLong(a.au))}).`,
      ["Compétition", "Paris", "Gagnés", "Réussite", "Cote moyenne"],
      (O === "tout" ? [`<tr class="el-fort"><td style="text-align:left">Coupes d'Europe</td><td>${a.n}</td><td>${a.gagnes}</td><td>${sgPct(a.reussite, 1)}</td><td>${fr(a.cote_moyenne)}</td></tr>`] : [])
        .concat(pc.map((x) => `<tr><td style="text-align:left">${sgE(x.titre)}</td><td>${x.n}</td><td>${x.gagnes}</td><td>${sgPct(x.reussite, 1)}</td><td>${fr(x.cote_moyenne)}</td></tr>`))
        .concat(O === "tout" && c.n ? [`<tr><td style="text-align:left">Même pari en championnat (comparaison)</td><td>${c.n}</td><td>${c.gagnes}</td><td>${sgPct(c.reussite, 1)}</td><td>—</td></tr>`] : [])));
    const me = e.moteur_europe;
    if (O === "tout" && me && me.n) blocs.push(sgTable("Règle 2 : le moteur Europe avec les vraies cotes BetPawa", `${sgE(me.definition)} (${sgE(sgJourLong(me.du))} → ${sgE(sgJourLong(me.au))}).`,
      ["Paris choisis", "Paris", "Gagnés", "Réussite"],
      [`<tr class="el-fort"><td style="text-align:left">Règle 2 (moteur Europe)</td><td>${me.n}</td><td>${me.gagnes}</td><td>${sgPct(me.reussite, 1)}</td></tr>`]
        .concat((me.marches || []).map((x) => `<tr><td style="text-align:left">· ${sgE(x.pari)}</td><td>${x.n}</td><td>${x.gagnes}</td><td>${sgPct(x.gagnes / x.n, 1)}</td></tr>`))
        .concat(me.ensemble ? [`<tr class="el-fort"><td style="text-align:left">Règles 1 et 2 ensemble</td><td>${me.ensemble.n}</td><td>${me.ensemble.gagnes}</td><td>${sgPct(me.ensemble.reussite, 1)}</td></tr>`] : [])));
    const mh = me && me.historique;
    if (O === "tout" && mh && mh.n) {
      blocs.push(sgTable("Règle 2 rejouée sur 20 saisons de coupes d'Europe", `${sgE(mh.definition)} Les paris choisis : moteur Europe ${sgPct(mh.proba_moyenne)} en moyenne, championnat seul ${sgPct(mh.championnat_seul_moyenne)}, réussite réelle <b>${sgPct(mh.reussite, 1)}</b>.`,
        ["Saison", "Paris", "Gagnés", "Réussite"],
        [`<tr class="el-fort"><td>2006-2026</td><td>${mh.n}</td><td>${mh.gagnes}</td><td>${sgPct(mh.reussite, 1)}</td></tr>`]
          .concat((mh.par_saison || []).map((x) => `<tr><td>${sgE(x.saison)}</td><td>${x.n}</td><td>${x.gagnes}</td><td>${sgPct(x.reussite, 1)}</td></tr>`))));
      blocs.push(sgTable("Le moteur Europe dit-il vrai ? (coupes d'Europe 2006-2026, tous marchés)", "Probabilité annoncée par le moteur Europe et part de paris réellement gagnés.",
        ["Probabilité annoncée", "Paris", "Réussite réelle"],
        (mh.calibration || []).map((x) => `<tr><td>${sgE(x.proba)}</td><td>${x.n}</td><td>${sgPct(x.reussite, 1)}</td></tr>`)));
    }
    if (O === "tout") {
      blocs.push(sgTable("Pourquoi : moins de nuls en coupe d'Europe", `Part des matchs sans nul selon la force du favori. Coupes : ${sgE(hi.source || "")} ; championnats : Football-Data 2021-2026 (cotes du marché).`,
        ["Favori", "Coupes d'Europe", "Championnats"],
        (e.nuls || []).map((x) => `<tr><td>${sgE(x.favori)}</td><td>${sgPct(x.coupes_12, 1)} <small>(${x.coupes_n})</small></td><td>${sgPct(x.championnats_12, 1)} <small>(${x.championnats_n})</small></td></tr>`)));
      blocs.push(sgTable("Historique : « pas de nul » dans les matchs équilibrés de coupe d'Europe", sgE(hi.definition || ""), ["Saison", "Matchs", "Réussite"],
        (hi.par_saison || []).map((x) => `<tr><td>${sgE(x.saison)}</td><td>${x.n}</td><td>${sgPct(x.reussite, 1)}</td></tr>`)));
    }
  }
  blocs.push(sgTable("Les règles", "Règle 1 : historique des coupes d'Europe 2016-2026, matchs équilibrés. Règle 2 : moteur Europe rejoué sur les coupes d'Europe 2006-2026. Archive : vraies cotes BetPawa 2026-27.",
    ["N°", "Pari", "Conditions", "Historique", "Archive"],
    sgRegles().map((r, i) => ({ ...r, i })).map((r) => { const E = r.etude, n = E.n.reduce((s, x) => s + x, 0), g = E.gagnes.reduce((s, x) => s + x, 0);
      return `<tr><td>${r.i + 1}</td><td style="text-align:left">${sgE(r.nom)}</td><td style="text-align:left">${sgRegleTexte(r)}</td><td>${sgPct(g / n, 1)}<br><small>${n}</small></td><td>${sgPct(r.archive.gagnes / r.archive.n, 1)}<br><small>${r.archive.n}</small></td></tr>`; })));
  if (e && O === "tout") blocs.push(`<div class="om-bloc"><div class="om-info">${(e.avertissements || []).map(sgE).join("<br>")}</div></div>`);
  return blocs.join("<br>");
}
function sgRendu() {
  const d = SG_DONNEES;
  document.getElementById("sg-onglets").innerHTML = sgBarre(d);
  document.getElementById("sg-verdict").innerHTML = sgVerdict(d);
  sgListe("sg-avenir", sgFiltre(d.a_venir, SG_ONGLET), "Aucun match à venir pour cet onglet.");
  sgListe("sg-encours", sgFiltre(d.en_cours, SG_ONGLET), "Aucun match en cours.");
  sgListe("sg-regles", sgFiltre(d.reglees, SG_ONGLET), "Aucun pronostic réglé ces 7 derniers jours.");
  document.getElementById("sg-chiffres").innerHTML = sgChiffres(d);
}
function sgAffiche(d) {
  SG_DONNEES = d;
  const voulu = (location.hash || "").replace(/^#sigma-?/, "");      // adresse : #sigma (Tout) ou #sigma-ldc, #sigma-el, #sigma-ecl
  if ((d.onglets || []).some((o) => o.cle === voulu)) SG_ONGLET = voulu;
  document.getElementById("sg-onglets").addEventListener("click", (ev) => {
    const b = ev.target.closest("[data-sg]"); if (!b) return;
    SG_ONGLET = b.getAttribute("data-sg");
    try { history.replaceState(null, "", SG_ONGLET === "tout" ? "#sigma" : "#sigma-" + SG_ONGLET); } catch (e) { /* ignoré */ }
    sgRendu();
  });
  sgRendu();
  const g = d.genere_le ? new Date(d.genere_le) : null;
  sgMaj().textContent = g && !Number.isNaN(g.getTime())
    ? `Dernière analyse de Sigma Europe : ${g.toLocaleDateString("fr-FR")} à ${g.toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" })}` : "";
}
function sgMaj() { return document.getElementById("sg-maj") || document.getElementById("maj"); }
function sgTheme() {
  const bouton = document.getElementById("ax-bouton-theme"); if (!bouton) return;
  const applique = (nuit) => {
    document.body.classList.toggle("theme-nuit", nuit);
    bouton.textContent = nuit ? "☀" : "☾";
    bouton.setAttribute("aria-label", nuit ? "Activer le mode clair" : "Activer le mode nuit");
  };
  let nuit = false;
  try { nuit = localStorage.getItem(SG_CLE_THEME) === "1"; } catch (e) { /* stockage indisponible */ }
  applique(nuit);
  bouton.addEventListener("click", () => {
    const suivant = !document.body.classList.contains("theme-nuit");
    try { localStorage.setItem(SG_CLE_THEME, suivant ? "1" : "0"); } catch (e) { /* ignoré */ }
    applique(suivant);
  });
}
if (typeof document !== "undefined") {
  if (!document.getElementById("eu-sigma")) sgTheme();             // dans la page Europe, le thème est déjà géré par archetype_europe_gamma.js
  if (document.getElementById("sg-avenir")) {
    fetch(`data/sigma_europe/pronostics.json?_=${Date.now()}`)
      .then((r) => { if (!r.ok) throw new Error(`données Sigma Europe introuvables (${r.status}) : le moteur n'a pas encore tourné`); return r.json(); })
      .then(sgAffiche)
      .catch((e) => { sgMaj().textContent = "Erreur de chargement : " + e.message; console.error(e); });
  }
}
if (typeof module !== "undefined") module.exports = { sgCarte, sgVerdict, sgChiffres, sgLigne, horaire, sgFiltre };
