"use strict";
const marque = () => `<div class="marque"><span>Archetype Foot</span><button type="button" data-theme></button></div>`;
const scores = (m) => `<div class="scores">${[[m.d, m.fd, "à domicile"], [m.e, m.fe, "à l'extérieur"]].map(([n, f, l]) => `<div><b>${e(n)} ${l}</b>${f.map((x) => `<span><i>${e(x[2])}</i>${x[0]}–${x[1]}</span>`).join("")}</div>`).join("")}</div>`;
const ligneA = (m) => `<details class="ligne"><summary><span class="qui">${e(m.d)} <i>–</i> ${e(m.e)}</span><span class="quoi">${e(m.pari)}</span><span class="ou">${drapeau(m.comp)} ${e(ligue(m.comp))}</span><span class="c">${fr(m.cote)}</span></summary><div class="pq"><p>${e(raison(m))}</p>${scores(m)}</div></details>`;
function programme(L) {
  const g = {}; L.forEach((m) => (g[m.h] = g[m.h] || []).push(m));
  return Object.keys(g).sort().map((h) => `<div class="bloc"><time>${h}</time><div>${g[h].map(ligneA).join("")}</div></div>`).join("");
}
demarrer({
  accueil() {
    const m = D.matchs[0];
    return `<div class="affiche">${marque()}<p class="sur">${maj(jourLong(D.jour))}<span>${e(pays(m.comp))}, ${e(ligue(m.comp))}</span></p>
      <div class="camps"><span class="nom" data-ajuste="128">${e(m.d)}</span><div class="mi"><b>${m.h}</b></div><span class="nom ext" data-ajuste="128">${e(m.e)}</span></div>
      <div class="bande"><div><small>Le pronostic du jour</small><strong>${e(m.pari)}</strong></div><span class="cote">${fr(m.cote)}</span></div></div>
      <p class="parce">${e(raison(m))}</p>
      <section><h2>Le programme</h2><p class="intro">${D.matchs.length} pronostics retenus aujourd'hui. Touchez un match pour voir pourquoi.</p>${programme(D.matchs)}</section>`;
  },
  verdict() {
    return `${marque()}<h1 class="grand">Les trois<br>plus sûrs</h1><div class="trio">${D.matchs.slice(0, 3).map((m) => `<article class="pancarte"><div class="haut"><span>${drapeau(m.comp)} ${e(ligue(m.comp))}</span><span>${m.h}</span></div>
      <span class="nom" data-ajuste="84">${e(m.d)}</span><span class="nom ext" data-ajuste="84">${e(m.e)}</span><div class="bas"><b>${e(m.pari)}</b><strong>${fr(m.cote)}</strong></div><p>${e(raison(m))}</p></article>`).join("")}</div>
      <section><h2>Les autres retenus</h2>${programme(D.matchs.slice(3))}</section>`;
  },
  tickets() {
    return `${marque()}<h1 class="grand">Tickets</h1><p class="intro">Préparés avant le premier match. ${D.tb.g} pronostics gagnés sur ${D.tb.n} pour les tickets « meilleurs » depuis le ${jourLong(D.tb.du).replace(/^\S+ /, "")}.</p>` +
      D.tickets.map((t, i) => `<article class="talon${i ? "" : " fort"}"><header><div><b>${e(t.titre)}</b><small>${jourLong(t.legs[0].jour)}, ${t.legs.length} matchs</small></div><strong>${fr(t.cote)}</strong></header>
      <ol>${t.legs.map((l) => `<li><time>${l.h}</time><b>${e(l.d)} – ${e(l.e)}</b><span>${fr(l.cote)}</span><em>${e(l.pari)}</em></li>`).join("")}</ol></article>`).join("");
  },
  journal() {
    const g = D.hier.res.filter((r) => r.ok).length;
    return `<div class="tableau">${marque()}<div class="score"><div><b>${D.bilan.g}</b><small>gagnés</small></div><div><b>${D.bilan.n - D.bilan.g}</b><small>perdus</small></div></div><p>${D.bilan.n} pronostics du Selector terminés depuis le ${jourLong(D.bilan.jours[0].j).replace(/^\S+ /, "")}, soit ${fr(taux, 1)} % de réussite.</p></div>
      <section><h2>Jour après jour</h2><div class="jours" role="img" aria-label="Part de pronostics gagnés par jour">${D.bilan.jours.map((j) => `<i class="${j.g / j.n < .7 ? "d" : ""}" style="--g:${j.g / j.n * 100}"></i>`).join("")}</div><div class="axe"><span>${jourCourt(D.bilan.jours[0].j)}</span><span>doré : moins de 70 % gagnés</span><span>${jourCourt(D.hier.jour)}</span></div></section>
      <section><h2>${jourLong(D.hier.jour)}</h2><p class="intro">${g} gagnés sur ${D.hier.res.length}.</p><ul class="res">${D.hier.res.slice(0, 14).map((r) => `<li class="${r.ok ? "" : "non"}"><span class="s">${r.score.replace("-", "–")}</span><b>${e(r.d)} – ${e(r.e)}</b><em>${e(r.pari)}, ${fr(r.cote)}</em><mark>${r.ok ? "Gagné" : "Perdu"}</mark></li>`).join("")}</ul></section>`;
  },
});
