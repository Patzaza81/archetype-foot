/* af-design.js — comportements du système de design (28/12/2026), chargé en dernier. Présentation seule : aucune donnée lue ni modifiée.
   1. introduction ramenée à deux lignes ; 2. bilans et explications repliés sous leur titre (rien n'est retiré, un toucher ouvre) ;
   3. filtres sur une ligne qui défile, onglet choisi ramené à l'écran ; 4. onglet choisi retrouvé en revenant sur la page ; 5. bouton jour / nuit
   des pages qui n'ont pas de script pour lui. */
(function () {
  "use strict";
  if (!document.body.classList.contains("af-ds")) return;
  var HAUT = ".ax-conteneur section:not(main section):not(#adm-une)";
  var ouverts = {};                                           // plis ouverts : gardés quand la page réécrit son contenu
  function tous(sel, racine) { return Array.prototype.slice.call((racine || document).querySelectorAll(sel)); }
  function lire(cle) { try { return JSON.parse(sessionStorage.getItem(cle) || "{}") || {}; } catch (e) { return {}; } }
  function ecrire(cle, v) { try { sessionStorage.setItem(cle, JSON.stringify(v)); } catch (e) { /* stockage indisponible */ } }

  function introductions() {
    tous(".om-intro").forEach(function (b) {
      var p = b.querySelector("p");
      if (!p || b.dataset.ds || !b.offsetParent) return;      // page ou onglet caché : au prochain passage
      b.dataset.ds = "1"; b.classList.add("ds-court");
      if (p.scrollHeight <= p.clientHeight + 2) { b.classList.remove("ds-court"); return; }
      var d = document.createElement("div"), l = document.createElement("button");
      p.parentNode.insertBefore(d, p); d.appendChild(p); d.appendChild(l);
      l.type = "button"; l.className = "ds-lien"; l.textContent = "Lire la suite"; l.setAttribute("aria-expanded", "false");
      l.addEventListener("click", function () {
        var court = b.classList.toggle("ds-court");
        l.textContent = court ? "Lire la suite" : "Réduire"; l.setAttribute("aria-expanded", String(!court));
      });
    });
  }

  // Notes longues du haut de page (filtre du championnat, méthode des tickets) : deux lignes, puis « Lire la suite ».
  function notes() {
    tous(HAUT + ":not(.sx-bloc) .om-info,.section>.help[id]").forEach(function (p, i) {
      var cle = "n" + (p.id || i), suite = p.nextElementSibling;
      if (!p.offsetParent || !p.textContent || (suite && suite.classList.contains("ds-lien"))) return;
      p.classList.add("ds-coupe");
      if (p.scrollHeight <= p.clientHeight + 2) { p.classList.remove("ds-coupe"); return; }
      var l = document.createElement("button"); l.type = "button"; l.className = "ds-lien";
      function montre() { var o = !!ouverts[cle]; p.classList.toggle("ds-coupe", !o); l.textContent = o ? "Réduire" : "Lire la suite"; l.setAttribute("aria-expanded", String(o)); }
      l.addEventListener("click", function () { ouverts[cle] = !ouverts[cle]; montre(); });
      p.parentNode.insertBefore(l, suite); montre();
    });
  }

  function replis() {
    tous(HAUT).forEach(function (s, i) {
      var cle = s.id || "s" + i;
      tous(".mp-verdict:not(.ds-repli)", s).forEach(function (v) {
        var t = v.querySelector(":scope > .mp-gros");
        if (!t || v.children.length < 2) return;
        v.classList.add("ds-repli"); t.setAttribute("role", "button"); t.tabIndex = 0;
        t.setAttribute("aria-expanded", String(!!ouverts[cle])); t.dataset.dsCle = cle;
      });
      tous(":scope > .om-table, :scope > .mp-table-zone, :scope > div > .om-table", s).forEach(function (t) {
        if (t.previousElementSibling && t.previousElementSibling.classList.contains("ds-pli")) return;
        var b = document.createElement("button");
        b.type = "button"; b.className = "ds-pli"; b.dataset.dsCle = cle + "-t"; b.textContent = "Résultats réels";
        b.setAttribute("aria-expanded", String(!!ouverts[cle + "-t"]));
        t.parentNode.insertBefore(b, t);
      });
    });
  }
  function basculer(el) {
    var o = el.getAttribute("aria-expanded") !== "true";
    el.setAttribute("aria-expanded", String(o)); ouverts[el.dataset.dsCle] = o;
  }
  document.addEventListener("click", function (ev) {
    var t = ev.target.closest && ev.target.closest("[data-ds-cle]");
    if (t) basculer(t);
  });
  document.addEventListener("keydown", function (ev) {
    var t = ev.target;
    if ((ev.key === "Enter" || ev.key === " ") && t.matches && t.matches('.mp-gros[data-ds-cle]')) { ev.preventDefault(); basculer(t); }
  });

  // Rangées de filtres : seulement celles de la page, jamais celles des cartes de match.
  var RANGEES = ".om-onglets,.jr-onglets,.filtres";
  function rangees() {
    tous(RANGEES).forEach(function (r) {
      if (r.closest(".ax-carte,.match") || r.classList.contains("ds-rangee")) return;
      r.classList.add("ds-rangee");
      var a = r.querySelector('.om-onglet-actif,.actif,[aria-selected="true"]');
      if (a) r.scrollLeft = Math.max(0, a.offsetLeft - r.offsetLeft - (r.clientWidth - a.offsetWidth) / 2);
    });
  }

  // Onglets : le choix fait sur une page est retrouvé quand on y revient (même session). Un lien avec # garde la priorité.
  var CLE = "archetype_onglets:" + location.pathname, voulus = location.hash ? {} : lire(CLE);
  function marque(b) {
    var g = b.closest("section[id],nav[id],div[id]"), d = b.dataset, k = Object.keys(d)[0];
    return g && k ? { groupe: g.id + "/" + k, attribut: "data-" + k.replace(/[A-Z]/g, function (c) { return "-" + c.toLowerCase(); }), valeur: d[k] } : null;
  }
  document.addEventListener("click", function (ev) {
    if (!ev.isTrusted) return;
    var b = ev.target.closest && ev.target.closest(".ds-rangee button");
    var m = b && marque(b); if (!m) return;
    voulus = {}; var v = lire(CLE); v[m.groupe] = [m.attribut, m.valeur]; ecrire(CLE, v);
  }, true);
  function retrouver() {
    Object.keys(voulus).forEach(function (g) {
      var zone = document.getElementById(g.split("/")[0]), v = voulus[g];
      var b = zone && tous(".ds-rangee button[" + v[0] + "]", zone).filter(function (x) { return x.getAttribute(v[0]) === v[1]; })[0];
      if (!b) return;
      delete voulus[g];
      if (!b.matches('.om-onglet-actif,.actif,[aria-selected="true"]')) b.click();
    });
  }

  function theme() {
    var b = document.getElementById("ax-bouton-theme");
    if (!b || !document.querySelector('script[src^="theme.js"]')) return;      // les autres pages ont leur propre script
    function montre() {
      var n = document.body.classList.contains("theme-nuit");
      b.textContent = n ? "☀" : "☾"; b.setAttribute("aria-label", n ? "Activer le mode clair" : "Activer le mode nuit");
    }
    montre();
    b.addEventListener("click", function () {
      var n = document.body.classList.toggle("theme-nuit");
      try { localStorage.setItem("archetype_theme_nuit", n ? "1" : "0"); } catch (e) { /* stockage indisponible */ }
      montre();
    });
  }

  var prevu = false;
  function passer() { prevu = false; introductions(); notes(); replis(); rangees(); retrouver(); }
  function bientot() { if (!prevu) { prevu = true; requestAnimationFrame(passer); } }
  theme(); passer();
  new MutationObserver(bientot).observe(document.querySelector(".ax-conteneur") || document.querySelector("main") || document.body, { childList: true, subtree: true });
  window.addEventListener("hashchange", bientot);
  document.addEventListener("click", function () { setTimeout(bientot, 0); });
})();
