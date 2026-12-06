// Page du moteur ÉLITES (victoire à domicile seulement) : lecture seule de data/elites/pronostics.json (écrit par `python -m moteur_elites.suivi`).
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
  return `<div class="mp-pari-fort"><span class="mp-pari-nom">Victoire ${elE(f.domicile)}</span><span class="mp-pari-droite">${badge}<b class="mp-cote">${elNb(f.cote)}</b></span></div>`;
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
  return elTable("Les 4 conditions", "", ["Condition", "Ce match", "Exigé", ""], lignes) +
    elTable("Les moyennes", `${p.fenetre || 12} derniers matchs de la saison au même lieu, avant le match.`, ["Équipe", "Matchs", "Marqués", "Encaissés", "Victoires"], moy);
}
function elCarte(f) {
  const h = elHoraire(f.coup_d_envoi_utc);
  const s = document.createElement("section");
  s.className = "ax-carte ax-replie";
  s.setAttribute("aria-expanded", "false");
  s.innerHTML =
    `<div class="ax-match"><div class="ax-ligne-match"><span class="ax-equipe ax-dom">${elE(f.domicile)}</span>` +
    `<div class="ax-horaire"><strong>${elE(h.heure)}</strong><span>${elE(h.jour)}</span><span>${elE(h.date)}</span></div><span class="ax-equipe ax-ext">${elE(f.exterieur)}</span></div>` +
    `<div class="ax-match-bas"><p class="ax-competition">${elE(String(f.competition || "").replace(/\s+/g, " ").trim())}</p><div class="ax-actions-tete"></div></div></div>` +
    `<div class="om-corps">` + (f.score ? `<div class="om-info">Score final <strong>${elE(f.score.join("-"))}</strong></div>` : "") + elLigne(f) + `</div>` +
    `<details class="ax-details" open><summary class="ax-summary-cache" tabindex="-1">Détails</summary><div class="ax-details-corps">${elHistorique(f)}${elDetail(f)}</div></details>`;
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
function elListe(id, liste, vide) {
  const el = document.getElementById(id); if (!el) return;
  el.innerHTML = "";
  if (liste && liste.length) liste.forEach((f) => el.appendChild(elCarte(f)));
  else el.innerHTML = `<p class="om-vide">${elE(vide)}</p>`;
}
function elVerdict(d) {
  const n = (d.a_venir || []).length, p = d.parametres || {};
  const regle = `<ul class="el-regle"><li>l'équipe à domicile marque au moins <b>${elSigne(p.ecart_marques_min)}</b> but de plus par match que la visiteuse ;</li>` +
    `<li>elle encaisse au moins <b>${elNb(Math.abs(p.ecart_encaisses_max))}</b> but de moins par match ;</li>` +
    `<li>elle gagne au moins <b>${elPct(p.victoires_domicile_min)}</b> de ses matchs à domicile ;</li><li>la cote BetPawa est <b>sous ${elNb(p.cote_max_exclue)}</b>.</li></ul>`;
  if (n) return `<div class="mp-verdict mp-ok"><b class="mp-gros">${n} match${n > 1 ? "s" : ""} remplissant les 4 conditions</b><p>La règle :</p>${regle}</div>`;
  return `<div class="mp-verdict"><b class="mp-gros">Aucun match ne remplit les 4 conditions pour l'instant</b><p>Le moteur est rare par construction. La règle :</p>${regle}</div>`;
}
function elChiffres(d) {
  const b = d.bilan || {}, e = d.etude, blocs = [];
  if (b.matchs > 0) {
    blocs.push(elTable("Résultats réels d'Élites", `Pronostics enregistrés avant le coup d'envoi, matchs terminés (${elE(elJourLong(b.du))} → ${elE(elJourLong(b.au))}).` + (b.matchs < 100 ? " Petit échantillon." : ""),
      ["Matchs", "Gagnés", "Réussite", "Cote moyenne"], [`<tr><td>${b.matchs}</td><td>${b.gagnes}</td><td>${elPct(b.reussite, 1)}</td><td>${elNb(b.cote_moyenne)}</td></tr>`]));
  } else {
    blocs.push(`<div class="om-bloc"><div class="om-bloc-titre">Résultats réels d'Élites</div><div class="om-info">Aucun match terminé avec un pronostic enregistré à l'avance pour l'instant.</div></div>`);
  }
  if (e) {
    const nb = e.etapes.length;
    blocs.push(elTable(`Étude sur 5 saisons (${elE(elJourLong(e.du))} → ${elE(elJourLong(e.au))})`,
      `${e.divisions} championnats européens (Football-Data). Matchs rejoués après coup : ce n'est pas un résultat réel. Environ ${e.par_saison_moyenne} matchs retenus par saison ; pire série : ${e.pire_serie_echecs} échecs d'affilée.`,
      ["Règle", "Matchs", "Victoire à domicile"],
      e.etapes.map((x, i) => `<tr${i === nb - 1 ? ' class="el-fort"' : ""}><td style="text-align:left">${elE(x.regle)}</td><td>${x.n}</td><td>${elPct(x.reussite, 1)}</td></tr>`)));
    blocs.push(elTable("Réussite par saison", "", ["Saison", "Matchs", "Réussite"],
      e.par_saison.map((x) => `<tr><td>${elE(x.saison.slice(0, 2))}-${elE(x.saison.slice(2))}</td><td>${x.n}</td><td>${elPct(x.reussite, 1)}</td></tr>`)));
    blocs.push(elTable("Réussite par championnat", "Championnats avec 20 matchs retenus ou plus.", ["Championnat", "Matchs", "Réussite"],
      e.par_championnat.map((x) => `<tr><td style="text-align:left">${elE(x.nom)}</td><td>${x.n}</td><td>${elPct(x.reussite, 1)}</td></tr>`)));
    blocs.push(`<div class="om-bloc"><div class="om-info">${(e.avertissements || []).map(elE).join("<br>")}</div></div>`);
  }
  return blocs.join("<br>");
}
function elAffiche(d) {
  EL_PARAMS = d.parametres || null;
  document.getElementById("el-verdict").innerHTML = elVerdict(d);
  elListe("el-avenir", d.a_venir, "Aucun match à venir ne remplit la règle.");
  elListe("el-encours", d.en_cours, "Aucun match en cours.");
  elListe("el-regles", d.reglees, "Aucun pronostic réglé ces 7 derniers jours.");
  document.getElementById("el-chiffres").innerHTML = elChiffres(d);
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
if (typeof module !== "undefined") module.exports = { elCarte, elHistorique, elVerdict, elChiffres, elLigne, elHoraire };
