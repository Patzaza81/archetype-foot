/* Page « Tickets » (Patrick, 15/12/2026) : tickets de la NOTE des pronostics d'Analyse Verdict (tickets_note.py). L'ancien tirage au hasard
   (tickets.js, data/tickets.json) n'est plus affiché. Aucun calcul ici : tout vient de data/tickets_note/page.json. La cote est seulement affichée. */
(function () {
  "use strict";
  var D = null, TAILLE = "2";
  function e(x) { return String(x == null ? "" : x).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function fr(x, d) { return x == null || !isFinite(Number(x)) ? "—" : Number(x).toFixed(d == null ? 2 : d).replace(".", ","); }
  function pct(x) { return x == null ? "—" : Math.round(x * 100) + " %"; }
  function heure(ko) { var t = new Date(Date.parse(ko) + 3600 * 1000); return ("0" + t.getUTCHours()).slice(-2) + "h" + ("0" + t.getUTCMinutes()).slice(-2); }
  function jourLong(iso) {
    var j = new Date(iso + "T12:00:00Z");
    return j.toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "long", timeZone: "UTC" });
  }
  function nomPari(p) { return typeof afMarcheHtml === "function" ? afMarcheHtml(p.libelle || p.marche, "") : e(p.libelle || p.marche); }
  function leg(p) {
    return '<div class="tn-leg"><div><b>' + e(p.domicile) + " – " + e(p.exterieur) + "</b><small>" + e(heure(p.coup_d_envoi_utc)) + " · " + e(String(p.competition || "").replace(/\s+/g, " ")) +
      "</small><div>" + nomPari(p) + '</div></div><div style="text-align:right"><span class="odds">' + fr(p.cote) + '</span><br><span class="tn-note">note ' + pct(p.note) + "</span></div></div>";
  }
  function ticket(t, i) {
    var c = 1; t.forEach(function (p) { c *= p.cote; });
    return '<div class="tn-ticket"><div class="tn-ticket-tete"><span>Ticket ' + (i + 1) + " · " + t.length + " matchs</span><span class=\"odds\">Cote " + fr(c) + "</span></div>" + t.map(leg).join("") + "</div>";
  }
  function tailles() {
    document.getElementById("tn-tailles").innerHTML = (D.tailles || [2, 3, 4, 5]).map(function (k) {
      k = String(k); return '<button type="button" class="chip' + (k === TAILLE ? " active" : "") + '" role="tab" aria-selected="' + (k === TAILLE) + '" data-t="' + k + '">' + k + " matchs</button>";
    }).join("");
  }
  function jours() {
    var J = D.jours || {}, cles = Object.keys(J).sort();
    if (!cles.length) { document.getElementById("tn-jours").innerHTML = '<section class="section"><div class="empty">Aucun pronostic assez bien noté pour les jours à venir.</div></section>'; return; }
    document.getElementById("tn-jours").innerHTML = cles.map(function (j) {
      var v = J[j], T = (v.tickets || {})[TAILLE] || [];
      var corps = T.length ? T.map(ticket).join("") : '<div class="empty">Pas assez de pronostics bien notés ce jour-là pour un ticket de ' + e(TAILLE) + " matchs (" + v.pronostics.length + " retenu" + (v.pronostics.length > 1 ? "s" : "") + ").</div>";
      return '<section class="section"><h2 style="text-transform:capitalize">' + e(jourLong(j)) + "</h2>" + corps +
        "<details><summary>Les " + v.pronostics.length + " pronostics retenus ce jour-là</summary>" + v.pronostics.map(leg).join("") + "</details></section>";
    }).join("");
  }
  function bilan() {
    var B = D.bilan || {}, P = B.pronostics || {}, T = B.tickets || {};
    if (!P.paris) { document.getElementById("tn-bilan").innerHTML = '<div class="empty">Pas encore de résultat : les premiers tickets ont été enregistrés le 15/12/2026, avant le coup d\'envoi. Les résultats arrivent jour après jour.</div>'; return; }
    var L = Object.keys(T).sort().map(function (k) { var b = T[k]; return "<tr><td>" + e(k) + " matchs</td><td>" + b.tickets + "</td><td>" + b.gagnes + "</td><td>" + pct(b.reussite) + "</td><td>" + (b.rendement == null ? "—" : (b.rendement >= 0 ? "+" : "−") + Math.abs(Math.round(b.rendement * 100)) + " %") + "</td></tr>"; }).join("");
    document.getElementById("tn-bilan").innerHTML = '<p class="help">Du ' + e(B.du) + " au " + e(B.au) + " (" + B.jours + " jours) : <b>" + P.gagnes + " pronostics gagnés sur " + P.paris + "</b> (" + pct(P.reussite) + "). " +
      "Tickets enregistrés avant le premier match du jour.</p><table class=\"tn-bilan\"><tr><th>Ticket</th><th>Joués</th><th>Gagnés</th><th>Réussite</th><th>Gain (mise 1)</th></tr>" + L + "</table>";
  }
  function rendu() {
    document.getElementById("tn-methode").innerHTML = "Les tickets prennent seulement les <b>pronostics les mieux notés d'Analyse Verdict</b> (les 10 % meilleurs). " +
      "La note vient des résultats réels passés : le type de pari, le verdict, la réussite du match, les buts du championnat et les onglets qui le proposent. " +
      "La cote ne compte pas dans le choix. Un seul pronostic par match, les mieux notés d'abord. " +
      "Étude sur des matchs jamais vus : <b>71 % de pronostics gagnés</b> contre 63 % pour l'ensemble.";
    tailles(); jours(); bilan();
  }
  document.getElementById("tn-tailles").addEventListener("click", function (ev) {
    var b = ev.target.closest("[data-t]"); if (!b) return; TAILLE = b.getAttribute("data-t"); tailles(); jours();
  });
  fetch("data/tickets_note/page.json?_=" + Date.now(), { cache: "no-store" }).then(function (r) { return r.json(); }).then(function (d) {
    D = d; var g = new Date(d.genere_le);
    document.getElementById("maj").textContent = "Mis à jour le " + g.toLocaleDateString("fr-FR") + " à " + g.toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });
    rendu();
  }).catch(function (err) { document.getElementById("maj").textContent = "Erreur de chargement : " + err.message; });
})();
