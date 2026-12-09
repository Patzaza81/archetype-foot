/* af-selector.js — page ARCHETYPE Selector (selector.html). Affichage seul : aucune décision n'est prise ici.
   Lit data/selector/ (écrit par le workflow « ARCHETYPE Selector ») :
   - classements/AAAA-MM-JJ.json : dernier classement gelé de chaque jour (matchs pas encore commencés au moment du gel) ;
   - bilan.json : pour chaque match, le dernier pronostic gelé AVANT son coup d'envoi, réglé avec le score réel ;
   - modele.json : réussite visée, plancher et test historique (affichés dans « Comment le Selector choisit »).
   Les jours sont ceux de Douala (comme le gel). Les heures sont affichées à l'heure du visiteur. */
(function () {
  "use strict";
  var DOSSIER = "data/selector/";
  var CLE_THEME = "archetype_theme_nuit";
  var DUREE_MATCH_MS = 135 * 60 * 1000;     // au-delà : « score en attente »
  var etat = { jours: [], jour: null, tri: "surs", bilan: null, modele: null, fichiers: {} };

  // ------------------------------------------------------------------ outils
  function esc(t) {
    return String(t == null ? "" : t).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; });
  }
  function pct(x, dec) { return (x * 100).toFixed(dec || 0).replace(".", ",") + " %"; }
  function cote(x) { return Number(x).toFixed(2).replace(".", ","); }
  function jourDouala(d) { return new Intl.DateTimeFormat("en-CA", { timeZone: "Africa/Douala", year: "numeric", month: "2-digit", day: "2-digit" }).format(d); }
  function dateDuJour(j) { return new Date(j + "T12:00:00Z"); }
  function nomJour(j, forme) {
    var d = dateDuJour(j), auj = jourDouala(new Date()), dem = jourDouala(new Date(Date.now() + 864e5)), hier = jourDouala(new Date(Date.now() - 864e5));
    if (forme === "court") return d.toLocaleDateString("fr-FR", { weekday: "short", timeZone: "UTC" }).replace(".", "");
    var rel = j === auj ? "aujourd'hui" : j === dem ? "demain" : j === hier ? "hier" : "";
    var long = d.toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "long", timeZone: "UTC" });
    return rel ? rel + ", " + long : long;
  }
  function heure(iso) { var d = new Date(iso); return isNaN(d) ? "" : d.toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit" }); }
  function charger(url) {
    return fetch(url + "?t=" + Date.now(), { cache: "no-store" }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); });
  }

  // ------------------------------------------------------------------ marchés en mots simples (mêmes tournures que le reste du site)
  function buts(n) { return n + " but" + (n > 1 ? "s" : ""); }
  function total(sens, ligne) {
    var n = Math.floor(ligne) + 1;
    if (sens === "plus") return "Au moins " + buts(n) + " dans le match";
    return n - 1 === 0 ? "Aucun but dans le match" : buts(n - 1) + " au maximum dans le match";
  }
  function equipe(nom, sens, ligne) {
    var n = Math.floor(ligne) + 1;
    if (sens === "plus") return nom + " marque au moins " + buts(n);
    return n - 1 === 0 ? nom + " ne marque pas" : nom + " marque " + buts(n - 1) + " au maximum";
  }
  function marge(nom, k) {          // l'équipe finit avec au moins k buts d'écart en sa faveur
    if (k >= 1) return nom + " gagne" + (k > 1 ? " par " + buts(k) + " d'écart ou plus" : "");
    return k === 0 ? nom + " ne perd pas" : nom + " ne perd pas par " + buts(1 - k) + " d'écart ou plus";
  }
  function libelle(m, dom, ext) {
    if (!m) return "";
    if (m.indexOf("&") > 0) {
      var p = m.split("&");
      return libelle(p[0], dom, ext) + " et " + libelle(p[1], dom, ext).replace(/^Au moins/, "au moins").replace(/^Aucun/, "aucun").replace(/^Les deux/, "les deux");
    }
    var simples = {
      "1": dom + " gagne", "2": ext + " gagne", "N": "Match nul", "1N": dom + " ou nul", "N2": ext + " ou nul", "12": "Pas de match nul",
      "btts_oui": "Les deux équipes marquent", "btts_non": "Au moins une équipe ne marque pas",
      "cage_dom_oui": ext + " ne marque pas", "cage_dom_non": ext + " marque", "cage_ext_oui": dom + " ne marque pas", "cage_ext_non": dom + " marque"
    };
    if (simples[m]) return simples[m];
    var r = /^(total|dom|ext)_(plus|moins)_(\d+(?:\.\d+)?)$/.exec(m);
    if (r) return r[1] === "total" ? total(r[2], +r[3]) : equipe(r[1] === "dom" ? dom : ext, r[2], +r[3]);
    // handicaps : la ligne s'applique toujours au score du domicile (marches.py : domicile h + x > a, extérieur h + x < a)
    r = /^handicap_(-?\d+\.5)\|(domicile|exterieur)$/.exec(m);
    if (r) return r[2] === "domicile" ? marge(dom, Math.floor(-r[1]) + 1) : marge(ext, Math.floor(+r[1]) + 1);
    r = /^handicap_3issues_(-?\d+)\|(1|2)$/.exec(m);
    if (r) return r[2] === "1" ? marge(dom, 1 - r[1]) : marge(ext, +r[1] + 1);
    return m.replace(/_/g, " ");
  }

  // ------------------------------------------------------------------ nom du pari tel que BetPawa le présente (marché sur lequel la cote a été relevée)
  // Clé BetPawa du relevé (cote_betpawa.marche : « over_under_3.5|moins », « double_chance|1N »…) ; à défaut, le nom canonique du sélecteur.
  function ligneBP(x) { x = +x; return (x > 0 ? "+" : "") + String(x); }
  var DC = { "1N": "1X", "N2": "X2", "12": "12" };
  function nomBetpawa(cle, canon, dom, ext) {
    var r, k = cle || "";
    if ((r = /^1x2\|(1|N|X|2)$/.exec(k))) return "1X2 : " + (r[1] === "N" ? "X" : r[1]);
    if ((r = /^double_chance\|(1N|N2|12)$/.exec(k))) return "Double chance : " + DC[r[1]];
    if ((r = /^over_under_(\d+\.5)\|(plus|moins)$/.exec(k))) return "Total buts : " + (r[2] === "plus" ? "+" : "-") + r[1];
    if ((r = /^over_under_(domicile|exterieur)_(\d+\.5)\|(plus|moins)$/.exec(k))) return (r[1] === "domicile" ? dom : ext) + " marque " + (r[3] === "plus" ? "+" : "-") + r[2] + " buts";
    if ((r = /^cages_inviolees_(domicile|exterieur)\|(oui|non)$/i.exec(k))) return "Cage inviolée " + (r[1] === "domicile" ? dom : ext) + " : " + (r[2].toLowerCase() === "oui" ? "Oui" : "Non");
    if ((r = /^btts\|(oui|non)$/i.exec(k))) return "Les deux équipes marquent : " + (r[1].toLowerCase() === "oui" ? "Oui" : "Non");
    if ((r = /^handicap_(-?\d+\.5)\|(domicile|exterieur)$/.exec(k))) return "Handicap : " + (r[2] === "domicile" ? dom + " " + ligneBP(r[1]) : ext + " " + ligneBP(-r[1]));
    if ((r = /^(dc|1x2)_total_(\d+\.5)\|(1N|N2|12|1|N|2)\|(plus|moins)$/.exec(k)))
      return (r[1] === "dc" ? "Double chance : " + DC[r[3]] : "1X2 : " + (r[3] === "N" ? "X" : r[3])) + " & Total buts : " + (r[4] === "plus" ? "+" : "-") + r[2];
    if ((r = /^(dc|1x2)_btts\|(1N|N2|12|1|N|2)\|(oui|non)$/i.exec(k)))
      return (r[1] === "dc" ? "Double chance : " + DC[r[2]] : "1X2 : " + (r[2] === "N" ? "X" : r[2])) + " & Les deux équipes marquent : " + (r[3].toLowerCase() === "oui" ? "Oui" : "Non");
    if (cle) return k.replace(/_/g, " ").replace("|", " : ");
    return nomCanon(canon, dom, ext);
  }
  function nomCanon(m, dom, ext) {          // sans relevé BetPawa : même écriture, à partir du nom canonique
    if (!m) return "";
    if (m.indexOf("&") > 0) return m.split("&").map(function (x) { return nomCanon(x, dom, ext); }).join(" & ");
    var r;
    if ((r = /^(1|N|2)$/.exec(m))) return "1X2 : " + (m === "N" ? "X" : m);
    if (DC[m]) return "Double chance : " + DC[m];
    if ((r = /^total_(plus|moins)_(\d+\.5)$/.exec(m))) return "Total buts : " + (r[1] === "plus" ? "+" : "-") + r[2];
    if ((r = /^(dom|ext)_(plus|moins)_(\d+\.5)$/.exec(m))) return (r[1] === "dom" ? dom : ext) + " marque " + (r[2] === "plus" ? "+" : "-") + r[3] + " buts";
    if ((r = /^cage_(dom|ext)_(oui|non)$/.exec(m))) return "Cage inviolée " + (r[1] === "dom" ? dom : ext) + " : " + (r[2] === "oui" ? "Oui" : "Non");
    if ((r = /^btts_(oui|non)$/.exec(m))) return "Les deux équipes marquent : " + (r[1] === "oui" ? "Oui" : "Non");
    if ((r = /^handicap_(-?\d+\.5)\|(domicile|exterieur)$/.exec(m))) return "Handicap : " + (r[2] === "domicile" ? dom + " " + ligneBP(r[1]) : ext + " " + ligneBP(-r[1]));
    if ((r = /^handicap_3issues_(-?\d+)\|(1|2)$/.exec(m))) return "Handicap 3 issues " + ligneBP(r[1]) + " : " + r[2];
    return m.replace(/_/g, " ");
  }
  function marcheBP(l) { return (l.cote_betpawa && l.cote_betpawa.marche) || l.marche_betpawa || null; }

  // ------------------------------------------------------------------ données d'un jour : bilan (dernier gel avant chaque coup d'envoi) + dernier classement
  function lignesDuJour(j) {
    var parMatch = {}, ordre = [], f = etat.fichiers[j];
    ((f && f.classement) || []).forEach(function (l) { parMatch[l.match] = Object.assign({}, l); ordre.push(l.match); });
    ((etat.bilan && etat.bilan.pronostics) || []).forEach(function (b) {
      if (b.jour !== j) return;
      var l = parMatch[b.match];
      if (!l) { l = parMatch[b.match] = {}; ordre.push(b.match); }
      ["match", "domicile", "exterieur", "marche", "cote", "probabilite", "retenu", "score", "gagne", "gele_le"].forEach(function (k) { if (b[k] !== undefined) l[k] = b[k]; });
      ["competition", "coup_d_envoi_utc", "moteurs", "rang", "marche_betpawa"].forEach(function (k) { if (l[k] == null && b[k] != null) l[k] = b[k]; });
    });
    return ordre.map(function (m) { return parMatch[m]; });
  }
  function statut(l, maintenant) {
    if (l.gagne === true) return { cle: "gagne", texte: "Gagné", detail: l.score ? l.score.replace("-", " – ") : "" };
    if (l.gagne === false) return { cle: "perdu", texte: "Perdu", detail: l.score ? l.score.replace("-", " – ") : "" };
    var ko = new Date(l.coup_d_envoi_utc).getTime();
    if (isNaN(ko)) return { cle: "attente", texte: "À venir", detail: "" };
    if (maintenant < ko) {
      var min = Math.round((ko - maintenant) / 6e4), h = Math.floor(min / 60);
      return { cle: "avenir", texte: "À venir", detail: min < 60 ? "dans " + min + " min" : h < 24 ? "dans " + h + " h" + (min % 60 ? " " + String(min % 60).padStart(2, "0") : "") : "" };
    }
    if (maintenant < ko + DUREE_MATCH_MS) return { cle: "encours", texte: "En cours", detail: "" };
    return { cle: "attente", texte: "Score en attente", detail: "" };
  }
  function compte(lignes) {
    var c = { retenus: 0, gagnes: 0, perdus: 0, avenir: 0 };
    lignes.forEach(function (l) { if (!l.retenu) return; c.retenus++; if (l.gagne === true) c.gagnes++; else if (l.gagne === false) c.perdus++; else c.avenir++; });
    return c;
  }

  // ------------------------------------------------------------------ rendu
  function rendHero(lignes) {
    var c = compte(lignes), f = etat.fichiers[etat.jour], m = etat.modele || {};
    var el = document.getElementById("sx-chiffre");
    el.innerHTML = c.retenus
      ? '<span class="sx-chiffre-n">' + c.retenus + '</span><span class="sx-chiffre-l">pronostic' + (c.retenus > 1 ? "s" : "") + " retenu" + (c.retenus > 1 ? "s" : "") + "<br>" + esc(nomJour(etat.jour)) + "</span>"
      : '<span class="sx-chiffre-n">0</span><span class="sx-chiffre-l">pronostic retenu<br>' + esc(nomJour(etat.jour)) + "</span>";
    var puces = [];
    if (m.reference_reussite) puces.push("<li><b>" + pct(m.reference_reussite) + "</b> de réussite visée</li>");
    puces.push("<li>Cote <b>1,26</b> minimum</li>");
    puces.push("<li><b>1</b> pari par match</li>");
    if (f && f.gele_le) puces.push("<li>Gelé à <b>" + esc(heure(f.gele_le)) + "</b></li>");
    document.getElementById("sx-puces").innerHTML = puces.join("");
  }

  function rendJours() {
    var nav = document.getElementById("sx-jours"), auj = jourDouala(new Date());
    nav.innerHTML = etat.jours.map(function (j) {
      var c = compte(lignesDuJour(j)), d = dateDuJour(j), regles = c.gagnes + c.perdus;
      var sous = regles ? c.gagnes + "/" + regles + " ✓" : c.retenus ? c.retenus + " retenu" + (c.retenus > 1 ? "s" : "") : etat.fichiers[j] ? "aucun" : "—";
      return '<button type="button" class="sx-jour' + (j === auj ? " sx-jour-auj" : "") + '" data-jour="' + j + '" aria-pressed="' + (j === etat.jour) + '">' +
        '<span class="sx-jour-nom">' + esc(j === auj ? "Auj." : nomJour(j, "court")) + "</span>" +
        '<span class="sx-jour-num">' + d.getUTCDate() + "</span>" +
        '<span class="sx-jour-sous">' + esc(sous) + "</span></button>";
    }).join("");
    var actif = nav.querySelector('[aria-pressed="true"]');
    if (actif) nav.scrollLeft = actif.offsetLeft - (nav.clientWidth - actif.offsetWidth) / 2;   // horizontal seulement : la page ne bouge pas
  }

  function rendResume(lignes) {
    var c = compte(lignes), el = document.getElementById("sx-resume");
    if (!c.retenus) { el.hidden = true; return; }
    el.hidden = false;
    var regles = c.gagnes + c.perdus, seg = function (n, cls, nom) {
      return n ? '<span class="sx-seg ' + cls + '" style="flex:' + n + '" title="' + nom + " : " + n + '"></span>' : "";
    };
    el.innerHTML = '<div class="sx-resume">' +
      '<div class="sx-resume-texte">' + (regles
        ? "<p><b>" + c.gagnes + " gagné" + (c.gagnes > 1 ? "s" : "") + "</b> sur " + regles + " réglé" + (regles > 1 ? "s" : "") + ' <span class="sx-doux">· ' + pct(c.gagnes / regles) + "</span></p>"
        : "<p><b>" + c.retenus + " pronostic" + (c.retenus > 1 ? "s" : "") + "</b> en attente du coup de sifflet final</p>") + "</div>" +
      '<div class="sx-barre" role="img" aria-label="' + c.gagnes + " gagnés, " + c.perdus + " perdus, " + c.avenir + ' à venir">' +
      seg(c.gagnes, "sx-seg-g", "Gagnés") + seg(c.perdus, "sx-seg-p", "Perdus") + seg(c.avenir, "sx-seg-a", "À venir") + "</div>" +
      '<ul class="sx-legende"><li><i class="sx-pt sx-seg-g"></i>Gagnés <b>' + c.gagnes + '</b></li><li><i class="sx-pt sx-seg-p"></i>Perdus <b>' + c.perdus +
      '</b></li><li><i class="sx-pt sx-seg-a"></i>À venir <b>' + c.avenir + "</b></li></ul></div>";
  }

  function carte(l, i, maintenant) {
    var s = statut(l, maintenant), d = window.drapeauCompetition ? window.drapeauCompetition(l.competition || "") : { symbole: "" };
    var moteurs = (l.moteurs || "").split("+").filter(Boolean), p = l.probabilite, m = etat.modele || {};
    var seuil = (etat.fichiers[etat.jour] && etat.fichiers[etat.jour].seuil) || m.seuil || 0.714;
    return '<article class="sx-carte sx-' + s.cle + '">' +
      '<header class="sx-carte-tete"><span class="sx-rang" aria-label="Rang ' + (i + 1) + '">' + (i + 1) + "</span>" +
      '<span class="sx-compet">' + (d.symbole ? '<span class="sx-drapeau" aria-hidden="true">' + d.symbole + "</span>" : "") + esc(l.competition || "") + "</span>" +
      '<span class="sx-statut sx-statut-' + s.cle + '">' + (s.cle === "gagne" ? "✓ " : s.cle === "perdu" ? "✗ " : s.cle === "encours" ? '<i class="sx-direct"></i>' : "") + esc(s.texte) + "</span></header>" +
      '<div class="sx-affiche"><div class="sx-equipes"><b>' + esc(l.domicile) + '</b><span class="sx-contre">–</span><b>' + esc(l.exterieur) + "</b></div>" +
      '<div class="sx-heure">' + (s.cle === "gagne" || s.cle === "perdu" ? '<b class="sx-score">' + esc(s.detail) + "</b>" : "<b>" + esc(heure(l.coup_d_envoi_utc)) + "</b>" + (s.detail ? "<small>" + esc(s.detail) + "</small>" : "")) + "</div></div>" +
      '<div class="sx-pari"><span class="sx-pari-texte">' + esc(nomBetpawa(marcheBP(l), l.marche, l.domicile, l.exterieur)) +
        '<small>' + esc(libelle(l.marche, l.domicile, l.exterieur)) + '</small></span><span class="sx-cote"><small>Cote</small>' + cote(l.cote) + "</span></div>" +
      (p != null ? '<div class="sx-chance"><div class="sx-chance-l"><span>Chance estimée</span><b>' + pct(p) + '</b></div><div class="sx-jauge" role="img" aria-label="Chance estimée ' + pct(p) + ", seuil d'entrée " + pct(seuil, 1) + '"><i style="width:' + (p * 100).toFixed(1) + '%"></i><span class="sx-repere" style="left:' + (seuil * 100).toFixed(1) + '%" title="Seuil d\'entrée ' + pct(seuil, 1) + '"></span></div></div>' : "") +
      (moteurs.length ? '<footer class="sx-moteurs"><span class="sx-doux">' + (moteurs.length > 1 ? moteurs.length + " moteurs d'accord" : "Proposé par") + "</span>" +
        moteurs.map(function (x) { return '<span class="sx-moteur">' + esc(x) + "</span>"; }).join("") + "</footer>" : "") +
      historique(l) + "</article>";
  }

  // Derniers matchs des deux équipes (À domicile / À l'extérieur / H2H) : module commun à tous les moteurs (af-derniers-onglets.js).
  function historique(l) {
    var h = window.AFDerniers ? window.AFDerniers.bloc({ match_id: l.match, domicile: l.domicile, exterieur: l.exterieur }) : "";
    return h ? '<details class="sx-histo"><summary>Derniers matchs des équipes<small>À domicile · À l\'extérieur · H2H</small></summary>' + h + "</details>" : "";
  }

  function rendListe(lignes) {
    var maintenant = Date.now(), ret = lignes.filter(function (l) { return l.retenu; }), autres = lignes.filter(function (l) { return !l.retenu; });
    ret.sort(function (a, b) { return (b.probabilite || 0) - (a.probabilite || 0); });
    var rangs = new Map(ret.map(function (l, i) { return [l.match, i]; }));
    if (etat.tri === "heure") ret.sort(function (a, b) { return String(a.coup_d_envoi_utc).localeCompare(String(b.coup_d_envoi_utc)); });
    var liste = document.getElementById("sx-liste");
    if (!etat.fichiers[etat.jour] && !lignes.length) {
      liste.innerHTML = '<div class="sx-vide"><p class="sx-vide-t">Pas encore de sélection pour ce jour</p><p>Elle est publiée chaque matin, après l\'analyse de tous les moteurs.</p></div>';
    } else if (!ret.length) {
      liste.innerHTML = '<div class="sx-vide"><p class="sx-vide-t">Aucun pronostic retenu</p><p>Aucun pari de ce jour n\'atteint le niveau de sûreté exigé. Mieux vaut ne rien proposer que proposer moins sûr.</p></div>';
    } else {
      liste.innerHTML = ret.map(function (l) { return carte(l, rangs.get(l.match), maintenant); }).join("");
    }
    var det = document.getElementById("sx-autres");
    det.hidden = !autres.length;
    document.getElementById("sx-autres-titre").textContent = autres.length + " autre" + (autres.length > 1 ? "s" : "") + " match" + (autres.length > 1 ? "s" : "") + " analysé" + (autres.length > 1 ? "s" : "");
    autres.sort(function (a, b) { return (b.probabilite || 0) - (a.probabilite || 0); });
    document.getElementById("sx-autres-liste").innerHTML = autres.map(function (l) {
      var s = statut(l, maintenant);
      return '<div class="sx-autre"><div class="sx-autre-m"><b>' + esc(l.domicile) + " – " + esc(l.exterieur) + "</b><span>" + esc(nomBetpawa(marcheBP(l), l.marche, l.domicile, l.exterieur)) +
        " · cote " + cote(l.cote) + "</span>" + (l.motif ? '<small>' + esc(l.motif.replace(/ : affiché, jamais retenu$/, "")) + "</small>" : "") + "</div>" +
        '<div class="sx-autre-p">' + (s.cle === "gagne" || s.cle === "perdu" ? '<span class="sx-statut sx-statut-' + s.cle + '">' + esc(s.texte) + "</span>" : "") +
        (l.probabilite != null ? "<b>" + pct(l.probabilite) + "</b>" : '<b class="sx-doux">—</b>') + "</div></div>";
    }).join("");
  }

  function rendBilan() {
    var el = document.getElementById("sx-bilan"), b = etat.bilan, m = etat.modele || {};
    var r = b && b.retenus, regles = (r && r.regles) || 0;
    var histo = m.historique_seuil ? '<p class="sx-reference">Référence : sur 12 saisons passées (test chronologique, sans les connaître à l\'avance), la règle du Selector a retenu <b>' +
      m.historique_seuil.retenus.toLocaleString("fr-FR") + "</b> pronostics, avec <b>" + pct(m.historique_seuil.reussite, 1) + "</b> de réussite." + (regles ? " Les résultats ci-dessus, eux, sont réels." : "") + "</p>" : "";
    if (!regles) {
      var jours = b ? Object.keys(b.par_jour || {}).sort() : [];
      el.innerHTML = '<div class="sx-vide sx-vide-doux"><p class="sx-vide-t">Premier bilan après les matchs' + (jours.length ? " du " + esc(dateDuJour(jours[0]).toLocaleDateString("fr-FR", { day: "numeric", month: "long", timeZone: "UTC" })) : "") +
        "</p><p>Le Selector vient d'être lancé : sa réussite réelle s'affichera ici, match après match.</p></div>" + histo;
      return;
    }
    var jours = Object.keys(b.par_jour).sort().filter(function (j) { return b.par_jour[j].retenus.regles; }).slice(-14).reverse();
    var lignes = jours.map(function (j) {
      var x = b.par_jour[j].retenus, k = x.gagnes, n = x.regles;
      return '<li><span class="sx-ml-nom">' + esc(dateDuJour(j).toLocaleDateString("fr-FR", { weekday: "short", day: "numeric", month: "short", timeZone: "UTC" })) + "</span>" +
        '<span class="sx-barre sx-barre-fine" role="img" aria-label="' + k + " gagnés sur " + n + '">' + (k ? '<span class="sx-seg sx-seg-g" style="flex:' + k + '" title="Gagnés : ' + k + '"></span>' : "") +
        (n - k ? '<span class="sx-seg sx-seg-p" style="flex:' + (n - k) + '" title="Perdus : ' + (n - k) + '"></span>' : "") + "</span>" +
        '<span class="sx-ml-val"><b>' + k + "</b>/" + n + "</span></li>";
    }).join("");
    el.innerHTML = '<div class="sx-tuiles">' +
      '<div class="sx-tuile"><b>' + pct(r.reussite) + '</b><span>de réussite réelle</span></div>' +
      '<div class="sx-tuile"><b>' + r.gagnes + '</b><span>gagnés sur ' + regles + " réglés</span></div>" +
      '<div class="sx-tuile"><b>' + cote(r.cote_moyenne) + "</b><span>cote moyenne</span></div></div>" +
      '<h3 class="sx-h3">Jour par jour</h3><ul class="sx-meters">' + lignes + "</ul>" +
      '<ul class="sx-legende"><li><i class="sx-pt sx-seg-g"></i>Gagnés</li><li><i class="sx-pt sx-seg-p"></i>Perdus</li></ul>' + histo;
  }

  function rendMethode() {
    var m = etat.modele; if (!m) return;
    if (m.historique_seuil) document.getElementById("sx-histo-n").textContent = m.historique_seuil.pronostics.toLocaleString("fr-FR");
    if (m.reference_reussite) document.getElementById("sx-cible").textContent = pct(m.reference_reussite);
    if (m.seuil) document.querySelectorAll(".sx-seuil").forEach(function (e) { e.textContent = pct(m.seuil, 1); });
    if (m.plancher) document.getElementById("sx-plancher").textContent = pct(m.plancher);
  }

  function rendGel() {
    var f = etat.fichiers[etat.jour], el = document.getElementById("sx-gel");
    el.textContent = f && f.gele_le
      ? "Sélection du " + dateDuJour(etat.jour).toLocaleDateString("fr-FR", { day: "numeric", month: "long", timeZone: "UTC" }) + " gelée le " +
        new Date(f.gele_le).toLocaleDateString("fr-FR") + " à " + heure(f.gele_le) + " · modèle " + String(f.modele_sha256 || "").slice(0, 12)
      : "";
  }

  function rendTout() {
    var lignes = lignesDuJour(etat.jour);
    rendHero(lignes); rendJours(); rendResume(lignes); rendListe(lignes); rendGel();
  }

  function choisirJour(j) {
    etat.jour = j;
    if (etat.fichiers[j] !== undefined) { rendTout(); return Promise.resolve(); }
    return charger(DOSSIER + "classements/" + j + ".json").then(function (f) { etat.fichiers[j] = f; }, function () { etat.fichiers[j] = null; }).then(rendTout);
  }

  // ------------------------------------------------------------------ thème nuit (même clé que le reste du site)
  function theme() {
    var b = document.getElementById("ax-bouton-theme"); if (!b) return;
    var applique = function (nuit) {
      document.body.classList.toggle("theme-nuit", nuit);
      b.textContent = nuit ? "☀" : "☾";
      b.setAttribute("aria-label", nuit ? "Activer le mode clair" : "Activer le mode nuit");
    };
    var nuit = false; try { nuit = localStorage.getItem(CLE_THEME) === "1"; } catch (e) { /* stockage indisponible */ }
    applique(nuit);
    b.addEventListener("click", function () {
      var s = !document.body.classList.contains("theme-nuit");
      try { localStorage.setItem(CLE_THEME, s ? "1" : "0"); } catch (e) { /* ignoré */ }
      applique(s);
    });
  }

  // ------------------------------------------------------------------ démarrage
  function demarrer() {
    theme();
    document.getElementById("sx-jours").addEventListener("click", function (e) {
      var b = e.target.closest("[data-jour]"); if (b) choisirJour(b.getAttribute("data-jour"));
    });
    document.querySelector(".sx-tri").addEventListener("click", function (e) {
      var b = e.target.closest("[data-tri]"); if (!b) return;
      etat.tri = b.getAttribute("data-tri");
      document.querySelectorAll(".sx-tri button").forEach(function (x) { x.setAttribute("aria-pressed", String(x === b)); });
      rendListe(lignesDuJour(etat.jour));
    });
    // aujourd'hui et les 3 jours suivants (gelés à chaque passage du pipeline), plus les jours passés du bilan
    var auj = jourDouala(new Date()), avenir = [1, 2, 3].map(function (k) { return jourDouala(new Date(Date.now() + k * 864e5)); });
    var attendre = window.afAttend || function (x) { return x; };
    attendre(Promise.all([
      charger(DOSSIER + "bilan.json").catch(function () { return null; }),
      charger(DOSSIER + "modele.json").catch(function () { return null; }),
      charger(DOSSIER + "classements/" + auj + ".json").catch(function () { return null; })
    ].concat(avenir.map(function (j) { return charger(DOSSIER + "classements/" + j + ".json").catch(function () { return null; }); })))).then(function (r) {
      etat.bilan = r[0]; etat.modele = r[1]; etat.fichiers[auj] = r[2];
      avenir.forEach(function (j, k) { etat.fichiers[j] = r[3 + k]; });
      var jours = Object.keys((etat.bilan && etat.bilan.par_jour) || {});
      [auj].concat(avenir.filter(function (j) { return etat.fichiers[j]; })).forEach(function (j) { if (jours.indexOf(j) < 0) jours.push(j); });
      jours.sort();
      var i = jours.indexOf(auj);
      etat.jours = jours.slice(Math.max(0, i - 6));
      rendMethode(); rendBilan();
      // passé ou futur, les autres jours ont aussi leur fichier : chargés en arrière-plan pour les compteurs des onglets
      etat.jours.forEach(function (j) {
        if (etat.fichiers[j] === undefined) charger(DOSSIER + "classements/" + j + ".json").then(function (f) { etat.fichiers[j] = f; }, function () { etat.fichiers[j] = null; }).then(rendJours);
      });
      return choisirJour(auj);
    });
    setInterval(function () { if (etat.jour) rendListe(lignesDuJour(etat.jour)); }, 60000);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", demarrer); else demarrer();
})();
