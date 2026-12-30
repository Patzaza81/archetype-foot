/* Administration : le serveur vérifie chaque demande ; cette page n'affiche rien sans sa réponse. */
(function () {
  "use strict";
  var vue = document.getElementById("vue"), clients = null, info = "";
  function e(t) { return String(t == null ? "" : t).replace(/[&<>"']/g, function (c) { return "&#" + c.charCodeAt(0) + ";"; }); }
  function jour(t) { return new Date(t).toLocaleDateString("fr-FR", { day: "numeric", month: "long", year: "numeric", timeZone: "Africa/Douala" }); }
  function api(chemin, corps) {
    return fetch("/api/admin" + chemin, corps ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(corps) } : {}).then(function (r) {
      if (!/json/.test(r.headers.get("content-type") || "")) throw new Error("L'administration n'existe que sur le site principal.");
      return r.json().then(function (d) { if (!r.ok) throw Object.assign(new Error(d.erreur), { statut: r.status }); return d; });
    });
  }
  function client(c) {
    var d = c.demande;
    return '<section class="boite"><h2>' + e(c.telephone) + "</h2><p>" + (c.abonne ? "Abonné jusqu'au " + jour(c.abonne_jusqu_au) : "Pas d'abonnement") + ". Compte créé le " + jour(c.cree_le) + ".</p>" +
      (d ? "<p><b>Demande : " + e(d.offre) + ", " + e(d.prix_fcfa) + " FCFA, " + e(d.moyen) + ", référence " + e(d.reference) + "</b><br>Vérifiez que l'argent est bien arrivé avant de valider.</p>" : "") +
      '<form data-tel="' + e(c.telephone) + '"><label>Jours à ajouter<input name="jours" type="number" inputmode="numeric" min="1" max="366" required value="' + (d ? e(d.jours) : "") + '"></label><button class="bouton">' + (d ? "Paiement reçu, ouvrir l'accès" : "Ajouter ces jours") + '</button></form><button type="button" class="lien" data-code="' + e(c.telephone) + '">Mot de passe oublié</button>' + (c.abonne ? ' <button type="button" class="lien" data-fin="' + e(c.telephone) + '">Terminer l\'abonnement</button>' : "") + "</section>";
  }
  function rendre() {
    vue.innerHTML = clients === null
      ? '<h1>Administration</h1><form id="entree"><input type="text" name="compte" value="administrateur" autocomplete="username" hidden><label>Mot de passe<input name="mot_de_passe" type="password" autocomplete="current-password" required></label><p class="message" role="status">' + e(info) + '</p><button class="bouton">Entrer</button></form>'
      : '<h1>Administration</h1><p class="message bon" role="status">' + e(info) + '</p><section class="boite"><h2>Mes moteurs</h2><p>Toutes les anciennes pages : Verdict, Pat sélection, Tickets, Journal.</p><p><a class="bouton" href="/atelier/">Ouvrir l\'atelier</a></p></section><h2>Clients (' + clients.length + ")</h2>" + (clients.map(client).join("") || '<p class="vide">Aucun compte pour le moment.</p>') + '<button type="button" class="bouton second" data-sortir>Se déconnecter</button>';
  }
  function charger(message) {
    info = message || "";
    return api("/clients").then(function (d) { clients = d.clients; rendre(); }, function (x) { clients = null; if (x.statut !== 401) info = x.message; rendre(); });
  }
  vue.addEventListener("submit", function (v) {
    var f = v.target, b = f.querySelector("button"); v.preventDefault(); b.disabled = true;
    (f.id === "entree" ? api("/connexion", { mot_de_passe: f.mot_de_passe.value }).then(function () { return charger(); }) : api("/abonnement", { telephone: f.dataset.tel, jours: Number(f.jours.value) }).then(function (d) { return charger(d.compte.telephone + " : accès ouvert jusqu'au " + jour(d.compte.abonne_jusqu_au) + "."); }))
      .catch(function (x) { info = x.message; if (f.id === "entree") rendre(); else charger(info); });
  });
  vue.addEventListener("click", function (v) {
    var b = v.target.closest("button[type=button]"); if (!b) return;
    if ("sortir" in b.dataset) api("/deconnexion", {}).then(function () { charger(); }, function () { charger(); });
    else if (b.dataset.fin && confirm("Terminer l'abonnement de " + b.dataset.fin + " maintenant ?")) api("/abonnement", { telephone: b.dataset.fin, jours: 0 }).then(function () { charger("Abonnement terminé."); }, function (x) { charger(x.message); });
    else if (b.dataset.code && confirm("Donner un nouveau mot de passe à " + b.dataset.code + " ? L'ancien ne marchera plus.")) api("/reinitialiser", { telephone: b.dataset.code }).then(function (d) { charger("Mot de passe provisoire de " + b.dataset.code + " : " + d.code); }, function (x) { charger(x.message); });
  });
  charger();
})();
