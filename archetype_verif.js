// Page « Vérification des pronostics » : affiche data/verif_pronostics/page_verif.json (écrit par verif_pronostic.py page). Lecture seule : AUCUN calcul ici.
"use strict";
const VF_URL = "data/verif_pronostics/page_verif.json";
// Absents et compositions FotMob (Patrick, 11/12/2026 : « les informations reçues doivent intégrer les différents matchs respectifs »).
// AFFICHAGE seulement : rien ici ne touche aux paris, aux notes ni aux sélections. Lu d'abord sur GitHub (à jour sans attendre un
// déploiement du site), sinon sur le site. Fichier écrit par renseignements/collecte_fotmob.py (passage « page »).
const RENS_URLS = ["https://raw.githubusercontent.com/Patzaza81/archetype-foot/main/data/renseignements/fotmob/page.json", "data/renseignements/fotmob/page.json"];
let RENS = {};
const e = (x) => String(x == null ? "" : x).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const num = (x) => (x != null && Number.isFinite(Number(x)) ? Number(x) : null);
const fr = (x, d) => (num(x) == null ? "—" : Number(x).toFixed(d == null ? 2 : d).replace(".", ","));
function jourFr(iso) {
  const d = new Date(`${iso}T12:00:00`); if (Number.isNaN(d.getTime())) return iso || "";
  const t = d.toLocaleDateString("fr-FR", { weekday: "short", day: "numeric", month: "short" }).replace(/\./g, "").trim(); return t.charAt(0).toUpperCase() + t.slice(1);
}
function jourCourt(iso) {
  const d = new Date(`${iso}T12:00:00`); if (Number.isNaN(d.getTime())) return e(iso || "");
  return e(d.toLocaleDateString("fr-FR", { day: "numeric", month: "short" }).replace(/\./g, ""));
}
function horaire(ko) {           // UTC -> heure du Cameroun (UTC+1)
  const d = ko ? new Date(ko) : null; if (!d || Number.isNaN(d.getTime())) return { heure: "—", date: "" };
  const c = new Date(d.getTime() + 3600000); return { heure: c.toISOString().slice(11, 16).replace(":", "h"), date: jourFr(c.toISOString().slice(0, 10)) };
}
// Onglets Catégories et Best sélection : retirés le 08/12/2026, remis le 09/12/2026 (Patrick : ce sont des atouts d'Analyse Verdict).
const ONGLETS_PAGE = [["tous", "Tous"], ["regles", "Règles"], ["etude", "Étude"], ["plus15", "+1,5 buts"], ["plus25", "+2,5 buts"], ["moins35", "−3,5 buts"], ["categories", "Catégories"], ["bestSelection", "Best sélection"], ["buts", "Buts"], ["equipes", "Équipes"], ["combos", "Combos"], ["victoire", "Victoire"]];
const TITRES = { buts: "Marchés de buts", equipes: "Marchés d'équipes", combos: "Marchés combos", victoire: "Marchés de victoire", regles: "Marchés à règle validée", etude: "Marchés retenus par l'étude" };
// Onglet « Top 20 » SUPPRIMÉ le 18/12/2026 (Patrick : « inutile et obsolète » ; son moins de 3,5 faisait 38/63, 48 % depuis le 05/12).
const ORDRE_FAMILLES = ["buts", "equipes", "victoire", "combos"];
let ONGLET = "tous", DONNEES = null;
// Onglet Étude : filtres (écart de défense, lieu de l'équipe, type de marché). Le classement des autres onglets n'est pas touché.
const TOUT = { ecart: "tous", lieu: "tous", marche: "tous" };
let ETUDE_F = { ...TOUT };
const typeEtude = (m) => (m === "total_plus_1.5" ? "total" : m.includes("&") ? "combos" : /^[12]$/.test(m) ? "victoire" : /^(1N|N2)$/.test(m) ? "dc" : "equipe");
const etudeOk = (p, f) => p.etude && (f.ecart === "tous" || p.etude.ecart === f.ecart) && (f.lieu === "tous" || p.etude.lieu === f.lieu) && (f.marche === "tous" || typeEtude(p.marche) === f.marche);
const maj1 = (s) => (s ? s.charAt(0).toUpperCase() + s.slice(1) : "");
let BEST_SELECTION = new Map();

// « Best sélection » : classement exclusif des marchés de l'onglet Catégories.
// Les marchés sont traités dans l'ordre demandé ; chaque match ne peut être affecté qu'une fois.
const MARCHES_BEST = [
  { id: "plus15", nom: "+1,5 buts", test: (p) => p.marche === "total_plus_1.5" },
  { id: "dom", nom: "Victoire domicile", test: (p) => p.marche === "1" },
  { id: "ext", nom: "Victoire extérieur", test: (p) => p.marche === "2" },
  { id: "x1", nom: "Double chance X1", test: (p) => p.marche === "1N" },
  { id: "x2", nom: "Double chance X2", test: (p) => p.marche === "N2" },
  { id: "domBut", nom: "Équipe à domicile marque", test: (p) => p.marche === "dom_plus_0.5" },
  { id: "dcPlus15", nom: "Double chance +1,5 buts", test: (p) => ["1N&total_plus_1.5", "N2&total_plus_1.5"].includes(p.marche) },
  { id: "dcMoins45", nom: "Double chance -4,5 buts", test: (p) => ["1N&total_moins_4.5", "N2&total_moins_4.5"].includes(p.marche) },
  { id: "moins35", nom: "Moins de 3,5 buts", test: (p) => p.marche === "total_moins_3.5" }
];
function scoreBest(p) {
  if (p.matrice && p.matrice.score != null) return p.matrice.score;   // matrice de Best sélection (04/12/2026) : note recalculée sur les résultats réels (verif_matrice.py)
  const xg = String(p.lecture_xg || "").toLowerCase();
  return Number(p.taux || 0) + (xg.includes("confirme") ? 0.04 : xg.includes("contredit") ? -0.04 : xg.includes("limite") ? 0.01 : 0) + (p.verdict === "TIENT" ? 0.01 : 0);
}
function candidatBest(p) {   // pari de Catégories valable pour Best sélection (marché exclu, « ne tient pas » ou intervalle sous son seuil : non)
  const C = p.categorie;
  return !(p.matrice && p.matrice.exclu) && !!C && C.taux_vu != null && C.seuil != null && p.verdict !== "NE TIENT PAS" && Number(C.taux_vu) >= Number(C.seuil);
}
// Tendance du match (Patrick, 05/12/2026) : le marché principal reste affiché ; si un AUTRE marché du même match, valable pour Best sélection,
// a une note de matrice plus haute que le principal, le meilleur d'entre eux (un seul) est montré quand on déplie la plaque, pour lire deux tendances fortes
// (ex. « ou nul + moins de 4,5 » et « moins de 3,5 » -> « ou nul + moins de 3,5 »). Il ne prend aucune place et n'est pas suivi comme pronostic de Best sélection.
function tendanceMatch(m, principal) {
  const n0 = principal.matrice && principal.matrice.note; if (n0 == null) return null;
  let T = null;
  (m.categories.paris || []).forEach((q) => {
    const n = q.matrice && q.matrice.note;
    if (q === principal || n == null || n <= n0 || !MARCHES_BEST.some((x) => x.test(q)) || !candidatBest(q)) return;
    if (!T || n > T.matrice.note) T = q;
  });
  return T;
}
// Combiné des deux tendances (Patrick, 05/12/2026) : c'est lui la cible, là où la cote est plus intéressante. Chaque marché = une issue (1, N, 2, 1N, N2, 12) et/ou une ligne de buts ;
// le combiné garde les deux à la fois (issue commune, ligne la plus serrée) et prend la cote Betpawa de ce marché (1x2_total_L ou dc_total_L). Aucune note : les deux tendances sont liées.
function lireMarche(code) {
  const r = { issues: null, plus: null, moins: null };
  for (const x of String(code).split("&")) {
    const t = x.match(/^total_(plus|moins)_(\d+(?:\.\d+)?)$/);
    if (t) r[t[1]] = Number(t[2]); else if (["1", "N", "2", "1N", "N2", "12"].includes(x)) r.issues = x.split(""); else return null;
  }
  return r;
}
// Normes des combinés, marché par marché (Patrick, 05/12/2026) : note de matrice minimale de CHAQUE tendance pour entrer dans un combiné.
// Trouvées par simulation sur les matchs joués du 25/10 au 02/12 (seuil gardé seulement s'il tient sur les deux moitiés de la période) ; FIGÉES :
// aucun changement automatique, toute modification est une décision de Patrick après lecture des résultats. Marché absent = pas de combiné.
const NORMES_COMBINE = { "1": 0.75, "1N&total_plus_1.5": 0.80, "1N&total_moins_4.5": 0.80, "total_moins_3.5": 0.90 };
const normeCombine = (p) => NORMES_COMBINE[p.marche] != null && p.matrice && p.matrice.note != null && p.matrice.note >= NORMES_COMBINE[p.marche];
function combineTendances(m, a, b) {
  if (!normeCombine(a) || !normeCombine(b)) return null;   // chaque tendance doit atteindre la norme de son marché
  const A = lireMarche(a.marche), B = lireMarche(b.marche); if (!A || !B) return null;
  const issues = A.issues && B.issues ? A.issues.filter((x) => B.issues.includes(x)) : (A.issues || B.issues);
  const plus = Math.max(A.plus || 0, B.plus || 0) || null, moins = Math.min(A.moins || Infinity, B.moins || Infinity);
  const ligne = moins !== Infinity ? moins : plus, sens = moins !== Infinity ? "moins" : "plus";
  if (!issues || !issues.length || issues.length > 2 || ligne == null || (plus && moins !== Infinity)) return null;   // issue impossible, sans issue, sans ligne de buts ou fourchette : pas de marché Betpawa
  const code = issues.length === 2 ? ["1N", "N2", "12"].find((c) => c.split("").every((x) => issues.includes(x))) : issues[0];
  const marche = (code.length === 2 ? "dc_total_" : "1x2_total_") + ligne, cote = ((m.cotes_combines || {})[marche] || {})[code + "|" + sens];
  if (cote == null || [a.marche, b.marche].includes(code + "&total_" + sens + "_" + ligne)) return null;
  const issue = { 1: m.domicile + " gagne", 2: m.exterieur + " gagne", N: "Match nul", "1N": m.domicile + " ou nul", N2: m.exterieur + " ou nul", 12: m.domicile + " ou " + m.exterieur }[code];
  return { libelle: `${issue} + ${sens} de ${String(ligne).replace(".", ",")} buts`, cote: Number(cote) };
}
// Combiné cherché dès que deux tendances du match atteignent chacune la norme de leur marché, quelle que soit la plus haute (Patrick, 05/12/2026) ;
// s'il y en a plusieurs, le partenaire le mieux noté. Sans combiné, la seconde tendance n'est montrée que si elle dépasse le principal (tendanceMatch).
function meilleurCombine(m, principal) {
  if (!normeCombine(principal)) return null;
  let M = null;
  (m.categories.paris || []).forEach((q) => {
    if (q === principal || !MARCHES_BEST.some((x) => x.test(q)) || !candidatBest(q) || !normeCombine(q)) return;
    const c = combineTendances(m, principal, q);
    if (c && (!M || q.matrice.note > M.tendance.matrice.note)) M = { tendance: q, combine: c };
  });
  return M;
}
function calculerBestSelection(d) {
  const resultat = new Map(), dejaPris = new Set();
  const candidats = (d.matchs || []).filter((m) => m.statut === "a_venir" && horaire(m.coup_d_envoi_utc).date && m.categories && Array.isArray(m.categories.paris));   // sans heure de coup d'envoi connue, le jour du match n'est pas sûr : hors Best sélection (05/12/2026)
  MARCHES_BEST.forEach((marche, ordre) => {
    const L = [];
    candidats.forEach((m) => (m.categories.paris || []).forEach((p) => {
      if (!marche.test(p) || !candidatBest(p)) return;
      L.push({ m, p, score: scoreBest(p) });
    }));
    L.sort((a, b) => b.score - a.score || Number(b.p.taux || 0) - Number(a.p.taux || 0) || Number(b.p.categorie.marge || 0) - Number(a.p.categorie.marge || 0) || Number(b.p.categorie.vus && b.p.categorie.vus[1] || 0) - Number(a.p.categorie.vus && a.p.categorie.vus[1] || 0));
    const parJour = {};   // 5 meilleurs PAR JOUR (jour de Douala) et par marché, jamais forcés : un jour sans assez de candidats en garde moins (Patrick, 05/12/2026)
    for (const x of L) {
      const jour = horaire(x.m.coup_d_envoi_utc).date;
      if ((parJour[jour] || 0) >= 5 || dejaPris.has(x.m.match_id)) continue;
      dejaPris.add(x.m.match_id); const rang = parJour[jour] = (parJour[jour] || 0) + 1;
      resultat.set(x.m.match_id, { pari: x.p, marche: marche.nom, ordre, rang, jour, score: x.score, ...(meilleurCombine(x.m, x.p) || { tendance: tendanceMatch(x.m, x.p), combine: null }) });
    }
  });
  return resultat;
}
const pariTotalEtude = (m) => { if (!m.plus15) return []; const p = m.plus15.pari, E = DONNEES && DONNEES.regle_buts && DONNEES.regle_buts.etude; const nm = (p.reussite_dom[1] || 0) + (p.reussite_ext[1] || 0); return [{ ...p, etude: m.plus15.regle_remplie && E ? { taux: E.taux, n: E.matchs, ecart: "buts", lieu: "match" } : { taux: p.taux, n: nm, ecart: "buts", lieu: "match" } }]; };   // tout le +1,5 de l'onglet « +1,5 buts » est aussi dans l'Étude ; règle remplie = taux de l'étude de la règle, sinon taux du match (même lieu)
const paris = (m, onglet, f) => (onglet === "bestSelection" ? (BEST_SELECTION.has(m.match_id) ? [BEST_SELECTION.get(m.match_id).pari] : []) : onglet === "plus15" ? (m.plus15 ? [m.plus15.pari] : []) : onglet === "plus25" ? (m.plus25 ? [m.plus25.pari] : []) : onglet === "moins35" ? (m.moins35 ? [m.moins35.pari] : []) : onglet === "categories" ? ((m.categories && m.categories.paris) || []) : onglet === "etude" ? (m.etude_paris || []).concat(pariTotalEtude(m)).filter((p) => etudeOk(p, f || ETUDE_F)).sort((a, b) => b.etude.taux - a.etude.taux || b.taux - a.taux) : onglet === "tous" ? ORDRE_FAMILLES.flatMap((k) => (m.paris && m.paris[k]) || []) : onglet === "regles" ? ORDRE_FAMILLES.flatMap((k) => ((m.paris && m.paris[k]) || []).filter((p) => p.regle)) : (m.paris && m.paris[onglet]) || []);
// Onglet Étude : seuls les matchs qui ont au moins un marché retenu par l'étude y figurent ; les filtres (écart, lieu, marché) portent sur ces marchés.
const etudeMatch = (m, f) => paris(m, "etude", f || ETUDE_F).length > 0;
const meilleur = (L) => L.slice().sort((a, b) => b.taux - a.taux || (a.verdict === b.verdict ? 0 : a.verdict === "TIENT" ? -1 : 1) || (b.reussite_dom[1] + b.reussite_ext[1]) - (a.reussite_dom[1] + a.reussite_ext[1]))[0];

function ligne(p, fini, reco) {
  const pct = Math.round(Number(p.taux) * 100), [kd, nd] = p.reussite_dom, [ke, ne] = p.reussite_ext, tient = p.verdict === "TIENT", libVerdict = tient ? "Tient" : p.verdict === "NE TIENT PAS" ? "Ne tient pas" : "Tient avec réserve";
  const badge = fini && p.gagne != null ? `<span class="om-badge om-${p.gagne ? "WIN" : "LOSS"}">${p.gagne ? "GAGNÉ" : "PERDU"}</span>` : "";
  return `<div class="vf-pari"><div class="om-ligne"><span>${e(p.libelle)}<small class="om-sous">Réussi ${kd} sur ${nd} (domicile) et ${ke} sur ${ne} (extérieur) · ${e(maj1(p.lecture_xg))}${p.etude && ONGLET === "etude" ? ` · Étude : ${e(p.etude.n)} ${p.etude.ecart === "buts" ? "matchs, règle de buts + championnat" : "cas, écart de défense " + e(p.etude.ecart)}` : ""}${ONGLET === "plus15" && p.regle ? textePlus15(DONNEES && DONNEES.regle_buts) : ""}${ONGLET === "plus25" ? textePlus25(DONNEES && DONNEES.regle_plus25) : ""}${texteFiltreChamp(p)}</small></span>` +
    `<span class="vf-droite"><span class="om-cote">Cote ${fr(p.cote)}</span> ${["plus15", "plus25", "moins35", "etude", "categories"].includes(ONGLET) ? "" : `<span class="vf-verdict vf-${tient ? "tient" : "reserve"}">${libVerdict}</span>`}${reco ? ` <span class="vf-reco">Recommandé</span>` : ""}${p.etude && ONGLET === "etude" ? ` <span class="vf-etude" title="Réussite de ce marché dans l'étude (matchs déjà joués), pour cette catégorie d'écart de défense et ce lieu">Étude ${Math.round(p.etude.taux * 100)} %</span>` : ""}${p.regle ? ` <span class="vf-regle" title="Ce marché a une condition validée sur les résultats passés, et elle est remplie pour ce match">Règle validée</span>` : ""} ${badge}</span></div>` +
    `<div class="vf-taux"><div class="om-jauge"><i style="width:${pct}%"></i></div><span>${pct} %</span></div></div>`;
}
// Filtre du championnat sur le moins de 3,5 (Patrick, 14/12/2026, MODE TEST) : moyenne de buts par match du championnat cette saison, matchs déjà joués
// (filtre_championnat.py). Moins de 3 buts : gardé ; 3 ou plus : écarté. ACTIF depuis le 18/12/2026 (Patrick) : les écartés sont retirés par verif_pronostic.page_donnees ; la décision reste affichée et comptée à part.
function texteFiltreChamp(p) {
  const F = p && p.filtre_championnat; if (!F) return "";
  if (F.garde == null) return ` · Championnat : moyenne inconnue (moins de ${e(F.matchs_min)} matchs joués)`;
  return ` · Championnat : <b>${fr(F.moyenne)}</b> buts par match ${F.garde ? "✅ gardé" : "⚠️ écarté"} par le filtre${F.mode === "actif" ? "" : " (test)"}`;
}
const iconeFiltreChamp = (p) => (p && p.filtre_championnat && p.filtre_championnat.garde != null ? (p.filtre_championnat.garde ? " ✅" : " ⚠️") : "");
function noteFiltreChamp(d) {
  const F = d.filtre_championnat; if (!F || F.erreur || F.seuil == null) return "";
  const T = ((((F.bilan || {}).groupes || {}).toutes || {}).seul) || {}, g = (x) => (x && x.paris ? `${e(x.reussis)} sur ${e(x.paris)} (${Math.round(x.taux * 100)} %)` : "aucun pour l'instant");
  const actif = F.mode === "actif";   // filtre ACTIF depuis le 18/12/2026 (Patrick) : les moins de 3,5 écartés sont retirés de tous les onglets
  return `<p class="om-info" style="margin:8px 14px">Filtre du championnat${actif ? "" : " (test)"} sur le moins de 3,5 buts : ✅ gardé si le championnat compte moins de <b>${fr(F.seuil, 1)}</b> buts par match cette saison, ⚠️ écarté sinon. ${actif ? "Les moins de 3,5 écartés (seuls et combinés) sont retirés de tous les onglets." : "Rien n'est retiré."} ` +
    `Résultat réel des paris gelés : gardés ${g(T.garde)}, écartés ${g(T.ecarte)}.</p>`;
}
const ECARTS = { mince: "mince", moyen: "moyen", grand: "grand" };
function phraseEtude(m) {   // la condition remplie, en une phrase simple (valeurs écrites par verif_etude.py : aucun calcul ici)
  const x = m.etude; if (!x) return "";
  const dom = x.lieu === "dom", nom = dom ? m.domicile : m.exterieur, adv = dom ? m.exterieur : m.domicile;
  return `<div class="om-info"><b>${e(nom)}</b> (${dom ? "à domicile" : "à l'extérieur"}) marque ${fr(x.marques[0], 1)} but(s) par match contre ${fr(x.marques[1], 1)} pour ${e(adv)}, et en encaisse ${fr(x.encaisses[0], 1)} contre ${fr(x.encaisses[1], 1)} : écart de défense <b>${e(ECARTS[x.ecart] || x.ecart)}</b> (${fr(x.valeur_ecart, 2)} but).</div>`;
}
// Onglet « +1,5 buts » : la règle de buts de Patrick (marqués >= 3,5 et encaissés >= 2,8, 4 matchs au même lieu), marché « plus de 1,5 buts » seulement. Valeurs écrites par verif_regle_buts.py : aucun calcul ici.
function textePlus15(R) {
  const E = R && R.etude; if (!E || E.taux == null) return "";
  return ` · Règle${R.championnat ? " + championnat" : ""} : ${Math.round(E.taux * 100)} % de +1,5 sur ${e(E.matchs)} matchs déjà joués`;
}
function noteRegle(d) {
  const R = d.regle_buts; if (!R) return `<p class="om-info" style="margin:8px 14px">Étude indisponible : aucun marché n'est affiché.</p>`;
  const r = R.regle, E = R.etude, C = R.championnat, V = E.verification, pc = (x) => (x == null ? "—" : fr(x * 100, 1) + " %");
  return `<p class="om-info" style="margin:8px 14px">Règle : les deux équipes, chacune à son lieu, marquent à elles deux au moins <b>${fr(r.marques_min, 1)}</b> buts par match et en encaissent au moins <b>${fr(r.encaisses_min, 1)}</b> (${e(r.n_min)} matchs minimum au même lieu). ` +
    (C ? `Filtre du championnat : au moins <b>${fr(C.seuil * 100, 0)} %</b> des matchs précédents du championnat ont compté 2 buts ou plus (seuil choisi sur la première moitié de la période, vérifié sur la seconde). ` : "") +
    `L'onglet ne montre <b>que</b> les matchs qui remplissent cette règle et dont le plus de 1,5 buts est coté <b>${fr(r.cote_min)}</b> ou plus. Sur <b>${e(E.matchs)}</b> matchs déjà joués où ${C ? "la règle et le filtre étaient remplis" : "la règle était remplie"}, le +1,5 est passé <b>${pc(E.taux)}</b> du temps (hors règle : ${pc(E.hors_regle.taux)}), ` +
    `intervalle ${pc(E.borne_basse)} à ${pc(E.borne_haute)}.` +
    (C && V ? ` Moitié non vue pour le choix du seuil : ${pc(V.seconde_moitie_non_vue.taux)} sur ${e(V.seconde_moitie_non_vue.matchs)} matchs (règle seule : ${pc(V.regle_seule_seconde_moitie.taux)} sur ${e(V.regle_seule_seconde_moitie.matchs)}).` : "") + `</p>`;
}
function phraseRegle(m) {
  const x = m.plus15, R = (DONNEES && DONNEES.regle_buts && DONNEES.regle_buts.regle) || {}, C = (DONNEES && DONNEES.regle_buts && DONNEES.regle_buts.championnat) || {}; if (!x || x.marques == null) return "";
  const ch = x.taux_championnat != null ? ` Dans ce championnat, ${fr(x.taux_championnat * 100, 0)} % des ${e(x.n_championnat)} matchs précédents ont compté 2 buts ou plus${C.seuil != null ? ` (filtre : ${fr(C.seuil * 100, 0)} % ou plus)` : ""}.` : "";
  return `<div class="om-info"><b>${e(m.domicile)}</b> (à domicile) et <b>${e(m.exterieur)}</b> (à l'extérieur) marquent à eux deux <b>${fr(x.marques, 1)}</b> buts par match (règle : ${fr(R.marques_min, 1)} ou plus) et en encaissent <b>${fr(x.encaisses, 1)}</b> (règle : ${fr(R.encaisses_min, 1)} ou plus), sur ${e(x.n_dom)} et ${e(x.n_ext)} matchs au même lieu.${ch} <b>${x.regle_remplie ? "Règle remplie." : "Règle non remplie."}</b></div>`;
}
// Onglet « +2,5 buts » (23/11/2026) : règle de l'étude sur les paramètres de Patrick, cote appliquée seulement à la fin. Valeurs écrites par verif_regle_plus25.py et verif_pronostic.py : aucun calcul ici.
function textePlus25(R) {
  const E = R && R.etude && R.etude.non_vus; if (!E || E.taux == null) return "";
  return ` · Règle : ${Math.round(E.taux * 100)} % de +2,5 sur ${e(E.matchs)} matchs jamais vus pendant l'étude`;
}
// Onglet « −3,5 buts » (Patrick, 12/12/2026) : le moins de 3,5 seulement quand BetPawa le paie plus que son juste prix (bourse Betfair, Football-Data).
function phraseMoins35(p) {
  const J = p.juste_prix; if (!J) return "";
  return `<div class="om-info">Cote BetPawa <b>${fr(p.cote)}</b> · juste prix <b>${fr(J.cote_juste)}</b> (${fr(J.p_juste * 100, 1)} % de chances d'après la bourse Betfair) · écart <b>${J.ecart >= 0 ? "+" : "−"}${fr(Math.abs(J.ecart) * 100, 1)} %</b>.</div>`;
}
function noteMoins35(d) {
  const R = d.juste_prix_moins35; if (!R) return `<p class="om-info" style="margin:8px 14px">Juste prix indisponible : aucun marché n'est affiché.</p>`;
  const E = R.etude || {}, T = E.retenus || {}, A = E.retenus_1re_moitie || {}, B = E.retenus_2e_moitie || {}, S = (d.bilan_selections || {}).moins35;
  const pc = (x) => (x == null ? "—" : (x >= 0 ? "+" : "−") + fr(Math.abs(x) * 100, 1) + " %"), dt = (x) => (x ? x.split("-").reverse().join("/") : "—");
  return `<p class="om-info" style="margin:8px 14px">Le moins de 3,5 buts n'est montré que si sa cote BetPawa (<b>${fr(d.cote_min)}</b> ou plus) est <b>au-dessus de son juste prix</b>. ` +
    `Juste prix = chances du moins de 3,5 déduites des cotes de la bourse Betfair (ligne de 2,5 buts et 1X2, sans marge), publiées par Football-Data pour les matchs à venir, ` +
    `d'après ${e(Number((R.calibrage || {}).matchs || 0).toLocaleString("fr-FR"))} matchs joués (${e((R.calibrage || {}).saisons)}). Seuls les championnats couverts par Football-Data peuvent y figurer. ` +
    `Étude sur l'archive BetPawa (rejeu, pas un résultat réel) : ${e(T.paris)} paris du ${dt(T.du)} au ${dt(T.au)}, ${T.taux == null ? "—" : Math.round(T.taux * 100) + " %"} de réussite, rapport ${pc(T.rapport)} ` +
    `(${pc(A.rapport)} puis ${pc(B.rapport)} sur les deux moitiés) : échantillon petit, rien n'est encore prouvé.` +
    (S && S.paris ? ` Résultat réel des pronostics gelés : ${e(S.paris)} paris, ${Math.round(S.taux_reel * 100)} % de réussite, rapport ${pc(S.rapport)}.` : " Résultat réel : aucun pronostic gelé terminé pour l'instant.") + `</p>`;
}
function noteRegle25(d) {
  const R = d.regle_plus25; if (!R) return `<p class="om-info" style="margin:8px 14px">Étude indisponible : aucun marché n'est affiché.</p>`;
  const r = R.regle, E = R.etude, pc = (x) => (x == null ? "—" : fr(x * 100, 1) + " %");
  return `<p class="om-info" style="margin:8px 14px">Règle (les quatre ensemble, ${e(r.n_min)} matchs minimum au même lieu) : le championnat compte au moins <b>${fr(r.championnat_min)}</b> buts par match ; ` +
    `sur la saison, la différence de buts par match de l'équipe à domicile dépasse celle de l'adversaire d'au moins <b>${fr(r.ecart_diff_buts_min)}</b> ; l'équipe à domicile a marqué dans au moins <b>${fr(r.freq_dom_marque_min * 100, 0)} %</b> de ses matchs à domicile ; ` +
    `l'équipe à l'extérieur marque au plus <b>${fr(r.ext_marques_max)}</b> but par match à l'extérieur. La cote n'entre pas dans la règle : seuls les +2,5 cotés <b>${fr(d.cote_min)}</b> ou plus sont montrés. ` +
    `Sur <b>${e(E.non_vus.matchs)}</b> matchs jamais vus pendant l'étude, le +2,5 est passé <b>${pc(E.non_vus.taux)}</b> du temps (tous les matchs de la même période : ${pc(E.tous_non_vus.taux)}) ; ` +
    `à cote ${fr(r.cote_min)} ou plus : ${pc(E.non_vus_cote_min.taux)} sur ${e(E.non_vus_cote_min.matchs)} matchs.</p>`;
}
function phraseRegle25(m) {
  const x = m.plus25; if (!x) return "";
  return `<div class="om-info">Championnat à <b>${fr(x.championnat)}</b> buts par match ; différence de buts de <b>${e(m.domicile)}</b> supérieure de <b>${fr(x.ecart_diff_buts)}</b> à celle de <b>${e(m.exterieur)}</b> ; ` +
    `${e(m.domicile)} a marqué dans <b>${fr(x.freq_dom_marque * 100, 0)} %</b> de ses ${e(x.n_dom)} matchs à domicile ; ${e(m.exterieur)} marque <b>${fr(x.ext_marques, 1)}</b> but par match à l'extérieur (${e(x.n_ext)} matchs). <b>Règle remplie.</b></div>`;
}
// Onglet « Catégories » (24/11/2026) : la fiche du match tombe dans un intervalle retenu du marché (un seuil par marché, décision de Patrick). Valeurs écrites par verif_categories.py et verif_pronostic.py : aucun calcul ici.
const bornes = (c) => (c.bas != null && c.haut != null ? `entre ${fr(c.bas)} et ${fr(c.haut)}` : c.bas != null ? `à partir de ${fr(c.bas)}` : `sous ${fr(c.haut)}`);
function noteCategories(d) {
  const R = d.categories; if (!R) return `<p class="om-info" style="margin:8px 14px">Étude indisponible : aucun marché n'est affiché.</p>`;
  const lignes = Object.entries(R.marches).map(([nom, M]) => { const [k1, n1] = M.test_2017_2020, [k2, n2] = M.bloc_2025_26, pc = (k, n) => (n ? Math.round((k / n) * 100) + " %" : "—");
    return `<tr><td style="text-align:left">${e(nom)}</td><td>${e(Math.round(M.seuil * 100))} %</td><td>${e(M.intervalles)}</td><td>${pc(k1, n1)} (${e(n1)})</td><td>${pc(k2, n2)} (${e(n2)})</td></tr>`; }).join("");
  return `<p class="om-info" style="margin:8px 14px">Pour chaque marché, des intervalles de la fiche (buts marqués et encaissés au lieu du match, xG de la saison, moyenne du championnat) ont été cherchés sur les matchs de 2000 à 2016 et gardés seulement s'ils atteignent le seuil de ce marché. ` +
    `Un match n'est montré que s'il tombe dans un intervalle ET que le marché est coté <b>${fr(d.cote_min)}</b> ou plus (1,24 pour le plus de 1,5 ; pour les autres marchés, s'ajoutent les 3 meilleurs sur 4 jours cotés 1,24 ou 1,25). La réussite indiquée est celle des matchs <b>jamais vus pendant la recherche</b> (2017-2020 et saison 2025-26) : un taux passé, pas une probabilité.</p>` +
    `<details class="om-bloc" style="margin:8px 14px"><summary>Seuils et résultats par marché (intervalles figés le ${e(R.gele_le)})</summary><table class="om-table"><tr><th>Marché</th><th>Seuil</th><th>Intervalles</th><th>2017-2020 (matchs)</th><th>2025-26 (matchs)</th></tr>${lignes}</table></details>`;
}
const pts = (x) => (x >= 0 ? "+" : "−") + Math.abs(Math.round(x * 1000) / 10).toLocaleString("fr-FR") + " pt";
function phraseMatrice(p) {   // matrice de Best sélection (04/12/2026) : note du pari d'après les résultats réels des pronostics gelés de ce marché
  const X = p.matrice; if (!X || X.exclu) return "";
  if (X.fixe) return `<div class="om-info">Marché maintenu tel quel : hors matrice.</div>`;
  return `<div class="om-info">Matrice (résultats réels de ce marché) : note <b>${Math.round(X.note * 100)} %</b> = réussite réelle du marché ${Math.round(X.base * 100)} %, critères ${pts(X.criteres)}, championnat ${pts(X.championnat)}` +
    (X.principaux && X.principaux.length ? ` ; ce qui pèse le plus : ${X.principaux.map((c) => `${e(c.libelle)} (${pts(c.effet)})`).join(", ")}.</div>` : ".</div>");
}
function noteMatrice(d) {
  const R = d.matrice_categories; if (!R) return "";
  const st = { actif: "actif", fixe: "maintenu tel quel", exclu: "exclu" };
  const lignes = Object.entries(R).sort((a, b) => b[1].paris - a[1].paris).map(([mk, M]) => `<tr><td style="text-align:left">${e(mk)}</td><td>${e(st[M.statut] || M.statut)}</td><td>${e(M.reussis)}/${e(M.paris)}${M.taux == null ? "" : " (" + Math.round(M.taux * 100) + " %)"}</td>` +
    `<td style="text-align:left">${M.criteres.map((c) => `${e(c.libelle)} : gagnés ${fr(c.moyenne_gagnes)}, perdus ${fr(c.moyenne_perdus)}`).join("<br>") || "—"}</td></tr>`).join("");
  return `<details class="om-bloc" style="margin:8px 14px"><summary>Matrice : ce qui distingue les pronostics gagnés, marché par marché (résultats réels du 25/11 au 03/12 ; matrice figée le 05/12/2026, elle ne change plus d'elle-même)</summary><table class="om-table"><tr><th>Marché</th><th>Statut</th><th>Réussite réelle</th><th>Critères les plus liés à la réussite</th></tr>${lignes}</table></details>`;
}
function phraseCategories(m, p) {
  const C = p.categorie; if (!C) return "";
  return `<div class="om-info">Ce match tombe dans un intervalle retenu (seuil ${e(Math.round(C.seuil * 100))} % pour ce marché) : ${C.conditions.map((c) => `${e(c.libelle)} <b>${fr(c.valeur)}</b> (${bornes(c)})`).join(" ; ")}. ` +
    `Dans cet intervalle, matchs jamais vus : <b>${e(C.vus[0])}</b> réussis sur <b>${e(C.vus[1])}</b> (${C.taux_vu == null ? "—" : Math.round(C.taux_vu * 100) + " %"}, borne basse ${C.marge == null ? "—" : Math.round(C.marge * 100) + " %"}).${C.bande ? " Cote de " + fr(p.cote) + " : l'un des 3 meilleurs sur 4 jours pour ce marché dans la bande 1,24-1,25." : ""}</div>`;
}
function resume(m, onglet) {
  if (onglet === "bestSelection") {
    const B = BEST_SELECTION.get(m.match_id); if (!B) return "";
    return `<div class="om-bloc vf-famille"><div class="om-bloc-titre">Best sélection · ${e(B.marche)} · n° ${B.rang} sur 5 du jour${B.pari.matrice && B.pari.matrice.note != null ? " · note " + Math.round(B.pari.matrice.note * 100) + " %" : ""}</div>${ligne(B.pari, m.statut === "termine", true)}${phraseCategories(m, B.pari)}${phraseMatrice(B.pari)}</div>` +
      (B.tendance ? `<div class="om-bloc vf-famille vf-tendance">` +
        (B.combine ? `<div class="om-bloc-titre">Combiné des deux tendances du match</div><div class="om-ligne vf-combine"><span><b>${e(B.combine.libelle)}</b><small class="om-sous">${e(B.pari.libelle)} (note ${Math.round(B.pari.matrice.note * 100)} %) et ${e(B.tendance.libelle)} (note ${Math.round(B.tendance.matrice.note * 100)} %) à la fois ; pas de note propre : les deux tendances sont liées</small></span><span class="om-cote">Cote ${fr(B.combine.cote)}</span></div>` : `<div class="om-info">Pas de combiné : ${normeCombine(B.pari) && normeCombine(B.tendance) ? "Betpawa ne cote pas ce marché" : "les deux tendances n'atteignent pas chacune la norme de leur marché"}.</div>`) +
        `<div class="om-bloc-titre">${B.combine ? "Seconde tendance du combiné" : "Autre tendance forte du match"} · note ${Math.round(B.tendance.matrice.note * 100)} % (marché principal : ${Math.round(B.pari.matrice.note * 100)} %)</div>${ligne(B.tendance, m.statut === "termine")}</div>` : "");
  }
  if (onglet === "categories") {
    const L = paris(m, onglet), p = L[0]; if (!p) return "";
    const badge = (q) => (m.statut === "termine" && q.gagne != null ? ` <span class="om-badge om-${q.gagne ? "WIN" : "LOSS"}">${q.gagne ? "GAGNÉ" : "PERDU"}</span>` : "");
    const bandeau = `<div class="vf-cat-marches" role="list" aria-label="Marchés retenus pour ce match">${L.map((q) => `<span class="vf-cat-chip" role="listitem"><span class="vf-cat-nom">${e(q.libelle)}</span><span class="vf-cat-cote">Cote ${fr(q.cote)}${iconeFiltreChamp(q)}</span>${badge(q)}</span>`).join("")}</div>`;
    return bandeau + phraseCategories(m, p) + `<div class="om-bloc vf-famille vf-meilleur"><div class="om-bloc-titre">Marché le plus sûr de la catégorie</div>${ligne(p, m.statut === "termine")}</div>`;
  }
  if (onglet === "moins35") {
    const p = paris(m, onglet)[0]; if (!p) return "";
    return phraseMoins35(p) + `<div class="om-bloc vf-famille"><div class="om-bloc-titre">Moins de 3,5 buts · cote au-dessus du juste prix</div>${ligne(p, m.statut === "termine")}</div>`;
  }
  if (onglet === "plus25") {
    const p = paris(m, onglet)[0]; if (!p) return "";
    return phraseRegle25(m) + `<div class="om-bloc vf-famille"><div class="om-bloc-titre">Plus de 2,5 buts · règle remplie</div>${ligne(p, m.statut === "termine")}</div>`;
  }
  if (onglet === "plus15") {
    const p = paris(m, onglet)[0]; if (!p) return "";
    return phraseRegle(m) + `<div class="om-bloc vf-famille"><div class="om-bloc-titre">Plus de 1,5 buts${m.plus15 && m.plus15.regle_remplie ? " · règle remplie" : ""}</div>${ligne(p, m.statut === "termine")}</div>`;
  }
  if (onglet === "etude") {
    const p = paris(m, onglet)[0]; if (!p) return "";
    return (p.etude.ecart === "buts" ? phraseRegle(m) : phraseEtude(m)) + `<div class="om-bloc vf-famille vf-meilleur"><div class="om-bloc-titre">Meilleur marché de l'étude</div>${ligne(p, m.statut === "termine")}</div>`;
  }
  // carte repliée : UN SEUL pari, le mieux classé de l'onglet
  const p = meilleur(paris(m, onglet)); if (!p) return "";
  return `<div class="om-bloc vf-famille"><div class="om-bloc-titre">${onglet === "tous" ? "Meilleur pari du match" : "Meilleur : " + TITRES[onglet].toLowerCase()}</div>${ligne(p, m.statut === "termine")}</div>`;
}
function listes(m, onglet) {            // carte dépliée : tous les paris de l'onglet, du plus au moins réussi
  if (onglet === "bestSelection" || onglet === "plus15" || onglet === "plus25" || onglet === "moins35") return "";   // un seul marché : tout est déjà dans le résumé
  if (onglet === "categories") { const L = paris(m, onglet); return L.length > 1 ? `<div class="om-bloc vf-famille"><div class="om-bloc-titre">Marchés de la catégorie (${L.length}) · du plus sûr au moins sûr</div>${L.map((p) => ligne(p, m.statut === "termine") + phraseCategories(m, p)).join("")}</div>` : ""; }
  if (onglet === "etude") { const L = paris(m, onglet); return L.length ? `<div class="om-bloc vf-famille"><div class="om-bloc-titre">${TITRES.etude} (${L.length}) · du plus au moins réussi dans l'étude</div>${L.map((p) => ligne(p, m.statut === "termine")).join("")}</div>` : ""; }
  const fini = m.statut === "termine", cles = onglet === "tous" || onglet === "regles" ? ORDRE_FAMILLES : [onglet];
  return cles.map((k) => {
    const L0 = (m.paris && m.paris[k]) || [], L = onglet === "regles" ? L0.filter((p) => p.regle) : L0; if (!L.length) return "";
    return `<div class="om-bloc vf-famille"><div class="om-bloc-titre">${TITRES[k]} (${L.length}) · du plus au moins réussi</div>${L.map((p) => ligne(p, fini)).join("")}</div>`;
  }).join("");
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
  const r = RENS[m.match_id]; if (!r || !r.equipes) return "";
  const n = (c) => ((r.equipes[c] || {}).absents || []).length;
  return `<div class="om-info om-rens-resume">Absents (FotMob) : ${e(m.domicile)} <b>${n("domicile")}</b> · ${e(m.exterieur)} <b>${n("exterieur")}</b>${r.type_composition === "predicted" ? " · composition probable publiée" : ""}</div>`;
}
function blocRens(m) {
  const r = RENS[m.match_id]; if (!r || !r.equipes) return "";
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
function carte(m, onglet) {
  const h = horaire(m.coup_d_envoi_utc), fin = m.statut === "termine" && m.resultat;
  const section = document.createElement("section"); section.className = "ax-carte ax-replie"; section.setAttribute("aria-expanded", "false");
  let corps = resume(m, onglet) + resumeRens(m); if (m.statut === "en_cours_ou_resultat_attendu") corps += `<div class="om-info">Coup d'envoi passé : résultat pas encore enregistré.</div>`;
  section.innerHTML = `<div class="ax-match"><div class="ax-ligne-match"><span class="ax-equipe ax-dom">${e(m.domicile)}</span><div class="ax-horaire"><strong>${fin ? e(m.resultat.buts_dom + " - " + m.resultat.buts_ext) : e(h.heure)}</strong><span>${e(h.date)}</span></div><span class="ax-equipe ax-ext">${e(m.exterieur)}</span></div>` +
    `<div class="ax-match-bas"><p class="ax-competition">${e(String(m.competition || "").replace(/\s+/g, " ").trim())}</p><div class="ax-actions-tete"></div></div></div>` +
    `<div class="om-corps">${corps}</div><details class="ax-details" open><summary class="ax-summary-cache" tabindex="-1">Détails</summary><div class="ax-details-corps">${listes(m, onglet)}${blocRens(m)}${tableau(m)}${derniers(m)}</div></details>`;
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
function liste(id, L, vide) {
  const el = document.getElementById(id); if (!el) return; el.innerHTML = "";
  if (L.length) L.forEach((m) => el.appendChild(carte(m, ONGLET))); else el.innerHTML = `<p class="om-vide">${e(vide)}</p>`;
}
const LIBELLES_ETUDE = { victoire: "Victoire", double_chance: "Double chance", "equipe_plus_0.5": "L'équipe marque +0,5", "equipe_plus_1.5": "L'équipe marque +1,5", "dc_plus_1.5": "Double chance + plus de 1,5 buts", "dc_moins_4.5": "Double chance + moins de 4,5 buts" };
const FILTRES_ETUDE = [["ecart", "Écart de défense", [["tous", "Tous"], ["mince", "Mince"], ["moyen", "Moyen"], ["grand", "Grand"]]], ["lieu", "Lieu de l'équipe", [["tous", "Tous"], ["dom", "Domicile"], ["ext", "Extérieur"]]],
  ["marche", "Marché", [["tous", "Tous"], ["victoire", "Victoire"], ["dc", "Double chance"], ["equipe", "L'équipe marque"], ["combos", "Combos"], ["total", "Total +1,5"]]]];
function filtresEtude(d) {
  const E = d.etude; if (!E) return `<p class="om-info" style="margin:8px 14px">Étude indisponible : aucun marché n'est affiché.</p>`;
  const S = E.seuils || {}, src = E.source || {}, pct = (x) => (x == null ? "—" : Math.round(x * 100) + " %"), lieu = { dom: "À domicile", ext: "À l'extérieur" };
  const lignes = (E.cases || []).map((c) => `<tr><td style="text-align:left">${lieu[c.lieu]} · écart ${e(c.ecart)}</td><td>${e(c.n)}</td><td style="text-align:left">${c.marches.length ? c.marches.map((x) => `${e(LIBELLES_ETUDE[x.etude] || x.etude)} ${pct(x.taux)}`).join(" · ") : "aucun marché"}</td></tr>`).join("");
  return `<div class="om-onglets vf-filtres">${FILTRES_ETUDE.map(([k, t, L]) => `<span class="vf-filtre-titre">${t}</span>${L.map(([v, lib]) => `<button type="button" class="om-onglet${ETUDE_F[k] === v ? " om-onglet-actif" : ""}" data-filtre="${k}:${v}">${lib}</button>`).join("")}`).join("")}</div>` +
    `<p class="om-info" style="margin:8px 14px">Une équipe qui marque au moins <b>le double</b> des buts de son adversaire et encaisse moins. Écart de défense : mince sous ${fr(S.ecart_mince_max, 1)} but, moyen de ${fr(S.ecart_mince_max, 1)} à ${fr(S.ecart_grand_min, 2)}, grand au-delà. Seuls les marchés au-dessus de ${pct(S.retenu_min)} dans l'étude sont affichés (${e(src.cas)} cas sur ${e(src.matchs_joues)} matchs joués, du ${e(src.du)} au ${e(src.au)}).</p>` +
    `<details class="om-bloc" style="margin:8px 14px"><summary>Résultats de l'étude, case par case</summary><table class="om-table"><tr><th>Case</th><th>Cas</th><th>Marchés retenus</th></tr>${lignes}</table></details>`;
}
function barreOnglets(d) {
  const n = (o) => o === "bestSelection" ? BEST_SELECTION.size : (d.matchs || []).filter((m) => (o === "etude" ? etudeMatch(m, TOUT) : paris(m, o, TOUT).length)).length;
  return `<div class="om-onglets vf-onglets" role="tablist">${ONGLETS_PAGE.map(([k, t]) => `<button type="button" class="om-onglet${k === ONGLET ? " om-onglet-actif" : ""}" role="tab" aria-selected="${k === ONGLET}" data-vf="${k}">${t} <small>${n(k)}</small></button>`).join("")}</div>` + (ONGLET === "etude" ? filtresEtude(d) : ONGLET === "plus15" ? noteRegle(d) : ONGLET === "plus25" ? noteRegle25(d) : ONGLET === "moins35" ? noteMoins35(d) : ONGLET === "categories" ? noteCategories(d) : ONGLET === "bestSelection" ? noteMatrice(d) : "") + noteFiltreChamp(d);
}
function rendu(d) {
  BEST_SELECTION = calculerBestSelection(d);
  let L = (d.matchs || []).filter((m) => (ONGLET === "etude" ? etudeMatch(m) : paris(m, ONGLET).length));
  // Best sélection : même ordre que l'onglet Catégories, date et heure du coup d'envoi (Patrick, 04/12/2026) ; aucun tri propre à l'onglet.
  if (ONGLET === "plus15") { const jours = []; const cle = (m) => { const j = horaire(m.coup_d_envoi_utc).date; if (!jours.includes(j)) jours.push(j); return jours.indexOf(j); }; L = L.map((m, i) => [cle(m), m.plus15 && m.plus15.regle_remplie ? 0 : 1, i, m]).sort((a, b) => a[0] - b[0] || a[1] - b[1] || a[2] - b[2]).map((t) => t[3]); }   // règle remplie d'abord, sans mélanger les jours
  const av = L.filter((m) => m.statut === "a_venir"), ec = L.filter((m) => m.statut === "en_cours_ou_resultat_attendu"), tm = L.filter((m) => m.statut === "termine").reverse();
  document.getElementById("vf-onglets").innerHTML = barreOnglets(d);
  liste("om-avenir", av, "Aucun match à venir pour cet onglet."); liste("om-encours", ec, "Aucun match en cours."); liste("om-regles", tm, "Aucun match terminé pour l'instant.");
}
// Réussite réelle des onglets (Règles, Étude…) : leur dernier état gelé avant le coup d'envoi (journal_selections.jsonl), matchs terminés. Rien n'est affiché tant qu'aucun n'est terminé.
function selectionsGelees(d) {
  const S = d.bilan_selections || {}, noms = [["regles", "Onglet Règles"], ["etude", "Onglet Étude"], ["plus15", "Onglet +1,5 buts"], ["regle_buts", "+1,5 : règle remplie"], ["plus25", "Onglet +2,5 buts"], ["moins35", "Onglet −3,5 buts"], ["categories", "Onglet Catégories"]];
  return noms.filter(([k]) => S[k] && S[k].paris).map(([k, t]) => `<tr><td style="text-align:left">${t}</td><td>${e(S[k].paris)}</td><td>${e(S[k].reussis)}</td><td>${Math.round(S[k].taux_reel * 100)} %</td></tr>`).join("");
}
function bilan(d) {
  const B = d.bilan || {}, cles = Object.keys(B);
  if (!cles.length) return `<p class="om-info" style="margin:8px 14px">Aucun pari gelé n'est encore terminé : le bilan réel apparaîtra avec les premiers matchs terminés.</p>`;
  const ordre = ["TIENT", "TIENT AVEC RÉSERVE", "NE TIENT PAS"];
  return `<table class="om-table"><tr><th>Verdict gelé avant le match</th><th>Paris terminés</th><th>Réussis</th><th>Réussite réelle</th></tr>` +
    ordre.filter((k) => B[k]).map((k) => `<tr><td style="text-align:left">${e(maj1(k.toLowerCase()))}</td><td>${e(B[k].paris)}</td><td>${e(B[k].reussis)}</td><td>${Math.round(B[k].taux_reel * 100)} %</td></tr>`).join("") +
    selectionsGelees(d) + `</table>`;
}
function affiche(d) {
  const L = d.matchs || []; DONNEES = d;
  document.getElementById("vf-bilan").innerHTML = bilan(d); rendu(d);
  document.getElementById("vf-onglets").addEventListener("click", (ev) => { const f = ev.target.closest("[data-filtre]"); if (f) { const [k, v] = f.dataset.filtre.split(":"); ETUDE_F[k] = v; rendu(DONNEES); return; } const b = ev.target.closest("[data-vf]"); if (!b) return; ONGLET = b.dataset.vf; rendu(DONNEES); });
  const g = d.genere_le ? new Date(d.genere_le) : null;
  document.getElementById("maj").textContent = g && !Number.isNaN(g.getTime()) ? `Données du ${g.toLocaleString("fr-FR", { timeZone: "Africa/Douala", dateStyle: "medium", timeStyle: "short" })} (heure du Cameroun) · ${L.length} match(s) · cote minimale ${fr(d.cote_min)} · au moins ${e(d.minimum_matchs_meme_lieu)} matchs au même lieu par équipe` : "";
}
(function theme() {
  const bouton = document.getElementById("ax-bouton-theme"); if (!bouton) return;
  const applique = (nuit) => { document.body.classList.toggle("theme-nuit", nuit); bouton.textContent = nuit ? "☀" : "☾"; bouton.setAttribute("aria-label", nuit ? "Activer le mode clair" : "Activer le mode nuit"); };
  let nuit = false; try { nuit = localStorage.getItem("archetype_theme_nuit") === "1"; } catch (x) { /* stockage indisponible */ }
  applique(nuit);
  bouton.addEventListener("click", () => { const s = !document.body.classList.contains("theme-nuit"); try { localStorage.setItem("archetype_theme_nuit", s ? "1" : "0"); } catch (x) { /* ignoré */ } applique(s); });
})();
fetch(`${VF_URL}?t=${Date.now()}`, { cache: "no-store" }).then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); }).then(affiche)
  .catch((err) => { document.getElementById("maj").textContent = "Données indisponibles : aucune valeur n'est affichée."; console.error(err); });
// Renseignements FotMob : chargés à part ; s'ils manquent, la page reste exactement la même.
const lireRens = (i) => (i >= RENS_URLS.length ? Promise.resolve(null) : fetch(`${RENS_URLS[i]}?t=${Date.now()}`, { cache: "no-store" }).then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); }).catch(() => lireRens(i + 1)));
lireRens(0).then((d) => { if (!d || !d.matchs) return; RENS = d.matchs; if (DONNEES) rendu(DONNEES); });


// Rapport contextuel indépendant : affichage en lecture seule, sans effet sur les moteurs.
(function afficherAnalyseContextuelle() {
  const cible = document.getElementById("vf-onglets");
  if (!cible) return;
  cible.insertAdjacentHTML("beforebegin", '<section id="vf-analyse-contextuelle" class="om-bloc" style="margin:12px 0"><div class="om-bloc-titre">Analyse contextuelle indépendante</div><p class="om-info">Chargement des faits vérifiés et de l’examen des marchés…</p></section>');
  fetch("data/renseignements/analyse_contextuelle.json?t=" + Date.now(), { cache: "no-store" })
    .then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); })
    .then((d) => {
      const el = document.getElementById("vf-analyse-contextuelle");
      if (!el) return;
      const matchs = (d.matchs || []).filter((m) => m.statut_match === "a_venir");
      const lignes = matchs.map((m) => {
        const faits = (m.faits_verifies || []).map((f) => "<li>" + e(f.equipe || "") + " · " + e(f.categorie || "") + (f.joueur ? " · " + e(f.joueur) : "") + " : " + e(f.detail || "") + " <a href=\"" + e(f.source_url || "#") + "\" target=\"_blank\" rel=\"noopener noreferrer\">source</a></li>").join("");
        const marches = (m.marches || []).map((p) => "<tr><td>" + e(p.libelle || p.marche) + "</td><td>" + e(p.cote == null ? "—" : p.cote) + "</td><td>" + e(p.taux_observe == null ? "—" : Math.round(Number(p.taux_observe) * 100) + " %") + "</td><td>" + e(p.verdict_statistique || "—") + "</td></tr>").join("");
        const alternatives = (m.alternatives_disponibles || []).slice(0, 3).map((p) => e(p.libelle) + " (" + e(p.cote) + ")").join(" · ");
        return "<details class=\"om-dm-eq\"><summary><b>" + e(m.domicile || "") + " – " + e(m.exterieur || "") + "</b> · " + e(m.competition || "") + "</summary><p class=\"om-info\">" + (faits ? "Faits vérifiés :" : "Aucun fait externe vérifié.") + "</p>" + (faits ? "<ul class=\"om-rens-liste\">" + faits + "</ul>" : "") + "<table class=\"om-table\"><tr><th>Marché</th><th>Cote</th><th>Réussite observée</th><th>Verdict moteur</th></tr>" + (marches || "<tr><td colspan=\"4\">Aucun marché trouvé.</td></tr>") + "</table><p class=\"om-info\"><b>Alternatives disponibles ≥ 1,23 :</b> " + (alternatives || "Aucune") + "</p></details>";
      }).join("");
      el.innerHTML = "<div class=\"om-bloc-titre\">Analyse contextuelle indépendante · " + matchs.length + " matchs · " + e(d.cote_min_alternative) + " cote minimale pour les alternatives</div>" + (lignes || "<p class=\"om-vide\">Aucun rapport disponible.</p>") + "<p class=\"om-rens-source\">Les verdicts sont repris des résultats statistiques existants. Les faits non vérifiés sont exclus. Les moteurs ne sont pas modifiés. Le rapport ne quantifie pas encore l’effet tactique des absences.</p>";
    })
    .catch(() => {
      const el = document.getElementById("vf-analyse-contextuelle");
      if (el) el.innerHTML = '<div class="om-bloc-titre">Analyse contextuelle indépendante</div><p class="om-vide">Rapport indisponible : aucune information n’est inventée.</p>';
    });
})();


// Rapport Gemini : seuls les rapports validés sont présentés comme complets.
(function afficherGeminiNavigateur() {
  const cible = document.getElementById("vf-analyse-contextuelle") || document.getElementById("vf-onglets");
  if (!cible) return;
  cible.insertAdjacentHTML("afterend", '<section id="vf-gemini-navigateur" class="om-bloc" style="margin:12px 0"><div class="om-bloc-titre">Gemini · recherche web dans le navigateur</div><p class="om-info">Chargement du rapport Gemini…</p></section>');
  const urls = [
    "https://raw.githubusercontent.com/Patzaza81/archetype-foot/main/data/renseignements/gemini_navigateur.json",
    "data/renseignements/gemini_navigateur.json"
  ];
  const lire = (i) => i >= urls.length ? Promise.reject(new Error("indisponible")) :
    fetch(urls[i] + "?t=" + Date.now(), {cache:"no-store"}).then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); }).catch(() => lire(i + 1));
  lire(0).then((d) => {
    const el = document.getElementById("vf-gemini-navigateur");
    if (!el) return;
    const matchs = (d.matchs || []).filter((m) => m.coup_d_envoi_utc && new Date(m.coup_d_envoi_utc) > new Date());
    const lignes = matchs.map((m) => {
      const v = m.validation || {};
      const complet = m.statut === "OK" && v.complete === true;
      const sources = (m.sources || []).map((s) => '<li><a href="' + e(s.url || "#") + '" target="_blank" rel="noopener noreferrer">' + e(s.titre || s.domaine || "Source") + '</a> · ' + e(s.domaine || "") + '</li>').join("");
      const marches = (m.marches_categories || []).map((p) => '<li>' + e(p.libelle || p.marche || "Marché") + (p.cote != null ? ' · cote ' + e(p.cote) : '') + '</li>').join("");
      const controles = v.controles || {};
      const bilan = '<p class="om-info">Contrôles : réponse ' + (controles.reponse_suffisante ? 'OK' : 'incomplète') +
        ' · sources ' + (controles.au_moins_une_source ? 'OK' : 'absentes') +
        ' · verdicts ' + (controles.un_verdict_par_marche ? 'OK' : 'incomplets') +
        (v.nombre_verdicts_detectes != null ? ' (' + e(v.nombre_verdicts_detectes) + '/' + e(v.nombre_marches || (m.marches_categories || []).length) + ')' : '') + '</p>';
      const reponse = m.reponse ? '<div class="om-info" style="white-space:pre-wrap;line-height:1.5">' + e(m.reponse) + '</div>' : "";
      const statut = complet ? "Analyse complète — contrôles passés" : "INCOMPLET — NE PAS UTILISER POUR UN TICKET";
      return '<details class="om-dm-eq"><summary><b>' + e(m.domicile || "") + ' – ' + e(m.exterieur || "") + '</b> · ' + e(m.competition || "") + ' · ' + e(statut) + '</summary>' +
        (marches ? '<p><b>Marchés Catégories analysés :</b></p><ul class="om-rens-liste">' + marches + '</ul>' : '<p class="om-info">Aucun marché Catégories associé à cet ancien rapport.</p>') +
        bilan + '<p class="om-info">Sources externes détectées : ' + e((m.sources || []).length) + '</p>' + reponse +
        (sources ? '<p><b>Sources cliquables :</b></p><ul class="om-rens-liste">' + sources + '</ul>' : "") +
        '</details>';
    }).join("");
    const workflow = '<p class="om-info"><a href="https://github.com/Patzaza81/archetype-foot/actions/workflows/gemini-navigateur.yml" target="_blank" rel="noopener noreferrer">Voir les sessions Gemini, vidéos et captures</a></p>';
    el.innerHTML = '<div class="om-bloc-titre">Gemini · navigateur invité sans compte Google · ' + matchs.length + ' match(s) conservé(s)</div>' +
      (lignes || '<p class="om-vide">Aucune analyse Gemini conservée pour les matchs à venir.</p>') + workflow +
      '<p class="om-rens-source">Une analyse est déclarée complète uniquement si la réponse est terminée, contient au moins une source externe et un verdict détecté par marché Catégories. Tout rapport incomplet est signalé et ne doit pas servir à un ticket. Les rapports sont conservés jusqu’au coup d’envoi. Aucun compte Google ni API Gemini ; moteurs ARCHETYPE inchangés.</p>';
  }).catch(() => {
    const el = document.getElementById("vf-gemini-navigateur");
    if (el) el.innerHTML = '<div class="om-bloc-titre">Gemini · recherche web dans le navigateur</div><p class="om-vide">Aucun rapport Gemini publié. La session de navigateur n’a pas encore abouti.</p><p><a href="https://github.com/Patzaza81/archetype-foot/actions/workflows/gemini-navigateur.yml" target="_blank" rel="noopener noreferrer">Consulter le workflow Gemini</a></p>';
  });
})();
