// Page du moteur ÉLITES (onglets Tout, Victoire domicile, +1,5 buts, 1X +1,5 buts) : lecture seule de data/elites/pronostics.json (écrit par `python -m moteur_elites.suivi`).
// Cartes construites comme celles des autres moteurs (Megapower, Omega) : même en-tête, même repli, même historique des équipes. Aucun calcul ici.
const EL_CLE_THEME = "archetype_theme_nuit";
function elE(x) { return String(x == null ? "" : x).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])); }
function elPct(x, d = 0) { const n = Number(x); return x != null && Number.isFinite(n) ? (n * 100).toFixed(d).replace(".", ",") + " %" : "—"; }
function elNb(x, d = 2) { const n = Number(x); return x != null && Number.isFinite(n) ? n.toFixed(d).replace(".", ",") : "—"; }
function elSigne(x) { const n = Number(x); return x != null && Number.isFinite(n) ? (n >= 0 ? "+" : "−") + Math.abs(n).toFixed(2).replace(".", ",") : "—"; }
function elJourLong(iso) { if (!iso) return ""; const [a, m, j] = String(iso).split("-"); return `${j}/${m}/${a}`; }
function elHoraire(ko) {          // coup d'envoi UTC -> heure du Cameroun (UTC+1)
  const d = new Date(ko);
  if (Number.isNaN(d.getTime())) return { heure: "", date: "", jour: "" };
  const l = new Date(d.getTime() + 3600000);
  const p = (n) => String(n).padStart(2, "0");
  const jours = ["Dimanche", "Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi"];
  return { heure: `${p(l.getUTCHours())}:${p(l.getUTCMinutes())}`, date: `${p(l.getUTCDate())}/${p(l.getUTCMonth() + 1)}`, jour: jours[l.getUTCDay()] };
}
function elLigne(f) {
  const badge = f.resultat ? `<span class="om-badge om-${elE(f.resultat)}">${f.resultat === "WIN" ? "GAGNÉ" : "PERDU"}</span>` : "";
  const nom = f.marche === "plus_1_5" ? "Plus de 1,5 buts" : f.marche === "dc_plus_1_5" ? `${elE(f.domicile)} ou nul, et plus de 1,5 buts` : `Victoire ${elE(f.domicile)}`;
  return `<div class="mp-pari-fort"><span class="mp-pari-nom">${nom}</span><span class="mp-pari-droite">${badge}<b class="mp-cote">${elNb(f.cote)}</b></span></div>`;
}
function elRes(m, e) { return m > e ? ["V", "om-v"] : m < e ? ["D", "om-d"] : ["N", "om-n"]; }
function elJourCourt(iso) { const d = new Date(`${iso}T12:00:00`); return Number.isNaN(d.getTime()) ? elE(iso || "") : elE(d.toLocaleDateString("fr-FR", { day: "numeric", month: "short" }).replace(/\./g, "")); }
function elEquipe(nom, lieu, liste, domicile) {
  const l = Array.isArray(liste) ? liste : [];
  const moy = (k) => (l.length ? (l.reduce((a, x) => a + Number(x[k] || 0), 0) / l.length).toFixed(1).replace(".", ",") : "—");
  const lignes = l.map((x) => {
    const [lettre, cls] = elRes(x.marques, x.encaisses), m = Number(x.marques), e = Number(x.encaisses);
    const score = domicile ? `<b>${m}</b> – ${e}` : `${e} – <b>${m}</b>`;
    return `<li class="om-dm"><span class="om-dm-date">${elJourCourt(x.date)}</span><span class="om-dm-adv">${elE(x.adversaire || "Adversaire inconnu")}</span><span class="om-dm-score">${score}</span><span class="om-dm-res ${cls}">${lettre}</span></li>`;
  }).join("");
  return `<div class="om-dm-eq"><div class="om-dm-tete"><span class="om-dm-nom">${elE(nom)}</span><span class="om-dm-lieu">${lieu} · ${l.length} match${l.length > 1 ? "s" : ""}</span></div>` +
    (l.length ? `<div class="om-dm-puces"><span>Marque <b>${moy("marques")}</b></span><span>Encaisse <b>${moy("encaisses")}</b></span></div><ul class="om-dm-liste">${lignes}</ul>` : `<p class="om-info">Matchs indisponibles.</p>`) + `</div>`;
}
function elHistorique(f) {
  const d = f.derniers_matchs || f.derniers || {};
  if (!(d.dom && d.dom.length) && !(d.ext && d.ext.length)) return "";
  return `<div class="om-bloc"><div class="om-bloc-titre">Historique des équipes</div><div class="om-dm-grille">` +
    elEquipe(f.domicile, "À domicile", d.dom, true) + elEquipe(f.exterieur, "À l'extérieur", d.ext, false) + `</div></div>`;
}
function elTable(titre, note, entetes, lignes) {
  return `<div class="om-bloc"><div class="om-bloc-titre">${titre}</div>${note ? `<div class="om-info">${note}</div>` : ""}<div class="mp-table-zone"><table class="om-table"><tr>${entetes.map((e) => `<th>${e}</th>`).join("")}</tr>${lignes.join("")}</table></div></div>`;
}
let EL_PARAMS = null;
function elDetail(f) {
  const p = EL_PARAMS || {}, c = f.conditions || {}, d = f.dom || {}, x = f.ext || {};
  const ok = (v) => (v ? `<span class="el-ok">✓</span>` : `<span class="el-non">✗</span>`);
  const lignes = [
    `<tr><td style="text-align:left">Écart de buts marqués</td><td>${elSigne(f.ecart_marques)}</td><td>${elSigne(p.ecart_marques_min)} ou plus</td><td>${ok(c.ecart_marques)}</td></tr>`,
    `<tr><td style="text-align:left">Écart de buts encaissés</td><td>${elSigne(f.ecart_encaisses)}</td><td>${elSigne(p.ecart_encaisses_max)} ou moins</td><td>${ok(c.ecart_encaisses)}</td></tr>`,
    `<tr><td style="text-align:left">${elE(f.domicile)} gagne chez lui</td><td>${elPct(d.victoires)}</td><td>${elPct(p.victoires_domicile_min)} ou plus</td><td>${ok(c.victoires_domicile)}</td></tr>`,
    `<tr><td style="text-align:left">Cote BetPawa</td><td>${elNb(f.cote)}</td><td>moins de ${elNb(p.cote_max_exclue)}</td><td>${ok(c.cote)}</td></tr>`,
  ];
  const moy = [
    `<tr><td style="text-align:left">${elE(f.domicile)} à domicile</td><td>${d.n ?? "—"}</td><td>${elNb(d.marques)}</td><td>${elNb(d.encaisses)}</td><td>${elPct(d.victoires)}</td></tr>`,
    `<tr><td style="text-align:left">${elE(f.exterieur)} à l'extérieur</td><td>${x.n ?? "—"}</td><td>${elNb(x.marques)}</td><td>${elNb(x.encaisses)}</td><td>${elPct(x.victoires)}</td></tr>`,
  ];
  return elTable("Victoire à domicile : les 4 conditions", "", ["Condition", "Ce match", "Exigé", ""], lignes) +
    elTable("Les moyennes", `${p.fenetre || 12} derniers matchs de la saison au même lieu, avant le match.`, ["Équipe", "Matchs", "Marqués", "Encaissés", "Victoires"], moy);
}
function elDetail1x15(f) {
  const p = EL_PARAMS || {}, q = p.un_x_plus15 || {}, c = f.conditions || {}, d = f.dom || {}, x = f.ext || {};
  const ok = (v) => (v ? `<span class="el-ok">✓</span>` : `<span class="el-non">✗</span>`);
  const lignes = [
    `<tr><td style="text-align:left">Écart de buts marqués</td><td>${elSigne(f.ecart_marques)}</td><td>${elSigne(p.ecart_marques_min)} ou plus</td><td>${ok(c.ecart_marques)}</td></tr>`,
    `<tr><td style="text-align:left">Écart de buts encaissés</td><td>${elSigne(f.ecart_encaisses)}</td><td>${elSigne(p.ecart_encaisses_max)} ou moins</td><td>${ok(c.ecart_encaisses)}</td></tr>`,
    `<tr><td style="text-align:left">${elE(f.domicile)} gagne chez lui</td><td>${elPct(d.victoires)}</td><td>${elPct(p.victoires_domicile_min)} ou plus</td><td>${ok(c.victoires_domicile)}</td></tr>`,
    `<tr><td style="text-align:left">Matchs de ${elE(f.domicile)} chez lui avec 2 buts ou plus</td><td>${elPct(d.deux_buts)}</td><td>${elPct(q.matchs_2_buts_domicile_min)} ou plus</td><td>${ok(c.matchs_2_buts_domicile)}</td></tr>`,
    `<tr><td style="text-align:left">Cote BetPawa victoire ${elE(f.domicile)}</td><td>${elNb(f.cote_domicile)}</td><td>moins de ${elNb(p.cote_max_exclue)}</td><td>${ok(c.cote)}</td></tr>`,
    `<tr><td style="text-align:left">Cote BetPawa plus de 2,5 buts</td><td>${elNb(f.cote_plus_2_5)}</td><td>moins de ${elNb(q.cote_plus_2_5_max_exclue)}</td><td>${ok(c.cote_plus_2_5)}</td></tr>`,
  ];
  const moy = [
    `<tr><td style="text-align:left">${elE(f.domicile)} à domicile</td><td>${d.n ?? "—"}</td><td>${elNb(d.marques)}</td><td>${elNb(d.encaisses)}</td><td>${elPct(d.victoires)}</td><td>${elPct(d.deux_buts)}</td></tr>`,
    `<tr><td style="text-align:left">${elE(f.exterieur)} à l'extérieur</td><td>${x.n ?? "—"}</td><td>${elNb(x.marques)}</td><td>${elNb(x.encaisses)}</td><td>${elPct(x.victoires)}</td><td>${elPct(x.deux_buts)}</td></tr>`,
  ];
  const note = f.cote ? `Cote BetPawa du combiné « 1X et plus de 1,5 » : ${elNb(f.cote)}.` : `BetPawa ne proposait pas la cote du combiné « 1X et plus de 1,5 » à la dernière analyse.`;
  return elTable("1X et plus de 1,5 buts : les 6 conditions", note, ["Condition", "Ce match", "Exigé", ""], lignes) +
    elTable("Les moyennes", `${p.fenetre || 12} derniers matchs de la saison au même lieu, avant le match.`, ["Équipe", "Matchs", "Marqués", "Encaissés", "Victoires", "2 buts ou plus"], moy);
}
function elBorne(c) {
  const b = c.bas != null ? `${elNb(c.bas)} ou plus` : "", h = c.haut != null ? `moins de ${elNb(c.haut)}` : "";
  return b && h ? `${b}, ${h}` : b || h;
}
function elDetailPlus15(f) {
  const cat = f.categorie || {}, conds = cat.conditions || [];
  const ok = `<span class="el-ok">✓</span>`;
  const lignes = conds.map((c) => `<tr><td style="text-align:left">${elE(c.libelle || c.variable)}</td><td>${elNb(c.valeur)}</td><td>${elE(elBorne(c))}</td><td>${ok}</td></tr>`);
  lignes.push(`<tr><td style="text-align:left">Cote BetPawa</td><td>${elNb(f.cote)}</td><td>1,24 ou plus</td><td>${ok}</td></tr>`);
  const vus = cat.vus || [];
  const note = `Sélection de l'onglet Catégories d'Analyse Verdict, reprise telle quelle.` + (vus.length ? ` Sur les matchs jamais vus de son étude : ${vus[0]} réussis sur ${vus[1]} (${elPct(cat.taux_vu, 1)}).` : "") +
    (f.verdict ? ` Verdict Analyse Verdict : ${elE(String(f.verdict).toLowerCase())}.` : "");
  return elTable("Plus de 1,5 buts : la règle", note, ["Condition", "Ce match", "Exigé", ""], lignes);
}
function elCarte(groupe) {
  const L = Array.isArray(groupe) ? groupe : [groupe], f = L[0];
  const h = elHoraire(f.coup_d_envoi_utc);
  const hist = L.map((x) => ({ x, n: ((x.derniers_matchs || x.derniers || {}).dom || []).length })).sort((a, b) => b.n - a.n)[0].x;
  const details = L.map((x) => (x.marche === "plus_1_5" ? elDetailPlus15(x) : x.marche === "dc_plus_1_5" ? elDetail1x15(x) : elDetail(x))).join("");
  const score = L.find((x) => x.score);
  const s = document.createElement("section");
  s.className = "ax-carte ax-replie";
  s.setAttribute("aria-expanded", "false");
  s.innerHTML =
    `<div class="ax-match"><div class="ax-ligne-match"><span class="ax-equipe ax-dom">${elE(f.domicile)}</span>` +
    `<div class="ax-horaire"><strong>${elE(h.heure)}</strong><span>${elE(h.jour)}</span><span>${elE(h.date)}</span></div><span class="ax-equipe ax-ext">${elE(f.exterieur)}</span></div>` +
    `<div class="ax-match-bas"><p class="ax-competition">${elE(String(f.competition || "").replace(/\s+/g, " ").trim())}</p><div class="ax-actions-tete"></div></div></div>` +
    `<div class="om-corps">` + (score ? `<div class="om-info">Score final <strong>${elE(score.score.join("-"))}</strong></div>` : "") + L.map(elLigne).join("") + `</div>` +
    `<details class="ax-details" open><summary class="ax-summary-cache" tabindex="-1">Détails</summary><div class="ax-details-corps">${elHistorique(hist)}${details}</div></details>`;
  s.addEventListener("click", (e) => {      // carte repliée au départ ; un toucher n'importe où la déplie ou la replie
    if (e.target.closest("button, a, summary")) return;
    const sel = window.getSelection && window.getSelection();
    if (sel && String(sel).length) return;
    const avant = s.getBoundingClientRect().top;
    const replie = !s.classList.contains("ax-replie");
    s.classList.toggle("ax-replie", replie);
    s.setAttribute("aria-expanded", String(!replie));
    const apres = s.getBoundingClientRect().top;
    if (Math.abs(apres - avant) > 1) window.scrollBy(0, apres - avant);
  });
  return s;
}
// Onglets : « tout » = une carte par match (un bandeau par marché retenu) ; sinon une carte par match pour le seul marché de l'onglet.
let EL_ONGLET = "tout", EL_DONNEES = null;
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
function elRegle1x15(p) {
  const q = p.un_x_plus15 || {};
  return `<ul class="el-regle"><li>les <b>4 conditions de la victoire à domicile</b> d'Élites (écarts de buts, victoires chez elle, cote sous ${elNb(p.cote_max_exclue)}) ;</li>` +
    `<li>au moins <b>${elPct(q.matchs_2_buts_domicile_min)}</b> des matchs de l'équipe qui reçoit, chez elle, ont eu <b>2 buts ou plus</b> (au total) ;</li>` +
    `<li>la cote BetPawa du <b>plus de 2,5 buts</b> est <b>sous ${elNb(q.cote_plus_2_5_max_exclue)}</b>.</li></ul>` +
    `<p>Gagné si l'équipe qui reçoit ne perd pas <b>et</b> s'il y a 2 buts ou plus.</p>`;
}
function elVerdict(d) {
  const n = elGroupes(d.a_venir, EL_ONGLET).length, p = d.parametres || {};
  const regle = EL_ONGLET === "victoire_domicile" ? `<p>La règle :</p>${elRegleVD(p)}` : EL_ONGLET === "plus_1_5" ? `<p>La règle :</p>${EL_REGLE_P15}`
    : EL_ONGLET === "dc_plus_1_5" ? `<p>La règle :</p>${elRegle1x15(p)}`
    : `<p><b>Victoire domicile</b> :</p>${elRegleVD(p)}<p><b>+1,5 buts</b> :</p>${EL_REGLE_P15}<p><b>1X +1,5 buts</b> :</p>${elRegle1x15(p)}`;
  if (n) return `<div class="mp-verdict mp-ok"><b class="mp-gros">${n} match${n > 1 ? "s" : ""} retenu${n > 1 ? "s" : ""}</b>${regle}</div>`;
  return `<div class="mp-verdict"><b class="mp-gros">Aucun match retenu pour l'instant</b><p>Le moteur est rare par construction.</p>${regle}</div>`;
}
function elChiffres(d) {
  const B = d.bilan || {}, e = d.etude, e15 = d.etude_plus15, blocs = [], O = EL_ONGLET;
  const lignes = [["tout", "Tous les marchés"], ["victoire_domicile", "Victoire domicile"], ["plus_1_5", "+1,5 buts"], ["dc_plus_1_5", "1X +1,5 buts"]].filter(([k]) => O === "tout" || k === O);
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
  const x = e && e.un_x_plus15;
  if (x && (O === "tout" || O === "dc_plus_1_5")) {
    const nb = x.etapes.length, pp = x.issues_perdues || {};
    blocs.push(elTable(`1X +1,5 buts : étude sur 5 saisons (${elE(elJourLong(e.du))} → ${elE(elJourLong(e.au))})`,
      `Mêmes matchs que l'étude de la victoire à domicile (${e.divisions} championnats européens, Football-Data), rejoués après coup : ce n'est pas un résultat réel. Environ ${x.par_saison_moyenne} matchs retenus par saison ; pire série : ${x.pire_serie_echecs} échecs d'affilée.`,
      ["Règle", "Matchs", "1X et +1,5 réussi"],
      x.etapes.map((y, i) => `<tr${i === nb - 1 ? ' class="el-fort"' : ""}><td style="text-align:left">${elE(y.regle)}</td><td>${y.n}</td><td>${elPct(y.reussite, 1)}</td></tr>`)));
    if (O === "dc_plus_1_5") {
      blocs.push(elTable("1X +1,5 buts : réussite par saison", `Saisons 21-22 à 23-24 : ${elPct(x.choix.reussite, 1)} sur ${x.choix.n} ; 24-25 et 25-26 : ${elPct(x.verification.reussite, 1)} sur ${x.verification.n}.`, ["Saison", "Matchs", "Réussite"],
        x.par_saison.map((y) => `<tr><td>${elE(y.saison.slice(0, 2))}-${elE(y.saison.slice(2))}</td><td>${y.n}</td><td>${elPct(y.reussite, 1)}</td></tr>`)));
      blocs.push(elTable("1X +1,5 buts : réussite par championnat", "Championnats avec 20 matchs retenus ou plus.", ["Championnat", "Matchs", "Réussite"],
        x.par_championnat.map((y) => `<tr><td style="text-align:left">${elE(y.nom)}</td><td>${y.n}</td><td>${elPct(y.reussite, 1)}</td></tr>`)));
      blocs.push(`<div class="om-bloc"><div class="om-info">Matchs perdus de l'étude : ${pp.un_zero} victoires 1-0 (un seul but), ${pp.nul_zero} nuls 0-0, ${pp.defaite} défaites de l'équipe qui reçoit.<br>Cotes : moyenne du marché (Football-Data), pas BetPawa. Championnats européens seulement.</div></div>`);
    }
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
if (typeof module !== "undefined") module.exports = { elCarte, elHistorique, elVerdict, elChiffres, elLigne, elHoraire, elGroupes };
