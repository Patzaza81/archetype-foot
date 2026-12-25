// Page GEMINI PRONOSTICS (Patrick, 24/12/2026) : lecture seule de data/gemini_pronostics/pronostics.json
// (écrit par `python -m renseignements.gemini_pronostics`). Aucun calcul de pari ici ; aucun moteur ne lit ces données.
const GP_URLS = ["https://raw.githubusercontent.com/Patzaza81/archetype-foot/main/data/gemini_pronostics/pronostics.json", "data/gemini_pronostics/pronostics.json"];
let GP = null, GP_FILTRE = "tout";
const gpE = (x) => String(x == null ? "" : x).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const gpCote = (x) => (Number.isFinite(Number(x)) && x != null ? Number(x).toFixed(2).replace(".", ",") : "—");
function gpHoraire(ko) {          // UTC -> heure du Cameroun (UTC+1)
  const d = new Date(ko); if (Number.isNaN(d.getTime())) return { heure: "—", date: "" };
  const c = new Date(d.getTime() + 3600000);
  return { heure: c.toISOString().slice(11, 16).replace(":", "h"), date: c.toLocaleDateString("fr-FR", { weekday: "short", day: "numeric", month: "short", timeZone: "UTC" }).replace(/\./g, "") };
}
const gpEtat = (f) => (f.statut !== "COMPLET" ? "incomplet" : f.verdict === "RETENU" ? "retenu" : f.pronostic ? "remplace" : "ecarte");
const GP_ONGLETS = [["tout", "Tout"], ["retenu", "Confirmés"], ["remplace", "Améliorés"], ["ecarte", "Refusés"], ["incomplet", "Incomplets"], ["solide", "Solides"], ["fragile", "Fragiles"]];
// Contrôle d'ARCHETYPE sur les vrais matchs : SOLIDE = pari qui tient pour les deux équipes, sans remplacement moins bon
const gpSolide = (f) => { const c = f.controle; return !c || c.etat === "NON VÉRIFIABLE" ? null : c.etat === "SOLIDE" && !c.moins_bon; };
const gpDans = (f, k) => (k === "tout" ? true : k === "solide" ? gpSolide(f) === true : k === "fragile" ? gpSolide(f) === false : gpEtat(f) === k);
function gpControle(f) {
  const c = f.controle; if (!c || !c.dom) return "";
  const fois = (x) => `${x.dom[0]} fois sur ${x.dom[1]} pour ${gpE(f.domicile)} à domicile, ${x.ext[0]} fois sur ${x.ext[1]} pour ${gpE(f.exterieur)} à l'extérieur`;
  const ok = gpSolide(f);
  return `<div class="gp-controle ${ok ? "gp-ok" : "gp-non"}"><b>${ok ? "Solide" : "Fragile"} sur les vrais matchs</b><span>Ce pari est passé ${fois(c)}.</span>` +
    (c.moins_bon ? `<span>Le pari d'ARCHETYPE passait plus souvent : ${fois(c.origine)}.</span>` : "") + `</div>`;
}
const GP_BADGE = { retenu: ["CONFIRMÉ", "mp-tag-ok"], remplace: ["AMÉLIORÉ", "gp-tag-rem"], ecarte: ["REFUSÉ", "mp-tag-non"], incomplet: ["INCOMPLET : à ne pas jouer", "mp-tag-non"] };
const gpRes = (p) => (p && p.resultat ? ` <span class="om-badge om-${p.resultat === "WIN" ? "WIN" : "LOSS"}">${p.resultat === "WIN" ? "GAGNÉ" : "PERDU"}</span>` : "");
// Les origines ne sont jamais mélangées : code d'ARCHETYPE, chiffres d'ARCHETYPE, recherche Google
function gpAnalyse(f) {
  const bloc = (t, x) => (x ? `<details class="mp-det"><summary>${t}</summary><div class="gp-analyse">${gpE(x)}</div></details>` : ""), o = f.origines;
  if (!o || !o.google) return bloc("L'analyse de Gemini", f.analyse);
  return bloc("Trouvé sur Google", `${o.google}\n\nEnquête complète\n${o.enquete || ""}`) + bloc("Les chiffres d'ARCHETYPE", o.donnees) + bloc("La règle d'ARCHETYPE appliquée", o.code);
}
// Audit du pronostic initial : six points, un avis chacun, puis ce qui manque
const GP_AVIS = { SOUTIENT: "✓ soutient", CONTREDIT: "✗ contredit", NEUTRE: "neutre", INTROUVABLE: "introuvable" };
function gpAudit(f) {
  const A = f.audit || []; if (!A.length) return "";
  const nb = (k) => A.filter((a) => a.avis === k).length, p = f.pari, c = p.passages, q = f.pronostic, k = q && q.comparaison, g = f.avis_gemini || {};
  const ligne = (t, x) => (x ? `<div class="gp-absent"><strong>${t}</strong><span>${gpE(x)}</span></div>` : "");
  return `<div class="gp-controle gp-neutre"><b>Audit du pronostic d'ARCHETYPE${f.confiance ? ` : confiance ${gpE(f.confiance.toLowerCase())}` : ""}</b><span>${nb("SOUTIENT")} points le soutiennent, ${nb("CONTREDIT")} le contredisent.</span></div>` +
    `<details class="mp-det"><summary>Détail de l'audit</summary>` + ligne("Pronostic initial", `${p.libelle}, cote ${gpCote(p.cote)} ${c ? ` ; passé ${c.dom[0] + c.ext[0]} fois sur ${c.dom[1] + c.ext[1]} matchs déjà joués (c'est le passé, pas une garantie)` : ""}`) +
    A.map((a) => ligne(`${gpE(a.point.charAt(0) + a.point.slice(1).toLowerCase())} : ${GP_AVIS[a.avis]}`, a.preuve)).join("") +
    (k ? ligne("Pourquoi c'est mieux", `Sur les mêmes ${k.matchs} matchs : ${p.libelle} est passé ${k.initial} fois, ${q.libelle} ${k.autre} fois.`) : "") +
    ligne("Avis de Gemini seul", g.decision && g.decision !== f.decision ? `${g.decision.toLowerCase()}${g.pronostic && g.decision !== "CONFIRMER" ? ` (${g.pronostic.libelle})` : ""} : ${g.raison || ""}` : "") +
    ligne("Informations manquantes", f.inconnues) + ligne("Estimations de Gemini", f.estimations) + ligne("À vérifier", (f.erreurs || []).concat(f.reserves || []).join(", ")) + ligne("Version", f.version_gemini ? `Gemini : ${f.version_gemini} ; code ARCHETYPE ${String(f.version_archetype || "").slice(0, 7)}` : "") + `</details>`;
}
// Importance réelle des absents : une fiche par joueur, puis la conclusion pour le pari
const GP_IMPACT = { "FAVORABLE": ["favorables", "gp-ok"], "DÉFAVORABLE": ["défavorables", "gp-non"], "NEUTRE": ["sans effet notable", "gp-neutre"], "INDÉTERMINÉ": ["effet indéterminé", "gp-neutre"] };
function gpAbsences(f) {
  const a = f.absences; if (!a || !GP_IMPACT[a.bilan]) return "";
  const [mot, cls] = GP_IMPACT[a.bilan], J = a.joueurs || [];
  const ligne = (t, x) => (x ? `<span><b>${t} :</b> ${gpE(x)}</span>` : "");
  const fiche = (j) => `<div class="gp-absent"><strong>${gpE(j.joueur)}</strong><span>${gpE(j.equipe)} · ${gpE(j.poste)}</span>` + ligne("Statistiques", j.stats) + ligne("Statut", `${j.statut}, absence ${String(j.confirmation).toLowerCase()}`) +
    ligne("Remplaçant", j.remplacant) + ligne("Sur le match", j.impact_match) + ligne("Sur le pari", `${j.impact_pari}${j.note ? ` (${j.note})` : j.pourquoi ? `, ${j.pourquoi}` : ""}`) + `</div>`;
  return `<div class="gp-controle ${cls}"><b>Absences : ${J.length ? mot : "aucun absent important connu"}</b>${a.explication ? `<span>${J.length && !a.mesure ? "Avis sans statistiques, à prendre avec prudence : " : ""}${gpE(a.explication)}</span>` : ""}${gpEtat(f) === "remplace" && a.pari_propose === "DÉFAVORABLE" ? "<span>Elles pesaient contre le pari d'origine, qui a été remplacé.</span>" : ""}</div>` +
    (J.length ? `<details class="mp-det"><summary>Joueurs absents importants (${J.length})</summary>${J.map(fiche).join("")}</details>` : "");
}
function gpCarte(f) {
  const h = gpHoraire(f.coup_d_envoi_utc), etat = gpEtat(f), [mot, cls] = GP_BADGE[etat], p = f.pronostic;
  const lien = (u) => { let d = u; try { d = new URL(u).hostname.replace(/^www\./, ""); } catch (e) { return ""; } return `<li><a href="${gpE(u)}" target="_blank" rel="noopener noreferrer">${gpE(d)}</a></li>`; };
  const sources = (f.sources || []).filter((u) => /^https?:\/\//.test(u)).map(lien).join("");
  const s = document.createElement("section"); s.className = "ax-carte"; s.dataset.etat = etat;
  s.innerHTML = `<div class="ax-match"><div class="ax-ligne-match"><span class="ax-equipe ax-dom">${gpE(f.domicile)}</span><div class="ax-horaire"><strong>${f.score ? gpE(f.score.join(" - ")) : gpE(h.heure)}</strong><span>${gpE(h.date)}</span></div><span class="ax-equipe ax-ext">${gpE(f.exterieur)}</span></div>` +
    `<div class="ax-match-bas"><p class="ax-competition">${gpE(f.competition)}</p></div></div><div class="om-corps"><span class="mp-tag ${cls}">${mot}</span>` +
    (p && etat !== "incomplet" ? `<div class="mp-pari-fort"><span class="mp-pari-nom">${gpE(p.libelle)}</span><span class="mp-pari-droite"><span class="mp-cote">${gpCote(p.cote)}</span>${gpRes(p)}</span></div>` : "") +
    (etat !== "incomplet" ? gpControle(f) + gpAudit(f) + gpAbsences(f) : "") +
    (etat !== "retenu" ? `<div class="om-info">Pronostic initial d'ARCHETYPE : ${gpE(f.pari.libelle)} (cote ${gpCote(f.pari.cote)})${gpRes(f.pari)}</div>` : "") +
    (f.raison && etat !== "incomplet" ? `<p class="gp-raison">${gpE(f.raison)}</p>` : "") +
    gpAnalyse(f) +
    (sources ? `<details class="mp-det"><summary>Sources (${(f.sources || []).length})</summary><ul class="el-regle">${sources}</ul></details>` : "") + `</div>`;
  return s;
}
function gpListe(id, liste, vide) {
  const el = document.getElementById(id); el.innerHTML = "";
  if (liste.length) liste.forEach((f) => el.appendChild(gpCarte(f))); else el.innerHTML = `<p class="om-vide">${gpE(vide)}</p>`;
}
function gpRendu() {
  const now = Date.now(), M = GP.matchs || [], ko = (f) => new Date(f.coup_d_envoi_utc).getTime();
  const avenir = M.filter((f) => ko(f) > now), passes = M.filter((f) => ko(f) <= now && f.statut === "COMPLET").reverse();
  const nb = (k) => avenir.filter((f) => gpDans(f, k)).length;
  document.getElementById("gp-onglets").innerHTML = `<div class="om-onglets el-onglets" role="tablist">${GP_ONGLETS.map(([k, t]) => `<button type="button" class="om-onglet${k === GP_FILTRE ? " om-onglet-actif" : ""}" role="tab" aria-selected="${k === GP_FILTRE}" data-gp="${k}">${t} <small>${nb(k)}</small></button>`).join("")}</div>`;
  gpListe("gp-avenir", avenir.filter((f) => gpDans(f, GP_FILTRE)), "Aucun match à venir dans cet onglet.");
  gpListe("gp-passes", passes, "Aucun match joué pour l'instant.");
  const J = passes.map((f) => f.pronostic).filter((p) => p && p.resultat), g = J.filter((p) => p.resultat === "WIN").length;
  const B = GP.bilan && GP.bilan.total && GP.bilan.total.matchs ? GP.bilan : null, l = (t, b) => `<p>${t} : ARCHETYPE ${b.initiaux_gagnes} sur ${b.matchs}${b.finaux ? `, après audit ${b.finaux_gagnes} sur ${b.finaux}` : ""}</p>`;
  document.getElementById("gp-bilan").innerHTML = B ? `<div class="mp-verdict mp-ok"><b class="mp-gros">Pronostics gagnés, avant et après l'audit</b>${l("Tous", B.total)}${B.CONFIRMER.matchs ? l("Confirmés", B.CONFIRMER) : ""}${B["AMÉLIORER"].matchs ? l("Améliorés", B["AMÉLIORER"]) : ""}${B.REFUSER.matchs ? `<p>Refusés : ${B.refus.justifies} à raison (le pari d'ARCHETYPE a perdu), ${B.refus.a_tort} à tort.</p>` : ""}</div>` : J.length ? `<div class="mp-verdict mp-ok"><b class="mp-gros">${g} gagnés sur ${J.length}</b><p>Pronostics donnés avant le coup d'envoi, 7 derniers jours.</p></div>` : "";
}
function gpTheme() {
  const b = document.getElementById("ax-bouton-theme"); if (!b) return;
  const applique = (n) => { document.body.classList.toggle("theme-nuit", n); b.textContent = n ? "☀" : "☾"; b.setAttribute("aria-label", n ? "Activer le mode clair" : "Activer le mode nuit"); };
  let nuit = false; try { nuit = localStorage.getItem("archetype_theme_nuit") === "1"; } catch (e) { /* stockage indisponible */ }
  applique(nuit);
  b.addEventListener("click", () => { const n = !document.body.classList.contains("theme-nuit"); try { localStorage.setItem("archetype_theme_nuit", n ? "1" : "0"); } catch (e) { /* ignoré */ } applique(n); });
}
gpTheme();
(function gpLire(i) {
  if (i >= GP_URLS.length) { document.getElementById("maj").textContent = "Aucune analyse publiée pour l'instant."; return; }
  fetch(`${GP_URLS[i]}?t=${Date.now()}`, { cache: "no-store" }).then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); }).then((d) => {
    GP = d;
    document.getElementById("gp-onglets").addEventListener("click", (ev) => { const b = ev.target.closest("[data-gp]"); if (b) { GP_FILTRE = b.dataset.gp; gpRendu(); } });
    gpRendu();
    const h = gpHoraire(d.genere_le);
    document.getElementById("maj").textContent = `Dernière analyse : ${h.date} à ${h.heure}${d.restants ? ` · ${d.restants} matchs encore à analyser` : ""}`;
  }).catch(() => { if (!GP) gpLire(i + 1); });
})(0);
