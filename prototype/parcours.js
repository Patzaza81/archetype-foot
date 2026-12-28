/* Prototype du parcours (28/12/2026). Lit seulement donnees.js, instantané des vrais fichiers du site. Aucun calcul de pronostic. */
(function () {
  "use strict";
  var D = window.D, vue = document.getElementById("vue"), nav = document.getElementById("nav"), tri = "surs", fam = "Tous", jourR = null;
  function e(t) { return String(t == null ? "" : t).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function fr(n, d) { return Number(n).toFixed(d == null ? 2 : d).replace(".", ","); }
  function nb(n) { return Number(n).toLocaleString("fr-FR"); }
  function pc(g, n) { return Math.round(g / n * 100) + " %"; }
  function s(n) { return n > 1 ? "s" : ""; }
  function maj(t) { return t.charAt(0).toUpperCase() + t.slice(1); }
  function douala(x) { return new Intl.DateTimeFormat("en-CA", { timeZone: "Africa/Douala", year: "numeric", month: "2-digit", day: "2-digit" }).format(x); }
  function heure(k) { return new Date(k).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit", timeZone: "Africa/Douala" }); }
  function dj(j, o) { return new Date(j + "T12:00:00Z").toLocaleDateString("fr-FR", Object.assign({ timeZone: "UTC" }, o)); }
  function nomJour(j) { var a = douala(new Date()), d = douala(new Date(Date.now() + 864e5)); return j === a ? "Aujourd'hui" : j === d ? "Demain" : maj(dj(j, { weekday: "long", day: "numeric" })); }
  function drapeau(c) { try { var d = window.drapeauCompetition(c); return d && d.symbole ? d.symbole + " " : ""; } catch (x) { return ""; } }
  function avenir(x) { return !x.ko || new Date(x.ko) > Date.now(); }

  /* Ce que fait chaque moteur : phrases tirées des pages et documents du site. b = bilan réel, L = pronostics à venir (donnees.js). */
  var M = {
    verdict: { n: "Verdict", q: "Ce pari passe-t-il souvent chez ces deux équipes ?", a: "Les vrais résultats de l'équipe qui reçoit chez elle et de celle qui se déplace à l'extérieur, puis les occasions créées (xG).", r: "Un avis clair : le pari tient, tient avec réserve, ou ne tient pas.", p: "pronostics_verif", sel: 1, dit: "Paris jugés « tient »" },
    categories: { n: "Catégories", q: "Ce match ressemble-t-il à ceux où ce pari passe ?", a: "Les buts marqués et encaissés des deux équipes, comparés aux intervalles favorables de chaque type de pari.", r: "Le ou les paris dont la catégorie convient au match.", p: "pronostics_verif", sel: 1 },
    best: { n: "Best sélection", q: "Quels sont les meilleurs paris de Catégories ?", a: "Les critères qui accompagnent les paris réellement gagnés de Catégories.", r: "Au plus cinq paris par type et par jour, jamais forcés.", p: "pronostics_verif", sel: 1 },
    sigma: { n: "Sigma", q: "Ce match remplit-il une règle qui a fait ses preuves ?", a: "Vingt règles choisies parmi 21 millions de stratégies testées sur les saisons passées.", r: "Au plus un pari par match.", p: "pronostics_sigma", sel: 1 },
    elites: { n: "Élites", q: "Ce match est-il assez net pour un pari strict ?", a: "Quatre types de paris seulement, chacun avec ses conditions : écart de buts, défense, victoires à domicile.", r: "Très peu de matchs, les plus nets.", p: "pronostics_elites", sel: 1 },
    pat: { n: "Pat sélection", q: "Que s'est-il passé dans les matchs au même profil ?", a: "Le profil du match (buts marqués, encaissés, points), comparé aux matchs passés du même profil.", r: "Cinq onglets, du profil simple aux paris Robustes qui passent toutes les épreuves.", p: "pronostics_pat", dit: "" },
    trident: { n: "Trident", q: "Un repère de la saison désigne-t-il ce pari ?", a: "Trois repères : les profils de match, les championnats réguliers et les équipes fiables.", r: "Un pari par match, avec une étoile quand deux repères sont d'accord.", p: "pronostics_trident" },
    scenarios: { n: "Scénarios", q: "Ce match suit-il un scénario connu ?", a: "Des situations précises d'attaque, de défense et de points, trouvées sur plusieurs saisons.", r: "Un pari par match et le scénario qui l'explique.", p: "pronostics_scenarios" },
    moteurs: { n: "Pronostics des moteurs", q: "Quel moteur est le meilleur pour ce type de pari ?", a: "Les résultats réels de chaque moteur, type de pari par type de pari.", r: "Les pronostics de la source la plus sûre, vérifiés sur les deux équipes.", p: "pronostics_moteurs" },
    gemini: { n: "Gemini", q: "L'actualité du match change-t-elle le pronostic ?", a: "Les absents, le classement, le style de jeu et les confrontations, cherchés sur Google par l'IA de Google.", r: "Le pronostic est confirmé, amélioré ou refusé.", p: "pronostics_gemini", dit: "Pronostics gardés après l'audit" },
    europe: { n: "Europe", q: "Que jouer en coupe d'Europe ?", a: "Ligue des champions, Ligue Europa et Ligue Conférence seulement.", r: "Deux méthodes : Europe-Gamma, et Sigma Europe pour le pari « pas de match nul ».", p: "pronostics_europe", dit: "" },
    v3: { n: "V3", q: "Combien de buts attendre ?", a: "Une estimation des buts de chaque équipe, comparée à la cote.", r: "Des paris contrôlés deux fois. Moteur expérimental.", p: "pronostics_v3" },
    selections: { n: "Équipe nationale", q: "Et pour les sélections nationales ?", a: "Les matchs officiels de sélections, sur les cinq dernières années, au même lieu.", r: "La même vérification que Verdict, pour les pays.", p: "pronostics_selections" }
  };
  M.selector = { n: "Selector", q: "Parmi tous ces paris, lesquels garder ?", a: "Les paris de Verdict, Catégories, Best sélection, Sigma et Élites, et leur chance estimée.", r: "Un seul pari par match : ce sont les pronostics du jour.", p: "selector" };
  M.corners = { n: "Corners et cartons", q: "Combien de corners et de cartons attendre ?", a: "Les lignes de corners et de cartons de chaque match, avec leur cote.", r: "Pour chaque ligne, plus ou moins, avec la chance estimée.", p: "corners_cartons" };
  D.moteurs.verdict.forEach(function (t, i, T) {
    function filtre(L) { return L.map(function (x) { return Object.assign({}, x, { P: x.P.filter(function (p) { return p.z.indexOf(t.z) >= 0; }) }); }).filter(function (x) { return x.P.length; }); }
    if (t.z) { t.L = filtre(T[0].L); t.F = filtre(T[0].F); }
  });
  D.moteurs.selector = [{ t: "Selector", b: { g: D.bilan.g, n: D.bilan.n }, L: D.pronos.map(function (x) { return { id: x.id, ko: x.ko, c: x.c, d: x.d, e: x.e, P: [{ p: x.p, cote: x.cote, r: x.rd ? pourquoi(x) : "" }] }; }) }];
  var ORDRE = ["selector", "verdict", "categories", "best", "sigma", "elites", "europe", "selections", "pat", "trident", "scenarios", "moteurs", "gemini", "v3", "corners"], ouvre = {}, passes = "";
  var CLE = { Verdict: "verdict", "Catégories": "categories", "Best sélection": "best", Sigma: "sigma", "Élites": "elites" };
  function reste(L) { return L.filter(avenir).filter(function (x) { return x.ko || x.j >= douala(new Date()); }); }
  function venir(k) { var o = D.moteurs[k].map(function (t) { return reste(t.L).length; }); return Math.max.apply(null, o); }
  function bilan(k) { var T = D.moteurs[k]; return T.length > 1 && k === "pat" ? null : T[0].b; }

  /* ───── Un pronostic : match, type de pari, sélection, fiabilité ; puis pourquoi ; la cote en dernier ───── */
  function pourquoi(x) {
    if (x.rd) return "Passé " + x.rd[0] + " fois sur " + x.rd[1] + " chez " + x.d + ", et " + x.re[0] + " fois sur " + x.re[1] + " quand " + x.e + " se déplace.";
    return "Ce match remplit une règle du moteur " + x.moteurs[0][0] + ".";
  }
  function confirmations(x) {
    var o = [], a = [], est = /estimé/.test(x.xg || "") ? ", estimées" : "";
    x.moteurs.forEach(function (m) {
      if (m[1] === "TIENT") o.push("Verdict : le pari tient sur les résultats des deux équipes.");
      else if (m[1] === "RESERVE") a.push("Verdict : le pari tient, mais avec réserve.");
      else o.push(m[0] + " propose ce pari.");
    });
    if (/confirme/.test(x.xg)) o.push("Les occasions créées (xG" + est + ") vont dans le même sens.");
    else if (/contredit/.test(x.xg)) a.push("Les occasions créées (xG" + est + ") disent le contraire.");
    else if (/limite/.test(x.xg)) a.push("Les occasions créées (xG" + est + ") sont à la limite pour ce pari.");
    if (x.opposes) a.push(x.opposes + " avis contraire" + s(x.opposes) + " parmi les moteurs.");
    if (info(x).abs) [x.d, x.e].forEach(function (n, i) { if (info(x).abs[i].length) a.push("Absents de " + n + " : " + info(x).abs[i].map(function (y) { return y[0] + " (" + y[1] + ")"; }).join(", ") + "."); });
    return [o, a, info(x).abs ? (info(x).abs[0].length + info(x).abs[1].length ? "" : "Aucun absent publié par FotMob.") : "Absents pas encore publiés pour ce match."];
  }
  function rang(c) { return c ? c[0] + (c[0] === 1 ? "er" : "e") + ", " + c[1] + " points" : "non publié"; }
  function info(x) { return D.infos[x.id] || {}; }
  function equipes(x) {
    var i = info(x), n = i.cd && i.ce ? Math.abs(i.cd[1] - i.ce[1]) : null;
    return "<h4>Classement</h4>" + '<div class="deux"><p><b>' + e(x.d) + "</b><br>" + rang(i.cd) + "</p><p><b>" + e(x.e) + "</b><br>" + rang(i.ce) + "</p></div>" + (n == null ? "" : '<p class="note">Écart : ' + n + " point" + s(n) + ".</p>");
  }
  // historique : le module du site (À domicile, À l'extérieur, H2H), inchangé
  function histo(x) { return window.AFDerniers.bloc({ match_id: x.id, domicile: x.d, exterieur: x.e }) || '<p class="note">Historique indisponible pour ce match.</p>'; }
  function match(x) {
    return '<div class="match"><span>' + e(x.d) + "</span><time>" + (x.s ? x.s[0] + " – " + x.s[1] : x.ko ? heure(x.ko) : e(x.h || "")) + "</time><span>" + e(x.e) + "</span></div>";
  }
  /* Le pari et sa cote, côte à côte, même importance (Patrick, 28/12/2026 : la cote est un élément charnière) */
  function cote(c) { return '<span class="cote"><small>Cote</small>' + fr(c) + "</span>"; }
  function prono(x, ouvert) {
    var c = confirmations(x), q = Math.round(x.proba * 100);
    return '<details class="prono"' + (ouvert ? " open" : "") + "><summary>" + match(x) +
      '<div class="corps"><div class="pari"><div><p class="type">' + e(x.f) + '</p><h3>' + e(x.p) + "</h3></div>" + cote(x.cote) + "</div>" +
      '<div class="fiab"><span>Fiabilité</span><i style="--p:' + q + '"></i><b>' + q + " %</b></div>" +
      '<p class="raison">' + e(pourquoi(x)) + "</p>" +
      '<p class="par">Proposé par ' + x.moteurs.map(function (m) { return "<b>" + e(m[0]) + "</b>"; }).join(", ") + "</p>" +
      '<div class="pied"><span class="ouvrir">Voir l\'analyse</span></div></div></summary>' +
      '<div class="analyse"><p class="comp">' + drapeau(x.c) + e(x.c) + "</p>" +
      (c[0].length ? '<h4>Ce qui confirme</h4><ul class="oui">' + c[0].map(function (t) { return "<li>" + e(t) + "</li>"; }).join("") + "</ul>" : "") +
      '<h4>Points d\'attention</h4><ul class="non">' + c[1].map(function (t) { return "<li>" + e(t) + "</li>"; }).join("") + (c[2] ? '<li class="info">' + e(c[2]) + "</li>" : "") + "</ul>" +
      equipes(x) +
      histo(x) +
      "<h4>Les moteurs qui le proposent</h4>" + '<div class="puces">' + x.moteurs.map(function (m) { return '<a href="#moteur/' + CLE[m[0]] + '">' + e(m[0]) + "</a>"; }).join("") + "</div>" +
      '<p class="note">Cote BetPawa ' + fr(x.cote) + (x.cote_le ? ", relevée le " + new Date(x.cote_le).toLocaleString("fr-FR", { day: "numeric", month: "long", hour: "2-digit", minute: "2-digit", timeZone: "Africa/Douala" }) : "") + ".</p></div></details>";
  }
  function issue(p) { return p.ok == null ? "" : '<em class="issue ' + (p.ok ? "ok" : "ko") + '">' + (p.ok ? "Gagné" : "Perdu") + "</em>"; }
  function simple(x) {     // carte d'un moteur : se déplie, tous ses paris, classement, absents et historique
    var p = x.P[0], n = x.P.length - 1, a = info(x).abs;
    return '<details class="prono"><summary>' + match(x) + '<div class="corps"><div class="pari"><h3>' + e(p.p) + issue(p) + "</h3>" + cote(p.cote) + "</div>" + (p.r ? '<p class="raison">' + e(p.r) + "</p>" : "") +
      '<div class="pied"><span class="ouvrir">' + (n ? "Voir l'analyse et " + n + " autre" + s(n) + " pari" + s(n) : "Voir l'analyse") + "</span><span>" + maj(dj(x.ko ? douala(new Date(x.ko)) : x.j, { weekday: "short", day: "numeric" })) + "</span></div></div></summary>" +
      '<div class="analyse"><p class="comp">' + drapeau(x.c) + e(x.c) + "</p>" + (n ? "<h4>Ses autres paris</h4>" + x.P.slice(1).map(function (q) { return '<div class="autre"><div><b>' + e(q.p) + issue(q) + "</b><span>" + e(q.r) + "</span></div><strong>" + fr(q.cote) + "</strong></div>"; }).join("") : "") + equipes(x) +
      (a ? "<h4>Absents</h4>" + [x.d, x.e].map(function (m, i) { return "<p>" + e(m) + " : " + (a[i].length ? a[i].map(function (y) { return e(y[0]) + " (" + e(y[1]) + ")"; }).join(", ") : "aucun publié") + "</p>"; }).join("") : "") + "<h4>Historique</h4>" + histo(x) + "</div></details>";
  }
  function jours() { return D.jours.map(function (j) { return { j: j.j, n: j.analyses, L: D.pronos.filter(function (x) { return x.j === j.j && avenir(x); }) }; }).filter(function (j) { return j.L.length; }); }
  function reel(b) { return b ? "<b>" + nb(b.g) + "</b> gagnés sur <b>" + nb(b.n) + "</b>" : "Pas encore de bilan publié"; }
  function periode(b) { return b && b.du ? "Du " + dj(b.du, { day: "numeric", month: "long" }) + " au " + dj(b.au, { day: "numeric", month: "long" }) : ""; }
  function ligneMoteur(k) {
    var m = M[k], n = venir(k), o = D.moteurs[k].length;
    return '<a class="moteur" href="#moteur/' + k + '"><h3>' + e(m.n) + "</h3><p>" + e(m.q) + '</p><div><span>' + (n ? "<b>" + n + "</b> match" + s(n) + " à venir" : k === "corners" ? "Sur sa page" : "Aucun match à venir") + (o > 1 ? ", " + o + " onglets" : "") + "</span><span>" + (k === "pat" ? "Un bilan par onglet" : reel(bilan(k))) + "</span></div></a>";
  }
  // tous les moteurs d'un coup d'œil, sans défiler sur le côté
  function grille() { return '<div class="grille">' + ORDRE.map(function (k) { var n = venir(k); return '<a href="#moteur/' + k + '"><b>' + e(M[k].n) + "</b><span>" + (n ? n + " match" + s(n) + " à venir" : k === "corners" ? "Sur sa page" : k === "europe" ? "Résultats passés" : "Pas de match") + "</span></a>"; }).join("") + "</div>"; }
  function flux() {
    return '<div class="flux"><div class="cinq">' + Object.keys(M).filter(function (k) { return M[k].sel; }).map(function (k) { return '<a href="#moteur/' + k + '">' + e(M[k].n) + "</a>"; }).join("") + '</div><p class="fleche" aria-hidden="true">↓</p><a class="sel" href="#moteur/selector"><b>Selector</b><span>compare leurs paris et garde les plus sûrs, un seul par match</span></a><p class="fleche" aria-hidden="true">↓</p><a class="res" href="#pronostics">Les pronostics du jour</a></div>';
  }

  var V = {
    accueil: function () {
      var J = jours(), j = J[0];
      return '<section class="intro"><h1>Les pronostics foot les plus sûrs du jour</h1><p>Un seul pari par match, trouvé et expliqué par nos moteurs d\'analyse.</p></section><div class="rangee rail" role="group" aria-label="Les moteurs"><a class="tous" href="#moteurs">Les moteurs</a>' + ORDRE.map(function (k) { return '<a href="#moteur/' + k + '">' + e(M[k].n) + "</a>"; }).join("") + "</div>" +
        (j ? '<div class="tete"><h2>' + e(nomJour(j.j)) + '</h2><a href="#pronostics">Voir les ' + j.L.length + "</a></div>" + j.L.slice().sort(surs).slice(0, 3).map(function (x) { return prono(x); }).join("") + '<a class="bouton" href="#pronostics">Tous les pronostics</a>'
          : '<p class="vide">Tous les matchs de cet instantané ont commencé. Sur le vrai site, la sélection suivante apparaît chaque nuit.</p>') +
        '<section><h2>D\'où viennent ces pronostics</h2>' + flux() + "</section><section><h2>Tous les moteurs</h2>" + grille() + '<a class="bouton second" href="#moteurs">Ce que fait chaque moteur</a></section>' +
        '<section><h2>Est-ce que ça marche ?</h2><a class="preuve" href="#resultats"><b>' + D.bilan.g + "</b><span>pronostics gagnés sur " + D.bilan.n + " terminés, tous enregistrés avant le match</span></a></section>" +
        '<section><h2>Aller plus loin</h2><div class="liens">' + [["#tickets", "Tickets du jour", "Des pronostics déjà réunis, de 2 à 5 matchs"], ["../journal.html", "Journal", "Les types de paris qui gagnent, par championnat"], ["../corners_cartons.html", "Corners et cartons", "Les lignes de corners et de cartons"], ["../systeme.html", "Système", "L'état des données du site"], ["../compte.html", "Mon compte", "Votre abonnement"]].map(function (l) { return '<a href="' + l[0] + '"><b>' + l[1] + "</b><span>" + l[2] + "</span></a>"; }).join("") + "</div></section>";
    },
    pronostics: function (a) {
      var J = jours(), j = J.filter(function (x) { return x.j === a; })[0] || J[0];
      if (!j) return '<h1>Pronostics</h1><p class="vide">Aucun match à venir dans cet instantané.</p>';
      var F = ["Tous"].concat(j.L.map(function (x) { return x.f; }).filter(function (f, i, L) { return L.indexOf(f) === i; })); if (F.indexOf(fam) < 0) fam = "Tous";
      var L = j.L.filter(function (x) { return fam === "Tous" || x.f === fam; }).sort(tri === "surs" ? surs : function (x, y) { return x.ko.localeCompare(y.ko); });
      return "<h1>Pronostics</h1>" + '<div class="rangee jours">' + J.map(function (x) { return '<a href="#pronostics/' + x.j + '"' + (x === j ? ' aria-current="true"' : "") + "><b>" + e(nomJour(x.j)) + "</b><span>" + x.L.length + "</span></a>"; }).join("") + "</div>" +
        '<div class="rangee">' + F.map(function (f) { return '<button type="button" data-fam="' + e(f) + '" aria-pressed="' + (f === fam) + '">' + e(f) + "</button>"; }).join("") + "</div>" +
        '<div class="tri"><span>' + L.length + " pronostic" + s(L.length) + '</span><button type="button" data-tri>' + (tri === "surs" ? "Plus fiables d'abord" : "Par heure") + "</button></div>" + L.map(function (x) { return prono(x); }).join("") +
        '<p class="note">La fiabilité est la chance estimée par le Selector. En réel, ' + D.bilan.g + " pronostics gagnés sur " + D.bilan.n + ' (' + pc(D.bilan.g, D.bilan.n) + "). Un pronostic peut toujours perdre.</p>";
    },
    moteurs: function () {
      var A = ORDRE.filter(function (k) { return M[k].sel || k === "selector"; }), B = ORDRE.filter(function (k) { return A.indexOf(k) < 0; });
      return "<h1>Les moteurs</h1>" + '<p class="chapo">Chaque moteur pose une question différente au match. Voici laquelle, et ce qu\'il a réellement gagné.</p>' + grille() +
        "<h2>Ils font les pronostics du jour</h2>" + flux() + A.map(ligneMoteur).join("") +
        '<h2>Ils travaillent à part</h2><p class="chapo">Leurs pronostics ne passent pas par le Selector. Consultez-les chez eux.</p>' + B.map(ligneMoteur).join("");
    },
    moteur: function (k, n) {
      var m = M[k]; if (!m) return V.moteurs();
      var T = D.moteurs[k], t = T[+n] || T[0], i = T.indexOf(t), b = t.b, A = reste(t.L), F = t.F || [], C = t.L.filter(function (x) { return x.ko && !avenir(x); }), vu = passes || (!A.length && F.length ? "1" : "0"), L = vu === "1" ? F : vu === "2" ? C : A, plus = ouvre[k + i + passes], dit = [i ? "" : m.dit, periode(b)].filter(Boolean);
      return '<a class="retour" href="#moteurs">← Les moteurs</a><h1>' + e(m.n) + '</h1><p class="question">' + e(m.q) + "</p>" +
        '<details class="fiche"><summary>Comment il travaille</summary><dl><dt>Ce qu\'il analyse</dt><dd>' + e(m.a) + "</dd><dt>Ce qu'il apporte</dt><dd>" + e(m.r) + "</dd></dl></details>" +
        (T.length > 1 ? '<div class="rangee onglets">' + T.map(function (x, y) { return '<a href="#moteur/' + k + "/" + y + '"' + (x === t ? ' aria-current="true"' : "") + ">" + e(x.t) + (reste(x.L).length || !x.F.length ? " <span>" + reste(x.L).length + "</span>" : "") + "</a>"; }).join("") + "</div>" : "<br>") +
        '<div class="bil"><b>' + (T.length > 1 ? "Résultats réels de « " + e(t.t) + " »" : "Ses résultats réels") + "</b><p>" + reel(b) + (b ? " (" + pc(b.g, b.n) + ")" : "") + "</p>" + (dit.length ? "<small>" + dit.map(e).join(". ") + ".</small>" : "") + "</div>" +
        (k === "corners" ? "<h2>Ses lignes sont sur sa page</h2>" : '<div class="bascule' + (C.length ? " trois" : "") + '"><button type="button" data-passes="0" aria-pressed="' + (vu === "0") + '">À venir <span>' + A.length + '</span></button><button type="button" data-passes="1" aria-pressed="' + (vu === "1") + '">Terminés' + (k === "selector" ? "" : " <span>" + F.length + "</span>") + "</button></div>").replace("</button>", "</button>" + (C.length ? '<button type="button" data-passes="2" aria-pressed="' + (vu === "2") + '">Commencés <span>' + C.length + "</span></button>" : "")) +
        (k !== "corners" && !L.length ? '<p class="vide">' + (k === "selections" ? "Aucun match de sélections nationales dans les données du site pour l'instant. Ce moteur affichera ses pronostics dès qu'un match officiel sera collecté." : vu === "1" ? "Aucun match terminé dans cet onglet." : "Aucun match à venir dans cet onglet.") + "</p>" : "") + L.slice(0, plus ? L.length : 10).map(simple).join("") +
        (L.length > 10 && !plus ? '<button type="button" class="bouton" data-plus="' + k + i + passes + '">Afficher les ' + (L.length - 10) + " autres</button>" : "") + '<a class="bouton second" href="../' + m.p + '.html">Ouvrir sa page complète</a>';
    },
    tickets: function () {
      var J = Object.keys(D.tickets).sort().filter(function (j) { return j >= douala(new Date()); });
      function bloc(t, titre) {
        if (!t.every(function (p) { return new Date(p.coup_d_envoi_utc) > Date.now(); })) return "";
        return '<div class="ticket"><div class="pari"><h3>' + e(titre) + "</h3>" + cote(t.reduce(function (c, p) { return c * p.cote; }, 1)).replace("Cote", "Cote totale") + "</div><ol>" + t.map(function (p) { return "<li><div><span>" + heure(p.coup_d_envoi_utc) + "  " + e(p.domicile) + " – " + e(p.exterieur) + "</span><b>" + e(p.libelle) + "</b></div><strong>" + fr(p.cote) + "</strong></li>"; }).join("") + '</ol></div>';
      }
      var h = J.map(function (j) {
        var T = D.tickets[j], o = "";
        [2, 3].forEach(function (n) { ((T.coriaces || {}).tickets || {})[n] && T.coriaces.tickets[n].forEach(function (t) { o += bloc(t, "Les " + n + " meilleurs"); }); });
        [2, 3, 4, 5].forEach(function (n) { (T.tickets[n] || []).forEach(function (t) { o += bloc(t, "Ticket de " + n + " matchs"); }); });
        return o && "<h2>" + e(nomJour(j)) + "</h2>" + o;
      }).join("");
      return '<h1>Tickets</h1><p class="chapo">Des pronostics déjà réunis. Un ticket est perdu dès qu\'un seul pronostic est perdu.</p>' + (h || '<p class="vide">Aucun ticket complet à venir.</p>') + '<a class="bouton second" href="../tickets.html">Résultats et méthode des tickets</a>';
    },
    resultats: function () {
      var J = Object.keys(D.bilan.jours).sort().reverse(); jourR = jourR || J[0];
      var F = D.finis.filter(function (x) { return x.j === jourR; }), K = [].concat.apply([], ORDRE.slice(1).map(function (k) { return D.moteurs[k].map(function (t, i) { return { k: k, i: i, n: M[k].n + (i || k === "pat" ? ", " + t.t : ""), b: t.b }; }).filter(function (o) { return o.b && (o.k === "pat" || o.k === "trident" || o.k === "europe" || !o.i); }); }));
      return "<h1>Résultats</h1>" + '<div class="preuve"><b>' + D.bilan.g + "</b><span>gagnés sur " + D.bilan.n + " pronostics terminés (" + pc(D.bilan.g, D.bilan.n) + ")</span></div>" + '<p class="chapo">Tous enregistrés avant le coup d\'envoi, depuis le ' + dj(J[J.length - 1], { day: "numeric", month: "long" }) + ". Touchez un jour.</p>" +
        '<div class="cal">' + J.slice(0, 15).map(function (j) { var r = D.bilan.jours[j]; return '<button type="button" data-jour="' + j + '" aria-pressed="' + (j === jourR) + '"><span>' + dj(j, { weekday: "short", day: "numeric" }) + "</span><b>" + r.g + "/" + r.n + "</b><small>" + pc(r.g, r.n) + "</small></button>"; }).join("") + "</div>" +
        '<h2 id="jour">' + maj(dj(jourR, { weekday: "long", day: "numeric", month: "long" })) + "</h2>" + F.map(function (x) { return '<div class="fini ' + (x.ok ? "ok" : "ko") + '"><div><b>' + e(x.p) + "</b><span>" + e(x.d) + " " + e(String(x.s).replace("-", "–")) + " " + e(x.e) + ", cote " + fr(x.cote) + "</span></div><strong>" + (x.ok ? "Gagné" : "Perdu") + "</strong></div>"; }).join("") +
        "<h2>Moteur par moteur</h2>" + K.map(function (o) { return '<a class="barre" href="#moteur/' + o.k + "/" + o.i + '"><span>' + e(o.n) + "</span><span>" + nb(o.b.g) + " sur " + nb(o.b.n) + '</span><i style="--p:' + (o.b.g / o.b.n * 100).toFixed(1) + '"></i></a>'; }).join("") +
        '<p class="note">Les moteurs ne jouent pas les mêmes paris ni les mêmes périodes : comparez avec prudence.</p><a class="bouton second" href="../journal.html">Ouvrir le Journal complet</a>';
    }
  };
  function surs(x, y) { return y.proba - x.proba || x.ko.localeCompare(y.ko); }

  var ICO = { accueil: '<path d="M4 11.2 12 4l8 7.2V20h-5.4v-5.4H9.4V20H4z"/>', pronostics: '<circle cx="12" cy="12" r="8.2"/><path d="m8.4 12.2 2.5 2.5 4.8-5.2"/>', moteurs: '<rect x="4" y="4" width="6.5" height="6.5" rx="1.5"/><rect x="13.5" y="4" width="6.5" height="6.5" rx="1.5"/><rect x="4" y="13.5" width="6.5" height="6.5" rx="1.5"/><rect x="13.5" y="13.5" width="6.5" height="6.5" rx="1.5"/>', tickets: '<path d="M4 7h16v3.4a1.8 1.8 0 0 0 0 3.4V17H4v-3.2a1.8 1.8 0 0 0 0-3.4z"/>', resultats: '<path d="M5 19V11M12 19V5M19 19v-6"/>' };
  nav.innerHTML = [["accueil", "Accueil"], ["pronostics", "Pronostics"], ["moteurs", "Moteurs"], ["tickets", "Tickets"], ["resultats", "Résultats"]].map(function (n) { return '<a href="#' + n[0] + '"><svg viewBox="0 0 24 24" width="24" height="24" aria-hidden="true">' + ICO[n[0]] + "</svg>" + n[1] + "</a>"; }).join("");
  var avant = null;
  function rendre(garder) {
    var h = location.hash.slice(1).split("/"), k = V[h[0]] ? h[0] : "accueil", y = scrollY;
    vue.innerHTML = V[k](h[1], h[2]); vue.dataset.vue = k;
    if (k !== "moteur") passes = "";
    nav.querySelectorAll("a").forEach(function (a) { if (a.hash === "#" + (k === "moteur" ? "moteurs" : k)) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current"); });
    window.scrollTo(0, garder || (k === "moteur" && avant === h[1]) ? y : 0); avant = k === "moteur" ? h[1] : null;
    var o = vue.querySelector(".onglets [aria-current]"); if (o) o.parentNode.scrollLeft = o.offsetLeft - 60;
  }
  vue.addEventListener("click", function (ev) {
    var b = ev.target.closest("button"); if (!b) return;
    if (b.dataset.passes != null) { if (b.dataset.passes === "1" && location.hash.indexOf("moteur/selector") > 0) { location.hash = "resultats"; return; } passes = b.dataset.passes; rendre(true); } else if (b.dataset.plus) { ouvre[b.dataset.plus] = 1; rendre(true); } else if (b.dataset.fam) { fam = b.dataset.fam; rendre(true); } else if (b.hasAttribute("data-tri")) { tri = tri === "surs" ? "heure" : "surs"; rendre(true); }
    else if (b.dataset.jour) { jourR = b.dataset.jour; rendre(true); document.getElementById("jour").scrollIntoView({ block: "start" }); }
  });
  var bt = document.getElementById("theme");
  function icone() { bt.textContent = document.body.classList.contains("nuit") ? "☀" : "☾"; }
  bt.addEventListener("click", function () { var n = document.body.classList.toggle("nuit"); document.body.classList.toggle("theme-nuit", n); try { localStorage.setItem("archetype_theme_nuit", n ? "1" : "0"); } catch (x) { /* stockage indisponible */ } icone(); });
  window.addEventListener("hashchange", function () { rendre(); }); icone(); window.AFDerniers.pret.then(function () { rendre(); });
})();
