// Page du moteur Élites : lit data/elites/pronostics.json tel quel (le navigateur ne calcule rien).
const EL_CLE_THEME = "archetype_theme_nuit";
function elE(s) { return String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])); }
function elPct(x, d = 1) { return x == null ? "" : (x * 100).toFixed(d).replace(".", ",") + " %"; }
function elNb(x, d = 2) { return x == null ? "" : Number(x).toFixed(d).replace(".", ","); }
function elSigne(x) { return x == null ? "" : (x >= 0 ? "+" : "−") + elNb(Math.abs(x)); }
function elJour(j) { if (!j) return ""; const [a, m, d] = j.split("-"); return `${d}/${m}/${a}`; }
function elDerniers(l) { return (l || []).map((x) => `${x.marques}-${x.encaisses}`).join(" · "); }

function elCarte(f) {
  const d = f.dom || {}, x = f.ext || {};
  const res = f.resultat ? `<span class="el-badge el-${elE(f.resultat)}">${f.resultat === "WIN" ? "GAGNÉ" : "PERDU"}</span>` : "";
  const score = f.score ? `<div class="el-note">Score final <b>${elE(f.score.join("-"))}</b>${res}</div>` : "";
  return `<article class="el-carte">
    <div class="el-tete"><span>${elE(f.competition || "")}</span><span>${elE(elJour(f.jour))} · ${elE(f.heure || "")}</span></div>
    <div class="el-match">${elE(f.domicile)} – ${elE(f.exterieur)}</div>
    <div class="el-pari"><b>Victoire ${elE(f.domicile)}</b><span class="el-cote">${elNb(f.cote)}</span></div>${score}
    <div class="el-chiffres">
      <div>Écart buts marqués<b class="el-ok">${elSigne(f.ecart_marques)}</b></div>
      <div>Écart buts encaissés<b class="el-ok">${elSigne(f.ecart_encaisses)}</b></div>
      <div>${elE(f.domicile)} gagne chez lui<b class="el-ok">${elPct(d.victoires, 0)}</b></div>
      <div>Cote BetPawa<b class="el-ok">${elNb(f.cote)}</b></div>
    </div>
    <details class="el-det"><summary>Détail des moyennes</summary>
      <div class="el-table-zone"><table class="el-table"><tr><th></th><th>Matchs</th><th>Marqués</th><th>Encaissés</th><th>Victoires</th></tr>
      <tr><td>${elE(f.domicile)} à domicile</td><td>${d.n}</td><td>${elNb(d.marques)}</td><td>${elNb(d.encaisses)}</td><td>${elPct(d.victoires, 0)}</td></tr>
      <tr><td>${elE(f.exterieur)} à l'extérieur</td><td>${x.n}</td><td>${elNb(x.marques)}</td><td>${elNb(x.encaisses)}</td><td>${elPct(x.victoires, 0)}</td></tr></table></div>
      <div class="el-note">Derniers scores de ${elE(f.domicile)} à domicile : ${elE(elDerniers((f.derniers || {}).dom))}</div>
      <div class="el-note">Derniers scores de ${elE(f.exterieur)} à l'extérieur : ${elE(elDerniers((f.derniers || {}).ext))}</div>
    </details>
  </article>`;
}

function elListe(id, l, vide) {
  const el = document.getElementById(id);
  el.innerHTML = l && l.length ? l.map(elCarte).join("") : `<p class="el-vide">${elE(vide)}</p>`;
}

function elRegle(p) {
  if (!p) return "";
  return `<div class="el-encart"><b class="el-gros">La règle</b>Un match est retenu seulement si les 4 conditions sont remplies :
    <ul><li>l'équipe à domicile marque au moins <b>${elSigne(p.ecart_marques_min)}</b> but de plus par match que la visiteuse ;</li>
    <li>elle encaisse au moins <b>${elNb(Math.abs(p.ecart_encaisses_max))}</b> but de moins par match ;</li>
    <li>elle gagne au moins <b>${elPct(p.victoires_domicile_min, 0)}</b> de ses matchs à domicile ;</li>
    <li>la cote BetPawa de sa victoire est <b>sous ${elNb(p.cote_max_exclue)}</b>.</li></ul>
    <div class="el-note">Moyennes : ${p.fenetre} derniers matchs de la saison au même lieu (au moins ${p.min_matchs}), domicile pour l'équipe qui reçoit, extérieur pour la visiteuse, uniquement avant le match.</div></div>`;
}

function elBilan(b) {
  if (!b || !b.matchs) return `<p class="el-vide">Aucun match terminé avec un pronostic enregistré avant le coup d'envoi pour l'instant.</p>`;
  return `<div class="el-encart"><b class="el-gros">${b.gagnes} gagnés sur ${b.matchs} (${elPct(b.reussite)})</b>
    Pronostics enregistrés avant le coup d'envoi, du ${elE(elJour(b.du))} au ${elE(elJour(b.au))}. Cote moyenne ${elNb(b.cote_moyenne)}.
    ${b.matchs < 100 ? `<div class="el-note">Petit échantillon : le taux réel se stabilisera avec le temps.</div>` : ""}</div>`;
}

function elEtude(e) {
  if (!e) return `<p class="el-vide">Étude indisponible.</p>`;
  const ligne = (x, fort) => `<tr${fort ? ' class="el-fort"' : ""}><td>${elE(x.regle || x.nom || x.saison)}</td><td>${x.n}</td><td>${elPct(x.reussite)}</td></tr>`;
  const et = e.etapes.map((x, i) => ligne(x, i === e.etapes.length - 1)).join("");
  const sa = e.par_saison.map((x) => `<tr><td>${elE(x.saison.slice(0, 2))}-${elE(x.saison.slice(2))}</td><td>${x.n}</td><td>${elPct(x.reussite)}</td></tr>`).join("");
  const ch = e.par_championnat.map((x) => ligne(x)).join("");
  const fin = e.etapes[e.etapes.length - 1];
  return `<div class="el-encart"><b class="el-gros">${elPct(fin.reussite)} de victoires à domicile sur ${fin.n} matchs</b>
      ${e.divisions} championnats européens, du ${elE(elJour(e.du))} au ${elE(elJour(e.au))}. Environ ${e.par_saison_moyenne} matchs retenus par saison ; pire série : ${e.pire_serie_echecs} échecs d'affilée.</div>
    <div class="el-table-zone"><table class="el-table"><tr><th>Règle</th><th>Matchs</th><th>Réussite</th></tr>${et}</table></div>
    <div class="el-table-zone"><table class="el-table"><tr><th>Saison</th><th>Matchs</th><th>Réussite</th></tr>${sa}</table></div>
    <div class="el-table-zone"><table class="el-table"><tr><th>Championnat (20 matchs ou plus)</th><th>Matchs</th><th>Réussite</th></tr>${ch}</table></div>
    <div class="el-note">${(e.avertissements || []).map(elE).join("<br>")}</div>`;
}

function elTheme() {
  const b = document.getElementById("ax-bouton-theme"); if (!b) return;
  const maj = () => { const n = document.body.classList.contains("theme-nuit"); b.textContent = n ? "☀" : "☾"; b.setAttribute("aria-label", n ? "Activer le mode jour" : "Activer le mode nuit"); };
  maj();
  b.addEventListener("click", () => { const n = !document.body.classList.contains("theme-nuit"); document.body.classList.toggle("theme-nuit", n); try { localStorage.setItem(EL_CLE_THEME, n ? "1" : "0"); } catch (e) {} maj(); });
}

async function elCharger() {
  elTheme();
  const maj = document.getElementById("maj");
  try {
    const r = await fetch("data/elites/pronostics.json?t=" + Date.now(), { cache: "no-store" });
    if (!r.ok) throw new Error(r.status);
    const d = await r.json();
    maj.textContent = "Mis à jour le " + new Date(d.genere_le).toLocaleString("fr-FR", { dateStyle: "short", timeStyle: "short" });
    document.getElementById("el-regle").innerHTML = elRegle(d.parametres);
    elListe("el-avenir", d.a_venir, "Aucun match ne remplit la règle pour l'instant. C'est normal : le moteur est rare par construction.");
    elListe("el-encours", d.en_cours, "Aucun match en cours.");
    elListe("el-regles", d.reglees, "Aucun pronostic réglé ces 7 derniers jours.");
    document.getElementById("el-bilan").innerHTML = elBilan(d.bilan);
    document.getElementById("el-etude").innerHTML = elEtude(d.etude);
  } catch (e) {
    maj.textContent = "Données indisponibles pour l'instant.";
  }
}
elCharger();
