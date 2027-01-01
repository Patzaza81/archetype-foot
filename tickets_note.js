/* Page « Tickets » (Patrick, 15/12/2026) : tickets de la NOTE des pronostics d'Analyse Verdict (tickets_note.py). L'ancien tirage au hasard
   (tickets.js, data/tickets.json) n'est plus affiché. Aucun calcul ici : tout vient de data/tickets_note/page.json. La cote est seulement affichée. */
(function () {
  "use strict";
  var D = null, TAILLE = "2", DF = null, TAILLE_F = "2";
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
      "</small><div>" + nomPari(p) + '</div></div><div style="text-align:right"><span class="odds">' + fr(p.cote) + '</span><br><span class="tn-note">' + (p.bilan_marche ? e(p.bilan_marche.gagnes) + " sur " + e(p.bilan_marche.paris) : "note " + pct(p.note)) + "</span></div></div>";
  }
  function ticket(t, i, titre) {
    var c = 1; t.forEach(function (p) { c *= p.cote; });
    return '<div class="tn-ticket"><div class="tn-ticket-tete"><span>' + (titre ? e(titre) : "Ticket " + (i + 1) + " · " + t.length + " matchs") + "</span><span class=\"odds\">Cote " + fr(c) + "</span></div>" + t.map(leg).join("") + "</div>";
  }
  function tailles() {
    document.getElementById("tn-tailles").innerHTML = (D.tailles || [2, 3, 4, 5]).map(function (k) {
      k = String(k); return '<button type="button" class="chip' + (k === TAILLE ? " active" : "") + '" role="tab" aria-selected="' + (k === TAILLE) + '" data-t="' + k + '">' + k + " matchs</button>";
    }).join("");
  }
  // Tickets des deux marchés coriaces (+1,5 et −3,5 buts, Patrick 15/12/2026) : chaque jour, le ticket des 2 meilleurs et celui des 3 meilleurs.
  function coriaces() {
    var J = D.jours || {}, cles = Object.keys(J).sort().filter(function (j) { return J[j].coriaces; });
    if (!cles.length) { document.getElementById("tn-coriaces").innerHTML = '<section class="section"><div class="empty">Aucun pronostic +1,5 ou −3,5 buts pour les jours à venir.</div></section>'; return; }
    document.getElementById("tn-coriaces").innerHTML = cles.map(function (j) {
      var C = J[j].coriaces, T = C.tickets || {}, corps = "";
      ["2", "3"].forEach(function (k) { if ((T[k] || []).length) corps += ticket(T[k][0], 0, "Les " + k + " meilleurs"); });
      if (!corps) corps = '<div class="empty">Un seul pronostic +1,5 ou −3,5 ce jour-là : pas de ticket.</div>';
      return '<section class="section"><h2 style="text-transform:capitalize">' + e(jourLong(j)) + "</h2>" + corps +
        "<details><summary>Les " + C.pronostics.length + " pronostics +1,5 et −3,5 de ce jour-là</summary>" + C.pronostics.map(leg).join("") + "</details></section>";
    }).join("");
  }
  function jours() {
    var J = D.jours || {}, cles = Object.keys(J).sort().filter(function (j) { return (J[j].pronostics || []).length; });
    if (!cles.length) { document.getElementById("tn-jours").innerHTML = '<section class="section"><div class="empty">Aucun pronostic assez bien noté pour les jours à venir.</div></section>'; return; }
    document.getElementById("tn-jours").innerHTML = cles.map(function (j) {
      var v = J[j], T = (v.tickets || {})[TAILLE] || [];
      var corps = T.length ? T.map(ticket).join("") : '<div class="empty">Pas assez de pronostics bien notés ce jour-là pour un ticket de ' + e(TAILLE) + " matchs (" + v.pronostics.length + " retenu" + (v.pronostics.length > 1 ? "s" : "") + ").</div>";
      return '<section class="section"><h2 style="text-transform:capitalize">' + e(jourLong(j)) + "</h2>" + corps +
        "<details><summary>Les " + v.pronostics.length + " pronostics retenus ce jour-là</summary>" + v.pronostics.map(leg).join("") + "</details></section>";
    }).join("");
  }
  function tableau(B, mot) {
    var P = B.pronostics || {}, T = B.tickets || {};
    var L = Object.keys(T).sort().map(function (k) { var b = T[k]; return "<tr><td>" + e(k) + " " + mot + "</td><td>" + b.tickets + "</td><td>" + b.gagnes + "</td><td>" + pct(b.reussite) + "</td><td>" + (b.rendement == null ? "—" : (b.rendement >= 0 ? "+" : "−") + Math.abs(Math.round(b.rendement * 100)) + " %") + "</td></tr>"; }).join("");
    return '<p class="help">Du ' + e(B.du) + " au " + e(B.au) + " (" + B.jours + " jours) : <b>" + P.gagnes + " pronostics gagnés sur " + P.paris + "</b> (" + pct(P.reussite) + ").</p>" +
      "<table class=\"tn-bilan\"><tr><th>Ticket</th><th>Joués</th><th>Gagnés</th><th>Réussite</th><th>Gain (mise 1)</th></tr>" + L + "</table>";
  }
  function bilanCoriaces() {
    var B = (D.bilan || {}).coriaces || {};
    document.getElementById("tn-bilan-coriaces").innerHTML = "<h3>Tickets +1,5 et −3,5 buts</h3>" + ((B.pronostics || {}).paris ? tableau(B, "meilleurs") :
      '<div class="empty">Pas encore de résultat : ces tickets sont enregistrés depuis le 15/12/2026, avant le premier match du jour.</div>');
  }
  function bilan() {
    bilanCoriaces();
    var B = D.bilan || {}, P = B.pronostics || {}, T = B.tickets || {};
    if (!P.paris) { document.getElementById("tn-bilan").innerHTML = '<div class="empty">Pas encore de résultat : les premiers tickets ont été enregistrés le 15/12/2026, avant le coup d\'envoi. Les résultats arrivent jour après jour.</div>'; return; }
    var L = Object.keys(T).sort().map(function (k) { var b = T[k]; return "<tr><td>" + e(k) + " matchs</td><td>" + b.tickets + "</td><td>" + b.gagnes + "</td><td>" + pct(b.reussite) + "</td><td>" + (b.rendement == null ? "—" : (b.rendement >= 0 ? "+" : "−") + Math.abs(Math.round(b.rendement * 100)) + " %") + "</td></tr>"; }).join("");
    document.getElementById("tn-bilan").innerHTML = "<h3>Tickets de la note</h3>" + '<p class="help">Du ' + e(B.du) + " au " + e(B.au) + " (" + B.jours + " jours) : <b>" + P.gagnes + " pronostics gagnés sur " + P.paris + "</b> (" + pct(P.reussite) + "). " +
      "Tickets enregistrés avant le premier match du jour.</p><table class=\"tn-bilan\"><tr><th>Ticket</th><th>Joués</th><th>Gagnés</th><th>Réussite</th><th>Gain (mise 1)</th></tr>" + L + "</table>";
  }
  // Tickets des marchés confirmés (Patrick, 01/01/2027) : pronostics de la page Pronostics des moteurs retenus par le filtre (data/tickets_note/filtres.json).
  function filtres() {
    var zone = document.getElementById("tn-filtres"), J = (DF && DF.jours) || {}, cles = Object.keys(J).sort(), F = (DF && DF.filtre) || {};
    if (!DF) { document.getElementById("tn-filtres-methode").textContent = "Ces tickets seront prêts après la prochaine mise à jour."; return; }
    document.getElementById("tn-filtres-methode").innerHTML = "Ces tickets prennent seulement les marchés qui <b>gagnent vraiment</b> : plus de " + pct(F.reussite_min) + " de réussite sur " + e(F.paris_min) +
      " paris ou plus, et le <b>+1,5 buts de l'onglet Catégories</b>, toujours gardé. Les plus fiables d'abord, un seul pari par match. Sous chaque cote : le bilan de ce type de pari.";
    document.getElementById("tn-filtres-tailles").innerHTML = (DF.tailles || [2, 3, 4, 5]).map(function (k) {
      k = String(k); return '<button type="button" class="chip' + (k === TAILLE_F ? " active" : "") + '" role="tab" aria-selected="' + (k === TAILLE_F) + '" data-t="' + k + '">' + k + " matchs</button>";
    }).join("");
    zone.innerHTML = cles.length ? cles.map(function (j) {
      var v = J[j], T = (v.tickets || {})[TAILLE_F] || [], n = v.pronostics.length;
      var corps = T.length ? T.map(function (t, i) { return ticket(t, i); }).join("") : '<div class="empty">Pas assez de pronostics confirmés ce jour-là pour un ticket de ' + e(TAILLE_F) + " matchs (" + n + " retenu" + (n > 1 ? "s" : "") + ").</div>";
      return '<section class="section"><h2 style="text-transform:capitalize">' + e(jourLong(j)) + "</h2>" + corps + "<details><summary>" + (n > 1 ? "Les " + n + " pronostics retenus" : "Le pronostic retenu") + " ce jour-là</summary>" + v.pronostics.map(leg).join("") + "</details></section>";
    }).join("") : '<section class="section"><div class="empty">Aucun pronostic confirmé pour les jours à venir.</div></section>';
    var B = DF.bilan || {};
    document.getElementById("tn-bilan-filtres").innerHTML = "<h3>Tickets des marchés confirmés</h3>" + ((B.pronostics || {}).paris ? tableau(B, "matchs") :
      '<div class="empty">Pas encore de résultat : ces tickets sont enregistrés depuis le 01/01/2027, avant le premier match du jour.</div>');
  }
  function rendu() {
    document.getElementById("tn-methode").innerHTML = "Les tickets prennent seulement les <b>pronostics les mieux notés d'Analyse Verdict</b> (les 10 % meilleurs). " +
      "La note vient des résultats réels passés : le type de pari, le verdict, la réussite du match, les buts du championnat et les onglets qui le proposent. " +
      "La cote ne compte pas dans le choix. Un seul pronostic par match, les mieux notés d'abord. " +
      "Étude sur des matchs jamais vus : <b>71 % de pronostics gagnés</b> contre 63 % pour l'ensemble.";
    document.getElementById("tn-coriaces-methode").innerHTML = "Les deux marchés les plus solides d'Analyse Verdict : <b>plus de 1,5 buts</b> et <b>moins de 3,5 buts</b>, quelle que soit leur note " +
      "(l'onglet Top 20, plus faible, a été supprimé le 18/12/2026). Chaque jour : un ticket des <b>2 meilleurs</b> et un des <b>3 meilleurs</b>, rangés par la note. " +
      "La cote ne compte pas dans le choix. Étude sur des matchs jamais vus : <b>76 % de pronostics gagnés</b>.";
    coriaces(); tailles(); jours(); bilan();
  }
  document.getElementById("tn-tailles").addEventListener("click", function (ev) {
    var b = ev.target.closest("[data-t]"); if (!b) return; TAILLE = b.getAttribute("data-t"); tailles(); jours();
  });
  document.getElementById("tn-filtres-tailles").addEventListener("click", function (ev) {
    var b = ev.target.closest("[data-t]"); if (!b) return; TAILLE_F = b.getAttribute("data-t"); filtres();
  });
  fetch("data/tickets_note/filtres.json?_=" + Date.now(), { cache: "no-store" }).then(function (r) { return r.ok ? r.json() : null; }).catch(function () { return null; }).then(function (d) { DF = d; filtres(); });
  fetch("data/tickets_note/page.json?_=" + Date.now(), { cache: "no-store" }).then(function (r) { return r.json(); }).then(function (d) {
    D = d; var g = new Date(d.genere_le);
    document.getElementById("maj").textContent = "Mis à jour le " + g.toLocaleDateString("fr-FR") + " à " + g.toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" });
    rendu();
  }).catch(function (err) { document.getElementById("maj").textContent = "Erreur de chargement : " + err.message; });
})();
