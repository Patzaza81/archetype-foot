// Page PAT SÉLECTION (matrice des profils de Patrick ; onglet Robustes : étoile en or = plus de 1,5 de l'onglet Catégories, 13/12/2026) : lecture seule de data/pat_selection/<cas>/pronostics.json (écrit par
// `python -m pat_selection.suivi`). Deux cas, deux onglets (Patrick, 12/12/2026) : « Buts » (matrice d'origine) et « Buts + points » ; « Robustes » ; « Classement » (Patrick, 15/12/2026 ; règle +1,0 depuis le 16/12/2026, reprise par Robustes). Cartes construites comme celles d'Analyse Verdict (archetype_verif.js) ; aucun calcul ici.
const PT_CLE_THEME = "archetype_theme_nuit";
let PT_DONNEES = null;
const PT_CAS = [["buts", "Buts"], ["points", "Buts + points"], ["robustes", "Robustes"], ["classement", "Classement"], ["btts", "Les deux marquent"]];
const ptRobuste = () => !!(PT_DONNEES && PT_DONNEES.variante === "robustes");
const ptClassementCas = () => !!(PT_DONNEES && PT_DONNEES.variante === "classement");
const ptDeux = () => !!(PT_DONNEES && PT_DONNEES.variante === "btts");   // onglet « Les deux marquent » (Patrick, 23/12/2026)
const ptAvance = (v) => (v == null ? "—" : (v > 0 ? "+" : v < 0 ? "−" : "") + fr(Math.abs(v), 1));
let PT_VARIANTE = "buts";
const PT_TOUTES = {};        // cas -> données
let PT_ONGLET = "tout";
let PT_CAT = false;          // bouton « Catégories seulement »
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
// ---------- Profil et étude du match ----------
const PT_EQUIPE = { dom_marque: ["dom", "marque", "chez lui"], dom_encaisse: ["dom", "encaisse", "chez lui"], ext_marque: ["ext", "marque", "dehors"], ext_encaisse: ["ext", "encaisse", "dehors"], dom_points: ["dom", "points", "chez lui"], ext_points: ["ext", "points", "dehors"] };
function ptProfil(f, attendus = true) {   // le profil en une phrase : ce que la carte affiche, et le sens de chaque condition
  if (!f.profil || !(f.conditions || []).length) return `<div class="om-info">Pas de profil Pat sélection pour ce match (moins de ${ptE(((PT_DONNEES && PT_DONNEES.parametres) || {}).n_min || 5)} matchs au même lieu cette saison) : seul le pari à l'étoile, venu de l'onglet Catégories, est proposé.</div>`;
  const C = {}; (f.conditions || []).forEach((c) => { C[c.mesure] = c; });
  const bout = (k) => { const c = C[k] || {}, [, verbe] = PT_EQUIPE[k]; return `${verbe} <b>${c.sens === ">=" ? "≥" : "≤"} ${fr(c.valeur, 1)}</b>`; };
  const pts = (k) => { const c = C[k]; return c ? `, <b>${c.sens === ">=" ? "≥" : "≤"} ${fr(c.valeur, 1)}</b> point par match` : ""; };
  return `<div class="om-info">Profil de la carte : <b>${ptE(f.domicile)}</b> chez lui ${bout("dom_marque")}, ${bout("dom_encaisse")}${pts("dom_points")} (${ptE(f.n_dom)} matchs) ; ` +
    `<b>${ptE(f.exterieur)}</b> dehors ${bout("ext_marque")}, ${bout("ext_encaisse")}${pts("ext_points")} (${ptE(f.n_ext)} matchs). Points : 3 par victoire, 1 par nul. ` +
    `<b>${ptE(Number(f.matchs_historiques || 0).toLocaleString("fr-FR"))}</b> match${f.matchs_historiques > 1 ? "s" : ""} passé${f.matchs_historiques > 1 ? "s" : ""} au même profil.</div>` + (attendus ? ptAttendus(f) : "");
}
function ptAttendus(f) {         // buts attendus = moyenne des matchs passés au même profil (Patrick, 13/12/2026)
  const a = f.attendus; if (!a) return "";
  return `<div class="om-info pt-attendus">Buts attendus d'après ces matchs : <b>${ptE(f.domicile)} ${fr(a.dom, 2)}</b> – <b>${fr(a.ext, 2)} ${ptE(f.exterieur)}</b>, ` +
    `soit <b>${fr(a.total, 2)} buts</b> par match en moyenne.</div>`;
}
function ptCle(f) {             // plaque repliée : une seule ligne utile (buts attendus du profil)
  const a = f.attendus; if (!a) return "";
  return `<div class="pt-cle">Buts attendus : <b>${fr(a.dom, 1)} – ${fr(a.ext, 1)}</b> (${fr(a.total, 1)} au total)</div>`;
}
// Filtre du championnat sur le moins de 3,5 (Patrick, 14/12/2026, MODE TEST, filtre_championnat.py) : affiché seulement, rien n'est retiré.
function ptFiltreChamp(p) {
  const F = p && p.filtre_championnat; if (!F) return "";
  const B = (PT_DONNEES && PT_DONNEES.filtre_championnat) || {}, s = B.seuil != null ? fr(B.seuil, 1) : "3,0";
  if (F.garde == null) return `<div class="om-info">Filtre du championnat (test) : moyenne inconnue (moins de ${ptE(F.matchs_min)} matchs joués cette saison).</div>`;
  return `<div class="om-info">Filtre du championnat (test) : ${ptE(F.competition || "championnat")} à <b>${fr(F.moyenne, 2)}</b> buts par match cette saison, ` +
    `${F.garde ? `✅ <b>gardé</b> (moins de ${s})` : `⚠️ <b>écarté</b> (${s} ou plus)`}. Rien n'est retiré : la décision est comptée à part.</div>`;
}
function ptEpreuves(f) {         // onglet Robustes : chaque candidat des deux onglets et ses épreuves
  const P = (PT_DONNEES && PT_DONNEES.parametres) || {};
  const onglet = (o) => (o || []).map((k) => (k === "buts" ? "Buts" : k === "categories" ? "Onglet Catégories d'Analyse Verdict" : "Buts + points")).join(" et ");
  const cands = (f.marches || []).filter((r) => (r.onglets || []).length && r.admis);       // seuls les marchés qui passent (Patrick, 14/12/2026)
  const lignes = cands.map((r) => {
    const etat = `<span class="el-ok">${r.filtre_moins35 ? "Passe le filtre" : "Passe tout"}</span>`;
    return `<tr${r.admis ? ' class="el-fort"' : ""}><td style="text-align:left">${ptE(ptLibelle(r.marche))}<br><small>${ptE(onglet(r.onglets))}</small></td><td>${ptPct(r.taux, 1)}<br><small>${ptE(r.pire || "")}</small></td><td>${fr(r.cote)}</td><td>${etat}</td></tr>`;
  });
  const etoiles = (f.paris || []).filter((p) => p.etoile).map((p) => {
    const c = p.categories_plus15 || {};
    return `<div class="om-info"><span class="pt-etoile" aria-hidden="true">★</span> <b>${ptE(ptLibelle(p.marche))}</b> : pari de l'onglet Catégories d'Analyse Verdict, repris tel quel (cote ${fr(c.cote)}, catégorie ${ptPct(c.taux, 1)}${c.verdict ? `, ${ptE(c.verdict.toLowerCase())}` : ""}).${p.epreuves ? " Il passe aussi toutes les épreuves de Robustes." : " Il ne passe pas par les épreuves : sa règle est celle de l'onglet Catégories."}</div>`;
  }).join("") + (f.paris || []).filter((p) => p.categories_moins35).map((p) => {
    const c = p.categories_moins35 || {}, t = p.filtre_moins35;
    const base = `<b>${ptE(ptLibelle(p.marche))}</b> : pari de l'onglet Catégories d'Analyse Verdict (cote ${fr(c.cote)}, catégorie ${ptPct(c.taux, 1)}${c.verdict ? `, ${ptE(c.verdict.toLowerCase())}` : ""})`;
    if (!t) return `<div class="om-info">${base}, qui passe toutes les épreuves de Robustes (au pire ${ptPct(p.taux, 1)}).</div>` + ptFiltreChamp(p);
    const calc = Object.entries(t.ext_calculs || {}).filter(([, v]) => v != null).map(([k, v]) => `${ptE(k)} ${fr(v, 2)}`).join(" ; ");
    return `<div class="om-info">${base}, qui passe le filtre du −3,5 : ${ptE(f.domicile)} marque <b>${fr(t.dom_marque, 2)}</b> but par match à domicile ` +
      `(${fr(P.moins35_filtre && P.moins35_filtre.dom_marque_max, 1)} au plus) ; ${ptE(f.exterieur)} est attendu à <b>${fr(t.ext_attendus, 2)}</b> but au plus ` +
      `(${fr(P.moins35_filtre && P.moins35_filtre.ext_attendus_max, 1)} au plus ; le plus haut de : ${calc}).</div>` + ptFiltreChamp(p);
  }).join("");
  if (!cands.length) return etoiles;
  let h = etoiles + (f.classement ? ptTeteClassement(f) : "") + ptTable("Les pronostics retenus pour ce match", `Seuls les pronostics qui passent toutes les épreuves${P.moins35_filtre ? " (ou le filtre, pour le moins de 3,5 buts de l'onglet Catégories)" : ""} sont affichés. Chaque épreuve doit dépasser ${ptPct(P.seuil)} ; « pire » = la plus basse.`, ["Pronostic", "Pire épreuve", "Cote", "Décision"], lignes);
  (f.paris || []).filter((p) => p.epreuves).forEach((p) => {
    const L = (p.epreuves || []).map((e) => "avance_min" in e
      ? `<tr><td style="text-align:left">${ptE(e.epreuve)}</td><td>${e.avance == null ? "inconnue" : `${ptAvance(e.avance)} pt/match`}</td><td>${e.passe ? `<span class="el-ok">≥ ${ptAvance(e.avance_min)}</span>` : `<span class="el-non">${ptE(e.raison || "non")}</span>`}</td></tr>`
      : e.valeur != null
      ? `<tr><td style="text-align:left">${ptE(e.epreuve)}</td><td>${fr(e.valeur, 1)} pt/match</td><td>${e.passe ? `<span class="el-ok">≤ ${fr(e.limite, 1)}</span>` : `<span class="el-non">&gt; ${fr(e.limite, 1)}</span>`}</td></tr>`
      : `<tr><td style="text-align:left">${ptE(e.epreuve)}</td><td>${ptPct(e.taux, 1)}</td><td>${e.taux == null ? "—" : `${ptE(e.reussis)}/${ptE(e.matchs)}`}</td></tr>`);
    h += `<details class="pt-epreuves"><summary>Toutes les épreuves : ${ptE(ptLibelle(p.marche))} (${(p.epreuves || []).length})</summary>${ptTable("", "", ["Épreuve", "Réussite", "Matchs"], L)}</details>`;
  });
  return h;
}
function ptTeteClassement(f) {   // phrase du classement avant le match (onglets Classement et Robustes)
  const C = f.classement || {}, d = C.dom || {}, e = C.ext || {};
  const pm = (x) => (x && x.joues ? fr(x.points / x.joues, 2) : "—");
  return `<div class="om-info">Classement avant le match : <b>${ptE(f.domicile)}</b> ${ptE(d.points)} points en ${ptE(d.joues)} matchs (${pm(d)} par match), ` +
    `<b>${ptE(f.exterieur)}</b> ${ptE(e.points)} points en ${ptE(e.joues)} matchs (${pm(e)} par match). ` +
    `Avance de ${ptE(f.domicile)} : <b>${ptAvance(C.avance)} point par match</b> (${ptE(C.ecart_points > 0 ? "+" : "")}${ptE(C.ecart_points)} points).</div>`;
}
function ptClassement(f) {       // onglet Classement (Patrick, 15/12/2026) : la matrice Buts, puis l'avance au classement exigée par marché
  const P = (PT_DONNEES && PT_DONNEES.parametres) || {};
  const tete = ptTeteClassement(f);
  const lignes = (f.marches || []).map((r) => {
    const k = r.classement || {}, matrice = r.retenu_matrice;
    const etat = r.admis ? `<span class="el-ok">Validé</span>` : !matrice ? `<span class="el-non">Matrice : non</span>` :
      !k.passe ? `<span class="el-non">Classement : non</span>` : `<span class="om-ko">Cote &lt; ${fr(P.cote_min)}</span>`;
    const av = r.marche === "dc_x2" ? `${ptAvance(k.avance)}<br><small>pour ${ptE(f.exterieur)}</small>` : ptAvance(k.avance);
    return `<tr${r.admis ? ' class="el-fort"' : ""}><td style="text-align:left">${ptE(ptLibelle(r.marche))}</td><td>${ptPct(r.taux, 1)}</td><td>${av}</td><td>${k.avance_min == null ? "jamais" : ptAvance(k.avance_min)}</td><td>${fr(r.cote)}</td><td>${etat}</td></tr>`;
  });
  return tete + ptTable("Le classement pour ce match", `Validé si la matrice dépasse ${ptPct(P.seuil)}, si l'avance atteint le minimum du marché, et si la cote BetPawa atteint ${fr(P.cote_min)}.`,
    ["Marché", "Matrice", "Avance", "Minimum", "Cote", "Décision"], lignes);
}
function ptDeuxPhrase(f) {       // la phrase clé, visible sans déplier
  const C = f.classement || {}, d = C.dom || {}, x = C.ext || {}, k = (f.conditions || []).find((c) => c.cle === "domicile_marque") || {}, v = k.valeur || [], n = Math.abs(C.ecart_points || 0);
  return `<div class="pt-cle">${ptE(f.domicile)} a marqué dans <b>${ptE(v[0])} de ses ${ptE(v[1])} matchs</b> à domicile · <b>${ptE(n)} point${n > 1 ? "s" : ""} d'écart</b> au classement (${ptE(d.points)} contre ${ptE(x.points)})</div>`;
}
function ptDeuxEtude(f) {
  const P = (PT_DONNEES && PT_DONNEES.parametres) || {}, L = f.meme_lieu || {}, sur = (v) => (v ? `${ptE(v[0])} sur ${ptE(v[1])}` : "—");
  const nom = { cote: `Cote entre ${fr(P.cote_min)} et ${fr(P.cote_max)}`, domicile_marque: `${ptE(f.domicile)} marque dans ${ptPct(P.part_min)} de ses matchs à domicile, ou plus`, ecart: `Moins de ${ptE(P.ecart_max)} points d'écart au classement` };
  const val = (c) => (c.valeur == null ? "—" : c.cle === "cote" ? fr(c.valeur) : c.cle === "domicile_marque" ? sur(c.valeur) : `${ptE(c.valeur)} pt${c.valeur > 1 ? "s" : ""}`);
  return ptTable("Pourquoi ce pari", "Les trois conditions doivent être remplies.", ["Condition", "Ce match", ""], (f.conditions || []).map((c) => `<tr><td style="text-align:left">${nom[c.cle] || ptE(c.cle)}</td><td>${val(c)}</td><td>${c.passe ? `<span class="el-ok">Oui</span>` : `<span class="el-non">Non</span>`}</td></tr>`)) +
    `<div class="om-info">Pour information : les deux équipes ont marqué dans ${sur(L.dom)} matchs de ${ptE(f.domicile)} à domicile et ${sur(L.ext)} de ${ptE(f.exterieur)} à l'extérieur ; ${ptE(f.exterieur)} a marqué dans ${sur(L.ext_marque)} de ces matchs.</div>`;
}
function ptEtude(f) {            // les 10 marchés de la matrice pour ce match
  if (ptDeux()) return ptDeuxEtude(f);
  if (ptRobuste()) return ptEpreuves(f);
  if (ptClassementCas()) return ptClassement(f);
  const P = (PT_DONNEES && PT_DONNEES.parametres) || {};
  const lignes = (f.marches || []).map((r) => {
    const filtre = r.filtre_plus15 && !r.filtre_plus15.passe && r.retenu;
    const etat = r.admis ? `<span class="el-ok">Admis</span>` : filtre ? `<span class="el-non">Filtre +1,5</span><br><small>${ptE((r.filtre_plus15.raisons || []).join(" ; "))}</small>` :
      r.retenu ? `<span class="om-ko">Cote &lt; ${fr(P.cote_min)}</span>` : `<span class="el-non">Non</span>`;
    return `<tr${r.admis ? ' class="el-fort"' : ""}><td style="text-align:left">${ptE(ptLibelle(r.marche))}</td><td>${ptPct(r.taux, 1)}<br><small>${ptE(r.reussis)}/${ptE(f.matchs_historiques)}</small></td><td>${fr(r.cote)}</td><td>${etat}</td></tr>`;
  });
  return ptTable("La matrice pour ce match", `Retenu si la réussite dépasse ${ptPct(P.seuil)} ; admis si la cote BetPawa atteint ${fr(P.cote_min)}.`, ["Marché", "Réussite", "Cote", "Décision"], lignes);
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
  return `<div class="vf-cat-marches" role="list" aria-label="Paris admis pour ce match">${(f.paris || []).map((p) => {
    const g = p.resultat ? p.resultat === "WIN" : null;
    const badge = fin && g != null ? `<span class="om-badge om-${g ? "WIN" : "LOSS"}">${g ? "GAGNÉ" : "PERDU"}</span>` : "";
    const star = p.etoile ? `<span class="pt-etoile" title="Plus de 1,5 buts de l'onglet Catégories d'Analyse Verdict" aria-label="Étoile : onglet Catégories">★</span> ` : "";
    const taux = p.etoile && !p.epreuves ? "Catégories" : p.filtre_moins35 ? "Catégories" : ptDeux() ? "3 conditions sur 3" : ptPct(p.taux);   // plaque allégée (Patrick, 15/12/2026) : un seul chiffre ; le détail (pire épreuve, filtre) est dans le dépliage
    return `<span class="vf-cat-chip${p.etoile ? " pt-chip-etoile" : ""}" role="listitem"><span class="vf-cat-nom">${star}${ptE(ptLibelle(p.marche))}</span><span class="vf-cat-cote"><span class="pm-cote">Cote <span class="pm-n">${fr(p.cote)}</span></span><span class="pm-sep"> · </span><span class="pm-source">${taux}${p.filtre_championnat && p.filtre_championnat.garde != null ? (p.filtre_championnat.garde ? " ✅" : " ⚠️") : ""}</span></span>${badge}</span>`;
  }).join("")}</div>`;
}
function ptCarte(f) {
  const m = ptMatch(f), h = horaire(m.coup_d_envoi_utc), fin = m.statut === "termine" && m.resultat;
  const section = document.createElement("section"); section.className = "ax-carte ax-replie"; section.setAttribute("aria-expanded", "false");
  // Plaque allégée (Patrick, 15/12/2026) : repliée = les paris (marché, cote, réussite, ✅/⚠️) et les buts attendus ; tout le reste est dans le dépliage.
  let corps = ptChips(f, fin) + (ptDeux() ? ptDeuxPhrase(f) : ptCle(f));
  if (m.statut === "en_cours_ou_resultat_attendu") corps += `<div class="om-info">Coup d'envoi passé : résultat pas encore enregistré.</div>`;
  corps += `<span class="pt-voir" aria-hidden="true">Toucher la plaque pour le détail ▾</span>` +
    `<div class="pt-detail">${f.categories ? `<span class="om-acc">Match de l'onglet Catégories</span>` : ""}${ptDeux() ? "" : ptProfil(f, false)}${ptEtude(f)}</div>`;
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
// ---------- Onglets (un par marché), verdict, chiffres ----------
function ptFiltre(liste, onglet, cat = PT_CAT) { return (liste || []).filter((f) => (!cat || f.categories) && (onglet === "tout" || (f.paris || []).some((p) => p.marche === onglet))); }
function ptNbParis(liste, onglet, cat = PT_CAT) { return ptFiltre(liste, onglet, cat).reduce((s, f) => s + (f.paris || []).filter((p) => onglet === "tout" || p.marche === onglet).length, 0); }
function ptBarre(d) {
  const onglets = [{ cle: "tout", libelle: "Tout" }, ...(d.marches || [])];
  const cat = `<button type="button" class="om-onglet pt-cat${PT_CAT ? " om-onglet-actif" : ""}" aria-pressed="${PT_CAT}" data-ptcat="1">Catégories seulement <small>${ptNbParis(d.a_venir, "tout", true)}</small></button>`;
  return `<div class="om-onglets el-onglets" role="tablist">${cat}${onglets.map((o) => `<button type="button" class="om-onglet${o.cle === PT_ONGLET ? " om-onglet-actif" : ""}" role="tab" aria-selected="${o.cle === PT_ONGLET}" data-pt="${ptE(o.cle)}">${ptE(o.libelle)} <small>${ptNbParis(d.a_venir, o.cle)}</small></button>`).join("")}</div>`;
}
function ptListe(id, liste, vide) {
  const el = document.getElementById(id); if (!el) return;
  el.innerHTML = "";
  if (liste && liste.length) liste.forEach((f) => el.appendChild(ptCarte(f)));
  else el.innerHTML = `<p class="om-vide">${ptE(vide)}</p>`;
}
function ptFiltre15(P) {         // filtre du plus de 1,5 (Patrick, 13/12/2026, choix B)
  const F = P.plus15_filtre; if (!F) return "";
  return `<p><b>Filtre du plus de 1,5 buts</b> : il n'est admis que si le <b>profil total</b> (buts marqués et encaissés des deux équipes, additionnés) atteint <b>${fr(F.total_min, 1)}</b> ` +
    `et, quand le championnat est dans la base Football-Data, s'il a fini avec 2 buts ou plus dans au moins <b>${ptPct(F.championnat_min)}</b> de ses matchs des deux dernières années. ` +
    `Sans ce filtre, le plus de 1,5 de la matrice ne réussissait pas mieux qu'un plus de 1,5 pris au hasard (rejeu 2012-2026). Les ★ étoiles de l'onglet Catégories ne sont pas concernées.</p>`;
}
function ptVerdict(d) {
  const P = d.parametres || {}, b = P.base || {}, L = ptFiltre(d.a_venir, PT_ONGLET), n = ptNbParis(d.a_venir, PT_ONGLET);
  const pts = (P.mesures || []).includes("dom_points");
  const quoi0 = pts ? "buts marqués et encaissés, et points par match (3 par victoire, 1 par nul)," : "buts marqués et encaissés";
  const intro = `<p><b>${ptE(P.libelle || "")}</b> : pour chaque match, la matrice prend le profil de la carte : ${quoi0} de l'équipe qui reçoit, à domicile, et de celle qui se déplace, à l'extérieur ` +
    `(${ptE(P.fenetre)} derniers matchs de la saison à ce lieu, ${ptE(P.n_min)} au moins). Elle cherche les matchs passés au profil au moins aussi marqué ` +
    `(${ptE(Number(b.matchs || 0).toLocaleString("fr-FR"))} matchs Football-Data depuis 2005, la saison en cours et l'archive BetPawa) et mesure la réussite de chaque marché. ` +
    `Marché retenu si sa réussite dépasse <b>${ptPct(P.seuil)}</b>, admis si sa cote BetPawa atteint <b>${fr(P.cote_min)}</b>. La cote n'intervient qu'à l'admission.</p>` + ptFiltre15(P);
  let intro2 = ptRobuste() ? `<p><b>Robustes</b> : tous les pronostics des onglets Buts et Buts + points passent des épreuves, et seuls ceux qui les réussissent <b>toutes</b> (chacune au-dessus de <b>${ptPct(P.seuil)}</b>) sont affichés : ` +
    `1) la réussite dans les deux onglets ; 2) le retrait d'un match passé gagnant ; 3) la constance avant et depuis ${ptE(String(P.coupure || "").slice(0, 4))} ; ` +
    `4) les profils voisins (chaque valeur bougée de ${fr(P.pas, 1)}, dans les deux sens) ; 5) les vrais matchs des deux équipes (liste de la carte, à domicile et à l'extérieur)` +
    (P.x1_points_ext_max != null ? ` ; 6) pour les X1 (victoire domicile, double chance X1, X1 + plus de 1,5, X1 + moins de 4,5) : l'équipe qui se déplace a pris <b>${fr(P.x1_points_ext_max, 1)} point par match ou moins</b> à l'extérieur` : "") +
    (P.avance_classement ? ` ; 7) l'<b>avance au classement</b> (règle de l'onglet Classement) : double chance X1 / X2 et combinés X1 seulement si l'équipe choisie a ` +
    `<b>${ptAvance((P.avance_classement.avance_min || {}).dc_x1)} point par match</b> d'avance au moins (${ptE(P.avance_classement.j_min)} matchs joués minimum) (la victoire domicile reste comme avant, sans cette épreuve)` : "") + `. ` +
    `Le pourcentage affiché est la <b>pire</b> épreuve. La cote n'entre dans aucune épreuve.</p>` + ptFiltre15(P) +
    (P.etoile_categories ? `<p><span class="pt-etoile" aria-hidden="true">★</span> <b>Étoile en or</b> : le <b>plus de 1,5 buts de l'onglet Catégories</b> d'Analyse Verdict, le marché qui réussit le mieux en réel, est ajouté tel quel ` +
    `(même règle et même cote que l'onglet Catégories, sans les épreuves). S'il passe aussi les épreuves, le pourcentage « au pire » reste affiché. Son bilan réel est compté à part.</p>` : "") +
    (P.moins35_filtre ? `<p><b>Moins de 3,5 buts de l'onglet Catégories, filtré</b> : le moins de 3,5 buts proposé par l'onglet Catégories entre seulement si ` +
    `l'équipe qui reçoit marque <b>${fr(P.moins35_filtre.dom_marque_max, 1)} but par match ou moins</b> à domicile, et si l'équipe qui se déplace est attendue à ` +
    `<b>${fr(P.moins35_filtre.ext_attendus_max, 1)} but ou moins</b>. Pour garder une marge, on prend le plus haut de trois calculs : les matchs passés au profil Buts, ` +
    `au profil Buts + points, et la moyenne entre ses buts marqués à l'extérieur et les buts encaissés à domicile par l'équipe qui reçoit. Cote de l'onglet Catégories ; bilan réel compté à part.</p>` : "") +
    (P.moins35_categories ? `<p><b>Moins de 3,5 buts de l'onglet Catégories</b> : quand l'onglet Catégories d'Analyse Verdict propose le moins de 3,5 buts, il passe les épreuves 1 à 5 ` +
    `et entre dans Robustes seulement s'il les réussit <b>toutes</b> (cote de l'onglet Catégories). Sans profil Pat sélection (moins de ${ptE(P.n_min)} matchs au même lieu), il ne peut pas être testé et n'entre pas.</p>` : "") : intro;
  if (ptClassementCas()) {
    const A = P.avance_min || {}, lib = (k) => ptE(ptLibelle(k)), mini = (k) => (A[k] == null ? "jamais validé" : `${ptAvance(A[k])} point par match`);
    intro2 = `<p><b>Classement</b> : les pronostics de la matrice <b>Buts</b> pour la victoire, la double chance et les combinés, validés seulement si ` +
      `l'<b>avance au classement</b> est assez grande. Avance = points par match de l'équipe qui reçoit moins ceux de l'équipe qui se déplace, sur toute la saison ` +
      `(exemple : 29 points en 14 matchs contre 24 en 14 = +0,4). Chaque équipe doit avoir joué au moins ${ptE(P.j_min)} matchs.</p>` +
      `<p>Avance minimum : ` +
      Object.keys(A).map((k) => `${lib(k)} <b>${mini(k)}</b>${k === "dc_x2" ? " (en faveur de l'équipe qui se déplace)" : ""}`).join(" ; ") + `.</p>` +
      `<p>Pourquoi +1,0 : sur les vrais pronostics d'Analyse Verdict (12/11 au 14/12/2026), avec +1,0 point par match d'avance ou plus, ` +
      `330 paris ont réussi à <b>73,9 %</b> (rendement +3,8 %) ; en dessous, 938 paris à 65,8 % (−6,7 %). La victoire domicile reste refusée : ` +
      `64,2 % seulement, même avec +1,0 d'avance.</p>`;
  }
  if (ptDeux()) {
    const E = d.etude || {}, g = E.regle || {}, t = ((g.periodes || {}).test) || {}, q = E.ecart_trop_grand || {};
    intro2 = `<p><b>Les deux équipes marquent</b> : proposé seulement si trois conditions sont réunies : 1) cote BetPawa entre <b>${fr(P.cote_min)}</b> et <b>${fr(P.cote_max)}</b> ; ` +
      `2) l'équipe qui reçoit a marqué dans au moins <b>${ptPct(P.part_min)}</b> de ses matchs à domicile ; 3) moins de <b>${ptE(P.ecart_max)} points d'écart</b> au classement ` +
      `(${ptE(P.n_min)} matchs au moins à son lieu pour chaque équipe).</p>` +
      (g.paris ? `<details class="mp-det"><summary>Ce que l'étude a montré</summary><p>Sur les matchs passés du 28/09 au 22/12/2026 : <b>${ptE(g.gagnes)} sur ${ptE(g.paris)}</b> (${ptPct(g.reussite)}), dont ${ptE(t.gagnes)} sur ${ptE(t.paris)} sur la dernière période, jamais utilisée pour trouver la règle. ` +
        `Avec 10 points d'écart ou plus, le même pari tombe à ${ptPct(q.reussite)}. Cette étude ne compte pas comme un résultat réel : le bilan de l'onglet, plus bas, part du 23/12/2026.</p></details>` : "");
  }
  const quoi = PT_CAT ? " (matchs de l'onglet Catégories)" : "";
  if (n) return `<div class="mp-verdict mp-ok"><b class="mp-gros">${n} pari${n > 1 ? "s" : ""} admis sur ${L.length} match${L.length > 1 ? "s" : ""}${quoi}</b>${intro2}</div>`;
  return `<div class="mp-verdict"><b class="mp-gros">Aucun pari admis pour l'instant</b>${intro2}</div>`;
}
function ptChiffres(d) {
  const nomCas = ((d.parametres || {}).libelle) ? ` — ${ptE(d.parametres.libelle)}` : "";
  const B = d.bilan || {}, T = B.tout || {}, O = PT_ONGLET;
  const C = B.categories || {}, PM = PT_CAT ? B.par_marche_categories || {} : B.par_marche || {};
  const lignes = [["tout", "Tous les paris (tous les matchs)", T], ["tout", "Tous les paris (matchs Catégories)", C],
    ...(B.etoiles && B.etoiles.paris ? [["plus15", "★ Plus de 1,5 buts de l'onglet Catégories (étoile)", B.etoiles]] : []),
    ...(d.marches || []).map((m) => [m.cle, `${m.libelle}${PT_CAT ? " (Catégories)" : ""}`, PM[m.cle] || {}])]
    .filter(([k, , b]) => (O === "tout" || k === O || k === "tout") && b.paris > 0);
  if (!T.paris) return `<div class="om-bloc"><div class="om-bloc-titre">Résultats réels de Pat sélection${nomCas}</div><div class="om-info">Aucun match terminé avec un pari enregistré avant le coup d'envoi pour l'instant.</div></div>`;
  const rd = (r) => (r == null ? "—" : (r >= 0 ? "+" : "−") + ptPct(Math.abs(r), 1));
  return ptTable(`Résultats réels de Pat sélection${nomCas}`, `Paris enregistrés avant le coup d'envoi, matchs terminés (${ptE(ptJourLong(T.du))} → ${ptE(ptJourLong(T.au))}). Rendement = gain moyen pour une mise de 1.`,
    ["Paris", "Matchs", "Paris joués", "Gagnés", "Réussite", "Cote moyenne", "Rendement"],
    lignes.map(([k, t, b]) => `<tr${k === "tout" ? ' class="el-fort"' : ""}><td style="text-align:left">${ptE(t)}</td><td>${b.matchs}</td><td>${b.paris}</td><td>${b.gagnes}</td><td>${ptPct(b.reussite, 1)}</td><td>${fr(b.cote_moyenne)}</td><td>${rd(b.rendement)}</td></tr>`));
}
function ptBarreCas() {
  return `<div class="om-onglets pt-cas" role="tablist" aria-label="Cas de la matrice">${PT_CAS.map(([k, t]) => {
    const d = PT_TOUTES[k];
    return `<button type="button" class="om-onglet${k === "btts" ? " adm-onglet" : ""}${k === PT_VARIANTE ? " om-onglet-actif" : ""}" role="tab" aria-selected="${k === PT_VARIANTE}" data-ptcas="${k}"${d ? "" : " disabled"}>${k === "btts" ? "★ " : ""}${t} <small>${d ? ptNbParis(d.a_venir, "tout") : "—"}</small></button>`;
  }).join("")}</div>`;
}
function ptRendu() {
  const d = PT_DONNEES;
  document.getElementById("pt-cas").innerHTML = ptBarreCas();
  document.getElementById("pt-onglets").innerHTML = ptBarre(d);
  document.getElementById("pt-verdict").innerHTML = ptVerdict(d);
  ptListe("pt-avenir", ptFiltre(d.a_venir, PT_ONGLET), "Aucun match à venir pour cet onglet.");
  ptListe("pt-encours", ptFiltre(d.en_cours, PT_ONGLET), "Aucun match en cours.");
  ptListe("pt-regles", ptFiltre(d.reglees, PT_ONGLET), "Aucun pari réglé ces 7 derniers jours.");
  document.getElementById("pt-chiffres").innerHTML = ptChiffres(d);
}
function ptAffiche(toutes) {
  Object.assign(PT_TOUTES, toutes);
  const h = (location.hash || "").slice(1), [cas, voulu] = h.includes("/") ? h.split("/") : ["", h];      // #points/btts ; ancien lien #btts
  if (PT_TOUTES[cas]) PT_VARIANTE = cas; else if (!PT_TOUTES[PT_VARIANTE]) PT_VARIANTE = Object.keys(PT_TOUTES)[0];
  const d = PT_DONNEES = PT_TOUTES[PT_VARIANTE];
  if (voulu === "tout" || (d.marches || []).some((o) => o.cle === voulu)) PT_ONGLET = voulu;
  const hash = () => { try { history.replaceState(null, "", `#${PT_VARIANTE}/${PT_ONGLET}`); } catch (e) { /* ignoré */ } };
  document.getElementById("pt-cas").addEventListener("click", (ev) => {
    const b = ev.target.closest("[data-ptcas]"); if (!b || !PT_TOUTES[b.dataset.ptcas]) return;
    PT_VARIANTE = b.dataset.ptcas; PT_DONNEES = PT_TOUTES[PT_VARIANTE];
    if (PT_ONGLET !== "tout" && !(PT_DONNEES.marches || []).some((o) => o.cle === PT_ONGLET)) PT_ONGLET = "tout";
    hash(); ptRendu();
  });
  document.getElementById("pt-onglets").addEventListener("click", (ev) => {
    if (ev.target.closest("[data-ptcat]")) { PT_CAT = !PT_CAT; ptRendu(); return; }
    const b = ev.target.closest("[data-pt]"); if (!b) return;
    PT_ONGLET = b.getAttribute("data-pt");
    hash(); ptRendu();
  });
  ptRendu();
  window.addEventListener("hashchange", () => {          // lien de l'encart « À la une » touché depuis cette page
    const [c, o] = (location.hash || "").slice(1).split("/"); if (!PT_TOUTES[c]) return;
    PT_VARIANTE = c; PT_DONNEES = PT_TOUTES[c]; PT_ONGLET = (PT_DONNEES.marches || []).some((x) => x.cle === o) ? o : "tout"; ptRendu();
    document.getElementById("pt-cas").scrollIntoView({ block: "start" });
  });
  const g = d.genere_le ? new Date(d.genere_le) : null;
  document.getElementById("maj").textContent = g && !Number.isNaN(g.getTime())
    ? `Dernière analyse de Pat sélection : ${g.toLocaleDateString("fr-FR")} à ${g.toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" })}` : "";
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
    const lire = (k) => fetch(`data/pat_selection/${k}/pronostics.json?_=${Date.now()}`).then((r) => (r.ok ? r.json() : null)).catch(() => null);
    Promise.all(PT_CAS.map(([k]) => lire(k)))
      .then((L) => {
        const toutes = {}; PT_CAS.forEach(([k], i) => { if (L[i]) toutes[k] = L[i]; });
        if (!Object.keys(toutes).length) throw new Error("données de Pat sélection introuvables : la matrice n'a pas encore tourné");
        ptAffiche(toutes);
      })
      .catch((e) => { document.getElementById("maj").textContent = "Erreur de chargement : " + e.message; console.error(e); });
  }
}
if (typeof module !== "undefined") module.exports = { ptCarte, ptVerdict, ptChiffres, ptFiltre, ptNbParis, horaire, PT_CAS };
