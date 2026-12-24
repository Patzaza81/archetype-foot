// af-classement.js — classement et écart de points des deux équipes, visibles sur chaque carte de match de tous les moteurs et onglets (Patrick, 23/12/2026).
// Présentation seule : données de data/classements_matchs.json (classements_matchs.py), relevées avant le coup d'envoi. Aucun calcul de probabilité, aucun script de moteur modifié.
// Le match est reconnu par ses deux équipes et sa compétition ; au moindre doute (deux entrées possibles, aucune) rien n'est affiché.
(function () {
  "use strict";
  var INDEX = null;
  // une carte : où lire les équipes et la compétition, où poser la bande (après cet élément), forme courte pour les listes serrées
  var CARTES = [
    { carte: ".ax-carte", noms: ".ax-ligne-match .ax-equipe", compet: ".ax-competition", apres: ".ax-match" },
    { carte: ".sx-carte", noms: ".sx-equipes b", compet: ".sx-compet", apres: ".sx-affiche" },
    { carte: ".ticket .sel", noms: ".equipes", compet: ".comp", apres: ".equipes", court: true },
    { carte: ".tn-leg", noms: "b", compet: "small", apres: "small", court: true },
    { carte: "article.match", noms: ".match-tete strong", compet: ".meta", apres: ".match-tete" },
    { carte: ".ms-carte", noms: ".ms-match strong", compet: ".ms-quand", apres: ".ms-tete" }
  ];
  function net(x) { return String(x || "").replace(/\s+/g, " ").trim().toLowerCase(); }
  function esc(x) { return String(x == null ? "" : x).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function rang(r) { return r === 1 ? "1<sup>er</sup>" : r + "<sup>e</sup>"; }
  function pts(n) { return n + (Math.abs(n) > 1 ? " pts" : " pt"); }
  function trouve(noms, compet) {
    var L = INDEX[net(noms).replace(" — ", " – ")] || [], c = net(compet);
    L = L.filter(function (m) { return c.indexOf(net(m.c)) !== -1; });
    return L.length === 1 ? L[0] : null;
  }
  function rangDiv(r) { return r === 1 ? "1<sup>re</sup>" : r + "<sup>e</sup>"; }
  // match de coupe : la division de chaque équipe à la place du classement ; les moteurs ont ramené les scores au niveau de l'adversaire (ecart_division.py)
  function bandeCoupe(m, court) {
    var e = Math.abs(m.div[0] - m.div[1]), b = document.createElement(court ? "span" : "div"), txt = e ? "écart " + e + " division" + (e > 1 ? "s" : "") : "même division";
    b.className = "afc" + (court ? " afc-court" : "");
    b.title = m.d + " : " + m.ch[0] + ", " + m.e + " : " + m.ch[1] + ", " + txt + (e ? ", buts ajustés au niveau de l'adversaire" : "");
    if (court) { b.innerHTML = "<b>" + rangDiv(m.div[0]) + "</b> div. · <b>" + rangDiv(m.div[1]) + '</b> div. · <span class="afc-e">' + txt + "</span>"; return b; }
    var eq = function (nom, d, ch, cote, tete) { return '<span class="afc-eq afc-' + cote + (tete ? " afc-tete" : "") + '"><span class="afc-nom">' + esc(nom) + "</span><b>" + rangDiv(d) + '<small> division</small></b><span class="afc-j">' + esc(ch) + "</span></span>"; };
    b.innerHTML = eq(m.d, m.div[0], m.ch[0], "dom", m.div[0] < m.div[1]) + '<span class="afc-ecart"><b>' + (m.div[0] < m.div[1] ? "◀ " : "") + (e ? e + " division" + (e > 1 ? "s" : "") : "Même") + (m.div[0] > m.div[1] ? " ▶" : "") + "</b><span>" + (e ? "d'écart" : "division") + "</span>" + (e ? '<span class="afc-au">buts ajustés</span>' : "") + "</span>" + eq(m.e, m.div[1], m.ch[1], "ext", m.div[0] > m.div[1]);
    return b;
  }
  function bande(m, court) {
    if (m.div) return bandeCoupe(m, court);
    var ecart = m.dom[1] - m.ext[1], b = document.createElement(court ? "span" : "div");
    var phrase = m.d + " " + m.dom[0] + "e avec " + pts(m.dom[1]) + ", " + m.e + " " + m.ext[0] + "e avec " + pts(m.ext[1]) + ", écart " + pts(Math.abs(ecart)) + " (classement du " + m.au.split("-").reverse().join("/") + ")";
    b.className = "afc" + (court ? " afc-court" : ""); b.title = phrase;
    if (court) {
      b.innerHTML = "<b>" + rang(m.dom[0]) + "</b> " + pts(m.dom[1]) + " · <b>" + rang(m.ext[0]) + "</b> " + pts(m.ext[1]) + ' · <span class="afc-e">écart ' + pts(Math.abs(ecart)) + "</span>";
      return b;
    }
    var eq = function (nom, t, cote, tete) { return '<span class="afc-eq afc-' + cote + (tete ? " afc-tete" : "") + '"><span class="afc-nom">' + esc(nom) + "</span><b>" + rang(t[0]) + "<small> / " + esc(m.n) + "</small></b><span>" + pts(t[1]) + '</span><span class="afc-j">' + t[2] + " match" + (t[2] > 1 ? "s" : "") + " joué" + (t[2] > 1 ? "s" : "") + "</span></span>"; };
    b.innerHTML = eq(m.d, m.dom, "dom", ecart > 0) + '<span class="afc-ecart"><b>' + (ecart > 0 ? "◀ " : "") + pts(Math.abs(ecart)) + (ecart < 0 ? " ▶" : "") + "</b><span>" + (ecart ? "d'écart" : "à égalité") + '</span><span class="afc-au">au ' + esc(m.au.slice(8, 10) + "/" + m.au.slice(5, 7)) + "</span></span>" + eq(m.e, m.ext, "ext", ecart < 0);
    return b;
  }
  function decore() {
    CARTES.forEach(function (T) {
      document.querySelectorAll(T.carte).forEach(function (c) {
        if (c.querySelector(".afc")) return;
        var n = c.querySelectorAll(T.noms), comp = c.querySelector(T.compet), apres = c.querySelector(T.apres);
        if (!n.length || !comp || !apres) return;
        var m = trouve(n.length > 1 ? n[0].textContent + " – " + n[1].textContent : n[0].textContent, comp.textContent);
        if (m) apres.insertAdjacentElement("afterend", bande(m, T.court));
      });
    });
  }
  function demarre() {
    fetch("data/classements_matchs.json", { cache: "no-store" }).then(function (r) { return r.ok ? r.json() : null; }).then(function (d) {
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
