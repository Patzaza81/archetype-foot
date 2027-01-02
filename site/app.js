/* Interface du parieur : affiche des pronostics déjà calculés (site/donnees/). Aucun calcul de pronostic ici. */
(function () {
  "use strict";
  var vue = document.getElementById("vue"), racine = document.documentElement, HEURE = "Africa/Douala";
  var P = null, R = null, O = null, compte = null, service = true, jourChoisi = null, visibles = 30, ouvrir = null, symbole = "", retour = false;
  function e(t) { return String(t == null ? "" : t).replace(/[&<>"']/g, function (c) { return "&#" + c.charCodeAt(0) + ";"; }); }
  function fr(n, d) { return Number(n).toFixed(d).replace(".", ",").replace("-", "−"); }
  function s(n) { return n > 1 ? "s" : ""; }
  function maj(t) { return t.charAt(0).toUpperCase() + t.slice(1); }
  function douala(x) { return new Intl.DateTimeFormat("en-CA", { timeZone: HEURE, year: "numeric", month: "2-digit", day: "2-digit" }).format(x); }
  function heure(k) { return new Date(k).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit", timeZone: HEURE }); }
  function date(j, o) { return new Date(j + "T12:00:00Z").toLocaleDateString("fr-FR", Object.assign({ timeZone: "UTC" }, o)).replace(/\b1 (?=[a-zéû]{3,})/, "1er "); }
  function nomJour(j) {
    var h = Date.now();
    return j === douala(h) ? "Aujourd'hui" : j === douala(h + 864e5) ? "Demain" : j === douala(h - 864e5) ? "Hier" : maj(date(j, { weekday: "long", day: "numeric", month: "long" }));
  }
  function jour(x) { return douala(new Date(x.ko)); }
  function drapeau(c) { try { return window.drapeauCompetition(c).symbole + " "; } catch (_) { return ""; } }
  function avenir(x) { return new Date(x.ko) > Date.now(); }
  function jours(L) { return L.map(jour).filter(function (j, i, T) { return T.indexOf(j) === i; }).sort(); }

  /* ───── données ───── */
  function lire(u) { return fetch(u, { cache: "no-cache" }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }); }
  function api(chemin, corps) {
    return fetch("/api" + chemin, corps ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corps) } : {}).then(function (r) {
      if (!/json/.test(r.headers.get("content-type") || "")) throw Object.assign(new Error("Les comptes ne sont pas disponibles sur ce site."), { absent: true });
      return r.json().then(function (d) { if (!r.ok) throw Object.assign(new Error(d.erreur), { statut: r.status }); return d; });
    }, function () { throw new Error("Pas de connexion. Réessayez."); });
  }
  function charger() {
    return Promise.all([
      lire("donnees/pronostics.json").then(function (d) { P = d; }, function () { P = P || false; }),
      lire("donnees/offre.json").then(function (d) { O = d; }, function () {}),
      api("/moi").then(function (d) { compte = d.compte; service = true; }, function (x) { if (x.absent) service = false; })
    ]).then(function () {
      if (P && P.acces === "abonnes" && compte && compte.abonne) return api("/pronostics").then(function (d) { P = { genere_le: d.genere_le, acces: P.acces, classement: P.classement, paris: d.paris }; }, function () {});
    });
  }

  /* ───── cartes ───── */
  function paris(x) { return x.paris || [x]; }                  // tous les pronostics du match, le mieux classé d'abord
  function ligneRang(p) { return (P.classement || []).filter(function (l) { return l.rang === p.rang; })[0]; }
  function jourMatch(x) { return maj(new Date(x.ko).toLocaleDateString("fr-FR", { weekday: "short", day: "numeric", month: "short", timeZone: HEURE }).replace(/\./g, "")); }
  var SYMBOLES = [["", "Tout"], ["etoile", "Top 10"], ["vert", "Réguliers"], ["prudence", "Prudence"]];
  function signe(k) { return k === "etoile" ? '<span class="marque marque-or" aria-hidden="true">★</span>' : k ? '<span class="marque marque-' + k + '" aria-hidden="true"></span>' : ""; }
  function genre(p) { return p.etoile ? "etoile" : p.prudence ? "prudence" : p.vert ? "vert" : ""; }
  function marque(p) { var k = genre(p); return k ? signe(k) + '<span class="lu">' + { etoile: "Top 10", vert: "Régulier", prudence: "Prudence" }[k] + " : </span>" : ""; }
  function pastille(p) {
    return '<span class="vf-cat-chip' + (genre(p) ? " puce-" + genre(p) : "") + '" role="listitem"><span class="vf-cat-nom">' + marque(p) + e(p.pari) + '</span><span class="vf-cat-cote">Cote ' + fr(p.cote, 2) + (p.moteur ? " · " + e(p.moteur) + ", rang " + p.rang : "") + "</span></span>";
  }
  function pourquoi(p) {
    var l = ligneRang(p), h = p.histoire, r = l && l.paris ? [l.gagnes, l.paris, l.du, l.au] : p.recents, J = { day: "numeric", month: "long" };
    return '<div class="om-bloc"><div class="om-bloc-titre">Pourquoi ce pari : ' + e(p.pari) + '</div><ul class="el-regle">' +
      (r ? "<li>" + (p.moteur ? "<b>" + e(p.moteur) + "</b> est notre meilleur moteur sur ce type de pari" : "Ce type de pari") + " : " + r[0] + " réussi" + s(r[0]) + " sur " + r[1] + " (" + Math.round(100 * r[0] / r[1]) + " %), vrais paris du " + date(r[2], J) + " au " + date(r[3], J) + ".</li>" : "") +
      (h ? "<li>Sur les anciennes saisons (" + h[2] + "-" + (h[2] + 1) + " à " + h[3] + "-" + (h[3] + 1) + ") : " + h[0].toLocaleString("fr-FR") + " réussis sur " + h[1].toLocaleString("fr-FR") + " (" + Math.round(100 * h[0] / h[1]) + " %).</li>" : "") + "</ul></div>";
  }
  function carte(x) {                                          // plaque des moteurs (pmCarte d'archetype_moteurs.js) : même structure, mêmes classes
    var L = x.reserve ? [] : paris(x), ouverte = !x.reserve && ouvrir === x.id, d = drapeau(x.competition).trim();
    return '<section class="ax-carte' + (ouverte ? "" : " ax-replie") + '" id="m-' + e(x.id) + '"' + (x.reserve ? "" : ' data-carte tabindex="0" role="group" aria-expanded="' + ouverte + '"') + '><div class="ax-match"><div class="ax-ligne-match"><span class="ax-equipe ax-dom">' + e(x.domicile) + '</span><div class="ax-horaire"><strong>' + heure(x.ko).replace(":", "h") + "</strong><span>" + e(jourMatch(x)) + '</span></div><span class="ax-equipe ax-ext">' + e(x.exterieur) + "</span></div>" +
      '<div class="ax-match-bas"><p class="ax-competition">' + (d ? '<span class="af-drapeau" aria-hidden="true">' + d + "</span>" : "") + e(x.competition) + "</p></div></div>" +
      (x.reserve ? '<div class="om-corps"><p class="pt-cle">Pronostic réservé aux abonnés.</p><a class="bouton" href="#compte">Voir l\'abonnement</a></div></section>' :
        AF_EQUIPES.classement(x) + '<div class="om-corps"><div class="vf-cat-marches" role="list" aria-label="Pronostics du match">' + L.map(pastille).join("") + "</div>" +
        L.map(function (p) { return '<div class="pt-cle">' + (L.length > 1 ? "<b>" + e(p.pari) + "</b> : " : "") + e(p.raison) + "</div>"; }).join("") + AF_EQUIPES.repli(x) + (avenir(x) ? "" : '<div class="om-info">Match commencé.</div>') +
        '<span class="pt-voir" aria-hidden="true">Toucher la plaque pour le détail ▾</span><div class="pt-detail">' + L.map(pourquoi).join("") + '<div class="om-info">' + e(x.explication) + '</div></div></div><div class="ax-details"><div class="ax-details-corps">' + AF_EQUIPES.detail(x) + "</div></div></section>");
  }
  function basculer(c) {                                       // toucher n'importe où sur la plaque ; l'écran ne saute pas
    var avant = c.getBoundingClientRect().top, replie = !c.classList.contains("ax-replie"), haut = document.querySelector(".haut").getBoundingClientRect().bottom + 8;
    c.classList.toggle("ax-replie", replie); c.setAttribute("aria-expanded", String(!replie));
    var apres = c.getBoundingClientRect().top;
    if (replie && avant < haut) scrollBy(0, apres - haut); else if (Math.abs(apres - avant) > 1) scrollBy(0, apres - avant);
  }
  var PIED = '<p class="pied">Réservé aux adultes. Un pari peut toujours perdre : ne misez que ce que vous pouvez perdre. Heures du Cameroun. Cotes BetPawa relevées avant le match, elles peuvent changer.</p>';

  /* ───── pages ───── */
  function pronostics() {
    if (!P) return "<h1>Les pronostics du jour</h1><p class=\"vide\">Les pronostics ne se chargent pas. Vérifiez votre connexion.</p><button type=\"button\" class=\"bouton\" data-recharger>Réessayer</button>";
    var L = P.paris.filter(function (x) { return avenir(x) || Date.now() - new Date(x.ko) < 3 * 36e5; }), J = jours(L), auj = douala(Date.now());
    if (!J.length) return "<h1>Les pronostics du jour</h1><p class=\"vide\">Nos moteurs n'ont pas de pronostic pour le moment.</p>" + PIED;
    if (J.indexOf(jourChoisi) < 0) jourChoisi = J[0];
    var T = L.filter(function (x) { return jour(x) === jourChoisi; });
    var nb = function (k) { return T.reduce(function (n, x) { return n + (x.reserve ? (k ? 0 : 1) : paris(x).filter(function (p) { return !k || genre(p) === k; }).length); }, 0); };
    var V = symbole ? T.filter(function (x) { return !x.reserve; }).map(function (x) { return Object.assign({}, x, { paris: paris(x).filter(function (p) { return genre(p) === symbole; }) }); }).filter(function (x) { return x.paris.length; }) : T;
    return "<h1>" + (jourChoisi === auj ? "Les pronostics du jour" : "Les pronostics de " + (nomJour(jourChoisi) === "Demain" ? "demain" : date(jourChoisi, { weekday: "long" }))) + '</h1><p class="chapo">Tous les pronostics de nos meilleurs moteurs, par heure.</p>' +
      (J.length > 1 || J[0] !== auj ? '<div class="jours">' + J.map(function (j) { return '<button type="button" data-jour="' + j + '" aria-pressed="' + (j === jourChoisi) + '">' + e(nomJour(j)) + " (" + L.filter(function (x) { return jour(x) === j; }).reduce(function (n, x) { return n + (x.reserve ? 1 : paris(x).length); }, 0) + ")</button>"; }).join("") + "</div>" : "") +
      '<div class="symboles" role="group" aria-label="Trier par symbole">' + SYMBOLES.map(function (k) { return '<button type="button" data-symbole="' + k[0] + '" aria-pressed="' + (k[0] === symbole) + '"><b>' + signe(k[0]) + nb(k[0]) + "</b><span>" + k[1] + "</span></button>"; }).join("") + "</div>" +
      '<p class="legende">' + { "": "★ les meilleurs de chaque type de pari, 10 au plus. Point vert : aussi bons, à partir du 11e. Point orange : faible chez une des deux équipes.", etoile: "Les meilleurs de chaque type de pari, 10 au plus par jour.", vert: "Même règle que le Top 10, à partir du 11e.", prudence: "Passé moins d'une fois sur deux chez une des deux équipes." }[symbole] + "</p>" + classement() +
      '<div class="plaques">' + (V.length ? V.map(carte).join("") : '<p class="vide">Aucun pronostic de ce type ce jour-là.</p>') + "</div>" + PIED;
  }
  function classement() {      // vrais résultats de chaque marché chez son meilleur moteur (Patrick, 01/01/2027)
    var C = P.classement || []; if (!C.length) return "";
    return '<details class="boite rangs"><summary>Classement de nos pronostics</summary><p class="note">Vrais paris, enregistrés avant chaque match et terminés. Un bon passé ne promet pas la suite.</p>' +
      '<table><thead><tr><th scope="col">Rang</th><th scope="col">Pari et moteur</th><th scope="col">Réussite</th></tr></thead><tbody>' + C.map(function (l) {
        return "<tr><td>" + l.rang + "</td><td><b>" + e(l.pari) + "</b><span>" + e(l.moteur) + (l.cote_moyenne ? ", cote moyenne " + fr(l.cote_moyenne, 2) : "") + "</span></td><td><b>" +
          (l.paris ? Math.round(100 * l.gagnes / l.paris) + " %</b><span>" + l.gagnes + " sur " + l.paris : "—</b><span>pas encore de résultat") + "</span></td></tr>";
      }).join("") + "</tbody></table></details>";
  }
  /* ───── moteurs : les pages d'origine, au choix ───── */
  var MOTEURS = [
    ["classement_moteurs.html", "Classement des moteurs", "Les vrais résultats de chaque moteur, du meilleur au moins bon."],
    ["pronostics_verif.html", "Analyse Verdict", "Chaque pari vérifié sur les résultats réels des deux équipes."],
    ["pronostics_elites.html", "Élites", "Les matchs les plus sûrs, marché par marché."],
    ["pronostics_sigma.html", "Sigma", "Des règles testées sur plusieurs saisons."],
    ["pronostics_pat.html", "Pat sélection", "Les matchs passés au même profil."],
    ["pronostics_trident.html", "Trident", "Trois repères croisés, un pari par match."],
    ["pronostics_moteurs.html", "Pronostics des moteurs", "La source la plus sûre de chaque marché."],
    ["pronostics_scenarios.html", "Scénarios", "Les profils de match qui amènent un pari."],
    ["pronostics_ecart.html", "Écart de force", "Les buts marqués moins les buts encaissés."],
    ["pronostics_opportunites.html", "Opportunités", "Des scénarios étudiés sur 20 saisons."],
    ["pronostics_gemini.html", "Gemini pronostics", "Des paris vérifiés par une recherche sur Internet."],
    ["selector.html", "Selector", "Le classement des pronostics du jour."],
    ["pronostics_europe.html", "Europe", "Les coupes d'Europe."],
    ["pronostics_selections.html", "Équipe nationale", "Les qualifications de la Coupe du monde."],
    ["corners_cartons.html", "Corners et cartons", "Les marchés de corners et de cartons."],
    ["tickets.html", "Tickets", "Les tickets du jour, prêts à recopier."],
    ["accueil.html", "Ticket Accord", "L'ancien accueil et son ticket du jour."],
    ["journal.html", "Journal", "Les paris suivis et leurs résultats."]
  ];
  function moteurs() {                                         // compte obligatoire (Patrick, 30/12/2026) ; le serveur le vérifie pour chaque fichier
    var ok = compte && (!P || P.acces !== "abonnes" || compte.abonne);
    return '<h1>Moteurs</h1><p class="chapo">Choisissez un moteur pour voir tous ses pronostics.</p>' +
      (ok ? "" : '<section class="boite"><h2>' + (compte ? "Réservé aux abonnés" : "Un compte est nécessaire") + "</h2><p>" + (compte ? "Votre abonnement ouvre tous les moteurs." : "Créez votre compte ou connectez-vous pour ouvrir les moteurs.") + '</p><button type="button" class="bouton" data-vers-moteurs>' + (compte ? "Voir l'abonnement" : "Créer un compte ou se connecter") + "</button></section>") +
      MOTEURS.map(function (m) {
        var dedans = "<div><b>" + m[1] + "</b><span>" + m[2] + '</span></div><i aria-hidden="true"></i>';
        return ok ? '<a class="ligne moteur" href="/atelier/' + m[0] + '">' + dedans + "</a>" : '<button type="button" class="ligne moteur" data-vers-moteurs>' + dedans + "</button>";
      }).join("") + PIED;
  }
  function calendrier() {
    if (!P) return "<h1>Calendrier</h1><p class=\"vide\">Le calendrier ne se charge pas.</p>";
    var L = P.paris.filter(avenir).sort(function (a, b) { return a.ko < b.ko ? -1 : 1; });
    return "<h1>Calendrier</h1><p class=\"chapo\">Les matchs à venir qui ont un pronostic, par heure.</p>" + (L.length ? jours(L).map(function (j) {
      return "<h2>" + e(nomJour(j)) + "</h2>" + L.filter(function (x) { return jour(x) === j; }).map(function (x) {
        return '<button type="button" class="ligne" data-match="' + e(x.id) + '" data-du="' + j + '"><time>' + heure(x.ko) + "</time><div><b>" + e(x.domicile) + " – " + e(x.exterieur) + "</b><span>" + (x.reserve ? "Réservé aux abonnés" : paris(x).map(function (p) { return marque(p) + e(p.pari) + (paris(x).length > 1 ? ", cote " + fr(p.cote, 2) : ""); }).join("<br>")) + "</span></div>" + (x.reserve || paris(x).length > 1 ? "" : "<strong>" + fr(paris(x)[0].cote, 2) + "</strong>") + "</button>";
      }).join("");
    }).join("") : '<p class="vide">Aucun match à venir pour le moment.</p>');
  }
  function bilan(b, titre, phrase) {
    return "<h2>" + titre + '</h2><div class="bilan"><b>' + b.gagnes + " sur " + b.paris + "</b><p>pari" + s(b.paris) + " gagné" + s(b.gagnes) + ", du " + date(b.du, { day: "numeric", month: "long" }) + " au " + date(b.au, { day: "numeric", month: "long", year: "numeric" }) + ".</p>" + (phrase ? '<p class="note">' + phrase + "</p>" : "") +
      "<details><summary>Détail du bilan</summary><p>Réussite : " + fr(100 * b.gagnes / b.paris, 1) + " %. Cote moyenne : " + fr(b.cote_moyenne, 2) + ".</p><p>Avec la même mise sur chaque pari : " + (b.solde_pour_100 > 0 ? "+" : "") + fr(b.solde_pour_100, 1) + " pour 100 misés.</p></details></div>";
  }
  function resultats() {
    if (R === null) { lire("donnees/resultats.json").then(function (d) { R = d; }, function () { R = false; }).then(function () { if (page() === "resultats") rendre(); }); return "<h1>Résultats</h1><p class=\"vide\">Chargement…</p>"; }
    if (!R) return "<h1>Résultats</h1><p class=\"vide\">Les résultats ne se chargent pas.</p><button type=\"button\" class=\"bouton\" data-recharger>Réessayer</button>";
    var A = R.autres || { bilan: { paris: 0 }, paris: [] }, L = R.depuis.paris.concat(A.paris).sort(function (a, b) { return a.ko < b.ko ? 1 : -1; }).concat(R.avant.paris), T = L.slice(0, visibles);
    return "<h1>Résultats</h1><p class=\"chapo\">Tous les paris terminés, gagnés et perdus.</p>" +
      (R.depuis.bilan.paris ? bilan(R.depuis.bilan, "Depuis l'ouverture", "") : "<h2>Depuis l'ouverture</h2><p>Les premiers résultats arrivent après les prochains matchs.</p>") +
      (A.bilan.paris ? bilan(A.bilan, "Plus de pronostics", "L'ancienne seconde liste, arrêtée le 1er janvier 2027.") : "") +
      (R.avant.bilan.paris ? bilan(R.avant.bilan, "Avant l'ouverture", "Paris enregistrés avant chaque match par nos moteurs, puis réunis avec la règle d'aujourd'hui. Ils n'avaient pas été publiés ensemble.") : "") +
      jours(T).reverse().map(function (j) {
        return "<h2>" + e(nomJour(j)) + "</h2>" + T.filter(function (x) { return jour(x) === j; }).map(function (x) {
          return '<div class="ligne"><time>' + x.score[0] + " – " + x.score[1] + "</time><div><b>" + e(x.domicile) + " – " + e(x.exterieur) + "</b><span>" + e(x.pari) + ", cote " + fr(x.cote, 2) + '</span></div><strong class="' + (x.gagne ? "g\">Gagné" : "p\">Perdu") + "</strong></div>";
        }).join("");
      }).join("") + (L.length > visibles ? '<button type="button" class="bouton second" data-plus>Voir plus de résultats</button>' : "");
  }

  /* ───── compte ───── */
  function champ(nom, titre, type, auto, plus) { return "<label>" + titre + '<input name="' + nom + '" type="' + type + '" autocomplete="' + auto + '" required ' + (plus || "") + "></label>"; }
  function formulaire(route, champs, bouton, bon) { return '<form data-route="' + route + '" data-bon="' + (bon || "") + '">' + champs + '<p class="message" role="status"></p><button class="bouton">' + bouton + "</button></form>"; }
  var TEL = champ("telephone", "Numéro de téléphone", "tel", "username", 'inputmode="tel" placeholder="6 99 12 34 56"');
  function offres() {
    if (!O || O.acces === "ouvert") return '<section class="boite"><h2>Accès</h2><p>Tous les pronostics sont ouverts à tous en ce moment.</p></section>';
    var liste = O.offres.map(function (o) { return '<div class="offre"><b>' + e(o.nom) + "</b><span>" + Number(o.prix_fcfa).toLocaleString("fr-FR") + " FCFA</span></div>"; }).join("");
    if (!O.offres.length || !O.paiements.length) return '<section class="boite"><h2>Abonnement</h2><p>Les abonnements ouvrent bientôt.</p></section>';
    if (!compte) return '<section class="boite"><h2>Abonnement</h2>' + liste + "<p>Créez votre compte pour vous abonner.</p></section>";
    if (compte.demande) return '<section class="boite"><h2>Paiement en vérification</h2><p>' + e(compte.demande.offre) + ", référence " + e(compte.demande.reference) + ". Votre accès s'ouvre dès que le paiement est confirmé.</p>" + (O.contact ? "<p>Une question ? " + e(O.contact) + "</p>" : "") + "</section>";
    return '<section class="boite"><h2>' + (compte.abonne ? "Prolonger" : "S'abonner") + "</h2>" + liste + "<h2>1. Payez</h2>" + O.paiements.map(function (p) { return "<p><b>" + e(p.moyen) + "</b><br>" + e(p.numero) + " (" + e(p.nom) + ")</p>"; }).join("") + "<h2>2. Envoyez la référence</h2>" +
      formulaire("/demande", '<label>Offre<select name="offre">' + O.offres.map(function (o) { return "<option>" + e(o.nom) + "</option>"; }).join("") + '</select></label><label>Moyen de paiement<select name="moyen">' + O.paiements.map(function (p) { return "<option>" + e(p.moyen) + "</option>"; }).join("") + "</select></label>" + champ("reference", "Référence reçue par SMS", "text", "off", 'maxlength="60"'), "Envoyer") + "</section>";
  }
  function moncompte() {
    if (!service) return '<h1>Mon compte</h1><p class="chapo">Les comptes se trouvent sur le site principal.</p><a class="bouton" href="https://archetype-foot.netlify.app/#compte">Ouvrir le site principal</a>';
    if (!compte) return "<h1>Mon compte</h1>" + offres() + '<section class="boite"><h2>Se connecter</h2>' + formulaire("/connexion", TEL + champ("mot_de_passe", "Mot de passe", "password", "current-password"), "Se connecter") + "<p class=\"note\">Mot de passe oublié ? " + (O && O.contact ? "Écrivez à " + e(O.contact) + "." : "Contactez l'administrateur du site.") + '</p></section><section class="boite"><h2>Créer un compte</h2>' + formulaire("/inscription", TEL + champ("mot_de_passe", "Mot de passe, 8 caractères au moins", "password", "new-password", 'minlength="8"'), "Créer mon compte") +
      '<p class="note">Nous gardons seulement votre numéro, votre mot de passe sous forme illisible et votre abonnement. Vous pouvez supprimer votre compte à tout moment.</p></section>';
    return "<h1>Mon compte</h1>" + '<section class="boite"><h2>' + e(compte.telephone) + "</h2><p>" + (compte.abonne ? "Abonné jusqu'au " + new Date(compte.abonne_jusqu_au).toLocaleDateString("fr-FR", { day: "numeric", month: "long", year: "numeric", timeZone: HEURE }) + "." : "Pas d'abonnement en cours.") + "</p>" + (compte.provisoire ? "<p><b>Votre mot de passe est provisoire. Changez-le ci-dessous.</b></p>" : "") + '<button type="button" class="lien" data-sortir>Se déconnecter</button></section>' + offres() +
      '<section class="boite"><details' + (compte.provisoire ? " open" : "") + "><summary>Changer mon mot de passe</summary>" + formulaire("/mot-de-passe", champ("ancien", "Mot de passe actuel", "password", "current-password") + champ("nouveau", "Nouveau mot de passe", "password", "new-password", 'minlength="8"'), "Changer", "Mot de passe changé.") + "</details><details><summary>Supprimer mon compte</summary><p>Votre numéro et votre abonnement sont effacés tout de suite, sans retour possible.</p>" + formulaire("/suppression", champ("mot_de_passe", "Mot de passe", "password", "current-password"), "Supprimer définitivement") + "</details></section>";
  }

  /* ───── navigation ───── */
  var PAGES = { pronostics: pronostics, calendrier: calendrier, moteurs: moteurs, resultats: resultats, compte: moncompte };
  function page() { var h = location.hash.slice(1); return PAGES[h] ? h : "pronostics"; }
  function rendre() {
    vue.innerHTML = PAGES[page()]();
    document.querySelectorAll("#nav a").forEach(function (a) { if (a.hash === "#" + page()) a.setAttribute("aria-current", "page"); else a.removeAttribute("aria-current"); });
    if (ouvrir && page() === "pronostics") { var c = document.getElementById("m-" + ouvrir); ouvrir = null; if (c) c.scrollIntoView({ block: "center" }); }
  }
  addEventListener("hashchange", function () { if (!PAGES[location.hash.slice(1)] && location.hash) return; rendre(); if (page() !== "pronostics" || !location.hash) scrollTo(0, 0); });
  vue.addEventListener("click", function (v) {
    var b = v.target.closest("button"), c = v.target.closest("[data-carte]");
    if (b && b.classList.contains("om-onglet")) return AF_EQUIPES.changerOnglet(b);
    if (c && !b) {
      if (v.target.closest("a") || String(getSelection()).length) return;
      return basculer(c);
    }
    if (!b) return;
    if ("symbole" in b.dataset) { symbole = b.dataset.symbole; rendre(); document.querySelector('[data-symbole="' + symbole + '"]').focus({ preventScroll: true }); }
    else if (b.dataset.jour) { jourChoisi = b.dataset.jour; rendre(); scrollTo(0, 0); }
    else if (b.dataset.match) { jourChoisi = b.dataset.du; symbole = ""; ouvrir = b.dataset.match; location.hash = "#pronostics"; }
    else if ("versMoteurs" in b.dataset) { retour = !compte; location.hash = "#compte"; }
    else if ("plus" in b.dataset) { visibles += 60; rendre(); }
    else if ("recharger" in b.dataset) { R = null; charger().then(rendre); }
    else if ("sortir" in b.dataset) { b.disabled = true; api("/deconnexion", {}).then(charger, function () {}).then(function () { rendre(); }); }
  });
  vue.addEventListener("keydown", function (v) { if ((v.key === "Enter" || v.key === " ") && "carte" in v.target.dataset) { v.preventDefault(); basculer(v.target); } });
  vue.addEventListener("submit", function (v) {
    var f = v.target; v.preventDefault(); if (!f.dataset.route) return;
    var m = f.querySelector(".message"), b = f.querySelector("button"); m.textContent = ""; m.className = "message"; b.disabled = true;
    api(f.dataset.route, Object.fromEntries(new FormData(f))).then(function (d) {
      if (f.dataset.bon) { compte = d.compte; f.reset(); m.className = "message bon"; m.textContent = f.dataset.bon; b.disabled = false; return; }
      return charger().then(function () {
        if (retour && compte && !compte.provisoire) { retour = false; location.hash = "#moteurs"; return; }      // venu des moteurs : il y retourne
        rendre(); scrollTo(0, 0);
      });
    }).catch(function (x) { m.textContent = x.message; b.disabled = false; });
  });
  var theme = document.getElementById("theme"), garde = null; try { garde = localStorage.getItem("archetype_theme_nuit"); } catch (_) { /* stockage indisponible */ }
  function nuit(oui) { racine.classList.toggle("nuit", oui); theme.textContent = oui ? "☀" : "☾"; theme.setAttribute("aria-label", oui ? "Passer en mode jour" : "Passer en mode nuit"); }
  nuit(garde === "1");
  theme.addEventListener("click", function () { var o = !racine.classList.contains("nuit"); nuit(o); try { localStorage.setItem("archetype_theme_nuit", o ? "1" : "0"); } catch (_) { /* ignoré */ } });
  document.addEventListener("visibilitychange", function () { if (!document.hidden && page() !== "compte") charger().then(rendre); });
  charger().then(rendre);
})();
