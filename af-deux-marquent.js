// af-deux-marquent.js — encart « À la une » du pari « les deux équipes marquent » (Patrick, 23/12/2026 : « il doit pouvoir être mis en avant »), en tête de
// Pat sélection, Pronostics des moteurs et Scénarios. Lecture seule de data/pat_selection/btts/pronostics.json (onglet « Les deux marquent »). Aucun calcul de pari ici.
(function () {
  "use strict";
  var ZONE = document.getElementById("adm-une"); if (!ZONE) return;
  var MAX = 5;
  function e(x) { return String(x == null ? "" : x).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function fr(x) { return Number(x).toFixed(2).replace(".", ","); }
  function quand(ko) {            // UTC -> heure du Cameroun (UTC+1)
    var c = new Date(new Date(ko).getTime() + 3600000), auj = new Date(Date.now() + 3600000).toISOString().slice(0, 10), j = c.toISOString().slice(0, 10);
    var jour = j === auj ? "Aujourd'hui" : new Date(j + "T12:00:00Z").toLocaleDateString("fr-FR", { weekday: "short", day: "numeric", month: "short", timeZone: "UTC" });
    return e(jour) + " · " + c.toISOString().slice(11, 16).replace(":", "h");
  }
  fetch("data/pat_selection/btts/pronostics.json?_=" + Date.now()).then(function (r) { return r.ok ? r.json() : null; }).then(function (d) {
    if (!d) return;
    var L = (d.a_venir || []).filter(function (f) { return new Date(f.coup_d_envoi_utc) > new Date(); }), T = (d.bilan || {}).tout || {};
    var lignes = L.slice(0, MAX).map(function (f) {
      var p = (f.paris || [])[0] || {}, n = Math.abs((f.classement || {}).ecart_points || 0), v = ((f.conditions || []).find(function (c) { return c.cle === "domicile_marque"; }) || {}).valeur || [];
      return '<li><div class="adm-m"><b>' + e(f.domicile) + " – " + e(f.exterieur) + "</b><small>" + quand(f.coup_d_envoi_utc) + " · " + e(String(f.competition || "").replace(/\s+/g, " ")) +
        "</small><small>" + e(f.domicile) + " marque " + e(v[0]) + " fois sur " + e(v[1]) + " à domicile · " + e(n) + " pt" + (n > 1 ? "s" : "") + " d'écart</small></div><span class=\"adm-c\"><small>Oui</small>" + fr(p.cote) + "</span></li>";
    }).join("");
    ZONE.innerHTML = '<a class="adm" href="pronostics_pat.html#btts/tout"><span class="adm-t">★ À la une · Les deux équipes marquent</span>' +
      (lignes ? "<ul>" + lignes + "</ul>" : '<p class="adm-v">Aucun match à venir ne remplit les trois conditions pour l\'instant.</p>') +
      '<span class="adm-b">' + (T.paris ? "Résultats réels : " + e(T.gagnes) + " gagné" + (T.gagnes > 1 ? "s" : "") + " sur " + e(T.paris) : "Règle suivie depuis le 23/12/2026 : pas encore de résultat réel") +
      (L.length > MAX ? " · " + (L.length - MAX) + " autre" + (L.length - MAX > 1 ? "s" : "") + " match" + (L.length - MAX > 1 ? "s" : "") : "") + " · Voir l'onglet ›</span></a>";
  }).catch(function () { /* données absentes : aucun encart */ });
})();
