// af-confrontations.js — confrontations directes (H2H) sur les cartes de match de tous les moteurs et onglets (Patrick, 02/01/2027).
// Présentation seule : données de data/confrontations.json (confrontations.py, onglet « FàF » de Matchendirect). Aucun calcul de probabilité, aucun script de moteur modifié.
// Carte avec « Derniers matchs » : l'onglet H2H des deux équipes est rempli. Carte sans ce bloc : une ligne dépliable « Confrontations directes ».
// Le match est reconnu par ses deux équipes et sa compétition (comme af-classement.js) ; au moindre doute, rien n'est affiché.
(function () {
  "use strict";
  var INDEX = null;
  var CARTES = [
    { carte: ".ax-carte", noms: ".ax-ligne-match .ax-equipe", compet: ".ax-competition", apres: ".ax-match" },
    { carte: ".sx-carte", noms: ".sx-equipes b", compet: ".sx-compet", apres: ".sx-affiche" },
    { carte: ".ticket .sel", noms: ".equipes", compet: ".comp", apres: ".equipes" },
    { carte: ".tn-leg", noms: "b", compet: "small", apres: "small" },
    { carte: "article.match", noms: ".match-tete strong", compet: ".meta", apres: ".match-tete" },
    { carte: ".ms-carte", noms: ".ms-match strong", compet: ".ms-quand", apres: ".ms-tete" }
  ];
  function net(x) { return String(x || "").replace(/\s+/g, " ").trim().toLowerCase(); }
  function esc(x) { return String(x == null ? "" : x).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function jour(iso) { return iso.slice(8, 10) + "/" + iso.slice(5, 7) + "/" + iso.slice(2, 4); }
  function trouve(noms, compet) {
    var L = INDEX[net(noms).replace(" — ", " – ")] || [], c = net(compet);
    L = L.filter(function (m) { return c.indexOf(net(m.c)) !== -1; });
    return L.length === 1 ? L[0] : null;
  }
  // rencontres vues par une équipe : domicile = elle recevait ce jour-là
  function vues(m, recoit) { return m.h.map(function (x) { return recoit ? { date: x[0], adv: m.e, a: x[2], b: x[3], dom: x[1] === 1 } : { date: x[0], adv: m.d, a: x[3], b: x[2], dom: x[1] !== 1 }; }); }
  function liste(L, p) {
    return '<ul class="' + p + '-dm-liste">' + L.map(function (x) {
      var r = x.a > x.b ? "V" : x.a < x.b ? "D" : "N";
      return '<li class="' + p + '-dm"><span class="' + p + '-dm-date">' + jour(x.date) + '</span><span class="' + p + '-dm-adv">' + esc(x.adv) + '</span><span class="' + p + '-dm-score">' + (x.dom ? "<b>" + x.a + "</b> – " + x.b : x.b + " – <b>" + x.a + "</b>") + '</span><span class="' + p + "-dm-res " + p + "-" + r.toLowerCase() + '">' + r + "</span></li>";
    }).join("") + "</ul>";
  }
  function panneau(L, p) {
    var moy = function (k) { return (L.reduce(function (s, x) { return s + x[k]; }, 0) / L.length).toFixed(1).replace(".", ","); };
    return '<div class="' + p + '-dm-puces"><span>Marque <b>' + moy("a") + "</b></span><span>Encaisse <b>" + moy("b") + "</b></span><span>" + L.length + " match" + (L.length > 1 ? "s" : "") + "</span></div>" + liste(L, p);
  }
  function ligne(m) {
    var d = document.createElement("details"); d.className = "afh";
    d.innerHTML = "<summary>Confrontations directes (" + m.h.length + ")</summary><ul>" + m.h.map(function (x) {
      var g = x[1] ? [m.d, x[2], x[3], m.e] : [m.e, x[3], x[2], m.d];
      return "<li><span>" + jour(x[0]) + "</span><span>" + esc(g[0]) + " <b>" + g[1] + " – " + g[2] + "</b> " + esc(g[3]) + "</span></li>";
    }).join("") + "</ul>";
    d.addEventListener("click", function (ev) { ev.stopPropagation(); });      // déplier la ligne ne replie pas la carte
    return d;
  }
  function decore() {
    CARTES.forEach(function (T) {
      document.querySelectorAll(T.carte).forEach(function (c) {
        var eq = c.querySelectorAll(".om-dm-eq, .afd-dm-eq");
        if (eq.length === 2 ? eq[0].hasAttribute("data-afh") : c.querySelector(".afh")) return;
        var n = c.querySelectorAll(T.noms), comp = c.querySelector(T.compet), apres = c.querySelector(T.apres);
        if (!n.length || !comp || !apres) return;
        var m = trouve(n.length > 1 ? n[0].textContent + " – " + n[1].textContent : n[0].textContent, comp.textContent);
        if (!m || !m.h.length) return;                                         // pas de confrontation lue : la carte garde son texte d'origine
        if (eq.length === 2) {
          var vieux = c.querySelector(".afh"); if (vieux) vieux.remove();       // le bloc « Derniers matchs » est arrivé après la ligne
          [0, 1].forEach(function (i) {
            var p = eq[i].querySelector('[data-panneau="h2h"]'); eq[i].setAttribute("data-afh", "");
            if (p) p.innerHTML = panneau(vues(m, i === 0), eq[i].classList.contains("afd-dm-eq") ? "afd" : "om");
          });
        } else {
          var corps = c.querySelector(".om-corps");
          if (corps) corps.appendChild(ligne(m)); else (c.querySelector(".afc") || apres).insertAdjacentElement("afterend", ligne(m));
        }
      });
    });
  }
  function demarre() {
    fetch("data/confrontations.json", { cache: "no-store" }).then(function (r) { return r.ok ? r.json() : null; }).then(function (d) {
      if (!d || !d.matchs) return;
      INDEX = {};
      Object.keys(d.matchs).forEach(function (k) { var m = d.matchs[k], q = net(m.d + " – " + m.e); (INDEX[q] = INDEX[q] || []).push(m); });
      var prevu = false;
      decore();
      // les cartes sont reconstruites à chaque changement d'onglet, de jour ou de filtre
      new MutationObserver(function () {
        if (prevu) return; prevu = true;
        window.requestAnimationFrame(function () { prevu = false; decore(); });
      }).observe(document.body, { childList: true, subtree: true });
    }).catch(function () { /* fichier absent : les cartes restent comme avant */ });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", demarre); else demarre();
})();
