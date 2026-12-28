/* af-duel.js — le duel (28/12/2026, décision de Patrick : direction 3 + calendrier de la 2). Présentation seule, lecture seule.
   1. Duels en grand : accueil (Selector du jour) et Analyse Verdict (Best sélection), à partir des vrais fichiers du site ;
   2. calendrier du Journal : résultats réels du Selector, jour par jour, avec les scores au toucher.
   Aucun calcul de pronostic, aucune sélection : l'ordre et les paris viennent des moteurs. */
(function () {
  "use strict";
  function esc(t) { return String(t == null ? "" : t).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function fr(x) { return Number(x).toFixed(2).replace(".", ","); }
  function charger(u) { return fetch(u + "?_=" + Date.now(), { cache: "no-store" }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }); }
  function jourDouala(d) { return new Intl.DateTimeFormat("en-CA", { timeZone: "Africa/Douala", year: "numeric", month: "2-digit", day: "2-digit" }).format(d); }
  function heureDouala(iso) { return new Date(iso).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit", timeZone: "Africa/Douala" }); }
  function jour(j, o) { return new Date(j + "T12:00:00Z").toLocaleDateString("fr-FR", Object.assign({ timeZone: "UTC" }, o)); }
  function ligne(x) { return String(x).replace(".", ","); }
  function signe(x) { x = +x; return (x > 0 ? "+" : "−") + ligne(Math.abs(x)); }

  /* Nom simple d'un pari, à partir du nom canonique du Selector. Un marché inconnu garde son nom d'origine : jamais d'invention. */
  function nomPari(m, d, e) {
    var i = String(m).indexOf("&"), r;
    if (i > 0) { var a = nomPari(m.slice(0, i), d, e), b = nomPari(m.slice(i + 1), d, e); return a + " et " + b.charAt(0).toLowerCase() + b.slice(1); }
    var S = { "1": d + " gagne", "2": e + " gagne", N: "Match nul", "1N": d + " ou nul", N2: e + " ou nul", "12": "Pas de match nul", btts_oui: "Les deux équipes marquent", btts_non: "Une équipe au moins ne marque pas",
      cage_dom_non: e + " marque", cage_ext_non: d + " marque", cage_dom_oui: e + " ne marque pas", cage_ext_oui: d + " ne marque pas" };
    if (Object.prototype.hasOwnProperty.call(S, m)) return S[m];
    if ((r = /^total_(plus|moins)_(\d+\.5)$/.exec(m))) return (r[1] === "plus" ? "Plus de " : "Moins de ") + ligne(r[2]) + " buts";
    if ((r = /^(dom|ext)_(plus|moins)_(\d+\.5)$/.exec(m))) return (r[1] === "dom" ? d : e) + " : " + r[2] + " de " + ligne(r[3]) + " but" + (+r[3] > 1 ? "s" : "");
    if ((r = /^handicap_(-?\d+\.5)\|(domicile|exterieur)$/.exec(m))) return "Handicap " + (r[2] === "domicile" ? d + " " + signe(r[1]) : e + " " + signe(-r[1]));
    if ((r = /^handicap_3issues_(-?\d+)\|(1|2)$/.exec(m))) return "Handicap 3 issues " + signe(r[1]) + " : " + (r[2] === "1" ? d : e);
    return String(m).replace(/_/g, " ");
  }

  function place(c) { return c ? c[0] + (c[0] === 1 ? "er" : "e") + ", " + c[1] + " pts" : ""; }
  function scores(L, n) {
    if (!L || !L.length) return "";
    return '<span class="du-scores" role="img" aria-label="Derniers scores de ' + esc(n) + ", son score en premier : " + L.map(function (x) { return x[0] + " à " + x[1]; }).join(", ") + '">' +
      L.map(function (x) { return '<i class="' + (x[0] > x[1] ? "v" : "") + '">' + x[0] + "–" + x[1] + "</i>"; }).join("") + "</span>";
  }
  function duel(x) {
    var t = Math.max.apply(null, (x.d + " " + x.e).split(/\s+/).map(function (w) { return w.length; }));
    return '<article class="du-duel' + (t > 11 || x.d.length > 17 || x.e.length > 17 ? " du-long" : "") + '">' +
      '<div class="du-camp du-dom"><span class="du-quand">' + esc(x.h) + "</span><h3>" + esc(x.d) + "</h3><p>" + place(x.cd) + "</p>" + scores(x.fd, x.d) + "</div>" +
      '<span class="ds-piece du-piece"><small>Cote</small>' + fr(x.cote) + "</span>" +
      '<div class="du-camp du-ext">' + scores(x.fe, x.e) + "<p>" + place(x.ce) + "</p><h3>" + esc(x.e) + "</h3></div>" +
      '<div class="du-pari"><b>' + esc(x.pari) + "</b><span>" + esc(x.raison || "") + '</span><small>' + esc(x.comp) + "</small></div></article>";
  }
  function pile(zone, L, titre, lien) {
    if (!L.length) { zone.hidden = true; return; }
    zone.hidden = false;
    var p = zone.querySelector(".du-pile"), gauche = p ? p.scrollLeft : 0;
    zone.innerHTML = '<div class="du-tete"><h2>' + esc(titre) + "</h2>" + lien + '</div><div class="du-pile" tabindex="0" role="group" aria-label="' + esc(titre) + '">' + L.map(duel).join("") + "</div>" +
      (L.length > 1 ? '<div class="du-points">' + L.map(function (x, i) { return '<button type="button" aria-label="' + esc(x.d + " – " + x.e) + '"' + (i ? "" : ' aria-current="true"') + "></button>"; }).join("") + "</div>" : "");
    p = zone.querySelector(".du-pile"); p.scrollLeft = gauche;
    var B = [].slice.call(zone.querySelectorAll(".du-points button")), C = [].slice.call(p.children);
    function montre() { if (C.length < 2) return; var n = Math.round(p.scrollLeft / (C[1].offsetLeft - C[0].offsetLeft)); B.forEach(function (b, i) { if (i === n) b.setAttribute("aria-current", "true"); else b.removeAttribute("aria-current"); }); }
    p.addEventListener("scroll", montre, { passive: true }); montre();
    B.forEach(function (b, i) { b.addEventListener("click", function () { p.scrollTo({ left: C[i].offsetLeft - C[0].offsetLeft, behavior: matchMedia("(prefers-reduced-motion:reduce)").matches ? "auto" : "smooth" }); }); });
  }
  // Fiche d'Analyse Verdict : ajoute les derniers scores au lieu du match et la phrase simple « passé x fois sur y »
  function completer(x, f, marche) {
    if (!f) return x;
    var D = f.derniers_matchs || {}, s = function (c) { return (D[c] || []).slice(0, 5).map(function (m) { return [m.marques, m.encaisses]; }); }, p = null;
    x.fd = s("dom"); x.fe = s("ext");
    Object.keys(f.paris || {}).forEach(function (g) { (f.paris[g] || []).forEach(function (q) { if (!p && q.marche === marche) p = q; }); });
    if (p && p.reussite_dom && p.reussite_ext) x.raison = "Passé " + p.reussite_dom[0] + " fois sur " + p.reussite_dom[1] + " chez " + x.d + ", et " + p.reussite_ext[0] + " fois sur " + p.reussite_ext[1] + " quand " + x.e + " se déplace.";
    return x;
  }

  /* ───── Accueil : les plus sûrs du Selector, matchs pas encore commencés ───── */
  function accueil(zone) {
    var auj = jourDouala(new Date()), dem = jourDouala(new Date(Date.now() + 864e5));
    var lire = function (j) { return charger("data/selector/classements/" + j + ".json").catch(function () { return null; }); };
    Promise.all([lire(auj), lire(dem), charger("data/classements_matchs.json").catch(function () { return null; })]).then(function (R) {
      var K = (R[2] && R[2].matchs) || {}, choix = null;
      [[R[0], "Les plus sûrs aujourd'hui"], [R[1], "Les plus sûrs demain"]].forEach(function (c) {
        if (choix || !c[0]) return;
        var L = (c[0].classement || []).filter(function (l) { return l.retenu && new Date(l.coup_d_envoi_utc) > Date.now(); });
        if (L.length) choix = { L: L, titre: c[1] };
      });
      if (!choix) { zone.innerHTML = '<p class="du-vide">Aucun pronostic retenu à venir pour aujourd\'hui ou demain. La sélection est publiée chaque nuit.</p>'; return; }
      var cinq = choix.L.slice(0, 5), X = cinq.map(function (l) {
        var k = K[l.match] || {};
        return { d: l.domicile, e: l.exterieur, h: heureDouala(l.coup_d_envoi_utc), comp: l.competition, cote: l.cote, pari: nomPari(l.marche, l.domicile, l.exterieur), cd: k.dom, ce: k.ext };
      });
      var lien = '<a href="selector.html">Voir les ' + choix.L.length + "</a>";
      pile(zone, X, choix.titre, lien);
      return charger("data/verif_pronostics/page_verif.json").then(function (V) {
        var F = {}; (V.matchs || []).forEach(function (m) { F[m.match_id] = m; });
        cinq.forEach(function (l, i) { completer(X[i], F[l.match], l.marche); });
        pile(zone, X, choix.titre, lien);
      }).catch(function () { /* scores indisponibles : les duels restent affichés sans eux */ });
    }).catch(function () { zone.hidden = true; });
  }

  /* ───── Analyse Verdict : Best sélection (choix fait par la page elle-même), prochains matchs ───── */
  function verdict(zone) {
    var essais = 0;
    (function attendre() {
      var B; try { B = BEST_SELECTION; } catch (e) { B = null; }     // eslint-disable-line no-undef
      if (!B || !DONNEES_PRETES()) { if (essais++ < 120) setTimeout(attendre, 250); else zone.hidden = true; return; }
      charger("data/classements_matchs.json").catch(function () { return null; }).then(function (R) {
        var K = (R && R.matchs) || {}, F = {}; document_matchs().forEach(function (m) { F[m.match_id] = m; });
        var L = []; B.forEach(function (b, id) { var m = F[id]; if (m && b && b.pari && new Date(m.coup_d_envoi_utc) > Date.now()) L.push([m, b.pari]); });
        L.sort(function (a, b) { return String(a[0].coup_d_envoi_utc).localeCompare(String(b[0].coup_d_envoi_utc)); });
        if (!L.length) { zone.hidden = true; return; }
        var j = jourDouala(new Date(L[0][0].coup_d_envoi_utc)), J = L.filter(function (x) { return jourDouala(new Date(x[0].coup_d_envoi_utc)) === j; });
        var X = J.slice(0, 5).map(function (x) {
          var m = x[0], p = x[1], k = K[m.match_id] || {};
          return completer({ d: m.domicile, e: m.exterieur, h: heureDouala(m.coup_d_envoi_utc), comp: m.competition, cote: p.cote, pari: p.libelle, cd: k.dom, ce: k.ext }, m, p.marche);
        });
        var auj = jourDouala(new Date());
        pile(zone, X, "Best sélection, " + (j === auj ? "aujourd'hui" : jour(j, { weekday: "long", day: "numeric", month: "long" })), '<button type="button" class="du-voir">' + (L.length > 1 ? "Voir les " + L.length : "Voir l'onglet") + "</button>");
        zone.addEventListener("click", function (ev) {
          if (!ev.target.closest(".du-voir")) return;
          var o = document.querySelector('[data-vf="bestSelection"]'); if (o) { o.click(); document.getElementById("vf-onglets").scrollIntoView(); }
        });
      });
    })();
  }
  function document_matchs() { try { return (DONNEES && DONNEES.matchs) || []; } catch (e) { return []; } }     // eslint-disable-line no-undef
  function DONNEES_PRETES() { return document_matchs().length > 0; }

  /* ───── Journal : calendrier des résultats réels du Selector ───── */
  function calendrier(zone) {
    charger("data/selector/bilan.json").then(function (B) {
      var P = B.par_jour || {}, R = B.retenus || {}, J = Object.keys(P).sort().filter(function (j) { return P[j].retenus && P[j].retenus.regles; });
      if (!J.length) { zone.hidden = true; return; }
      var n = R.regles, g = R.gagnes, taux = g / n * 100, choisi = J[J.length - 1], complet = false;
      zone.innerHTML = '<h2 class="jr-titre">Résultats du Selector</h2>' +
        '<div class="du-total" style="--p:' + taux.toFixed(1) + '"><div class="du-gagnes"><b>' + g + '</b><span>pronostics gagnés</span></div><span class="ds-piece">' + taux.toFixed(1).replace(".", ",") + '%</span><div class="du-perdus"><b>' + (n - g) + "</b><span>perdus</span></div></div>" +
        '<p class="jr-aide">Pronostics enregistrés avant le coup d\'envoi, depuis le ' + jour(J[0], { day: "numeric", month: "long" }) + ". Touchez un jour pour voir ses matchs.</p>" +
        '<div class="du-cal"></div>' + (J.length > 15 ? '<button type="button" class="du-plus du-avant">Voir les ' + J.length + " jours</button>" : "") + '<div class="du-res" aria-live="polite"></div>';
      function jours() {
        zone.querySelector(".du-cal").innerHTML = J.slice().reverse().slice(0, complet ? J.length : 15).map(function (j) {
          var r = P[j].retenus, q = Math.round(r.gagnes / r.regles * 100);
          return '<button type="button" data-j="' + j + '" aria-pressed="' + (j === choisi) + '" style="--f:' + Math.round(Math.max(0, (q - 35) * .65)) + '" aria-label="' + esc(jour(j, { weekday: "long", day: "numeric", month: "long" })) + " : " + r.gagnes + " gagnés sur " + r.regles + '"><span>' +
            jour(j, { weekday: "short", day: "numeric" }) + "</span><b>" + q + "%</b><small>" + r.gagnes + "/" + r.regles + "</small></button>";
        }).join("");
      }
      jours();
      var res = zone.querySelector(".du-res"), tout = false;
      function montrer() {
        var L = (B.pronostics || []).filter(function (p) { return p.jour === choisi && p.retenu && typeof p.gagne === "boolean"; }), r = P[choisi].retenus;
        res.innerHTML = "<h3>" + esc(jour(choisi, { weekday: "long", day: "numeric", month: "long" }).replace(/^./, function (c) { return c.toUpperCase(); })) + "<small>" + r.gagnes + " gagnés sur " + r.regles + "</small></h3>" +
          (tout ? L : L.slice(0, 6)).map(function (p) {
            return '<div class="du-fini' + (p.gagne ? "" : " du-non") + '"><span>' + esc(p.domicile) + "</span><strong>" + esc(String(p.score || "").replace("-", "–")) + "</strong><span>" + esc(p.exterieur) + "</span><small>" + esc(nomPari(p.marche, p.domicile, p.exterieur)) + ", cote " + fr(p.cote) + " : <b>" + (p.gagne ? "gagné" : "perdu") + "</b></small></div>";
          }).join("") + (L.length > 6 && !tout ? '<button type="button" class="du-plus">Voir les ' + L.length + " matchs</button>" : "");
      }
      zone.addEventListener("click", function (ev) {
        var b = ev.target.closest("[data-j]");
        if (b) { choisi = b.dataset.j; tout = false; zone.querySelectorAll("[data-j]").forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); }); montrer(); }
        else if (ev.target.closest(".du-avant")) { complet = true; jours(); ev.target.closest(".du-avant").remove(); }
        else if (ev.target.closest(".du-plus")) { tout = true; montrer(); }
      });
      montrer();
    }).catch(function () { zone.innerHTML = '<p class="jr-vide">Les résultats du Selector ne sont pas disponibles pour le moment.</p>'; });
  }

  window.AFDuel = { nomPari: nomPari };
  var z;
  if ((z = document.getElementById("duels-accueil"))) accueil(z);
  if ((z = document.getElementById("duels-verdict"))) verdict(z);
  if ((z = document.getElementById("calendrier"))) calendrier(z);
})();
