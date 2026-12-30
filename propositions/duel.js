"use strict";
const teteD = (t) => `<div class="tete"><b>${t}</b><button type="button" data-theme></button></div>`;
const pastilles = (f, n) => `<div class="pastilles" role="img" aria-label="Derniers scores de ${e(n)}, son score en premier : ${f.map((x) => x[0] + " à " + x[1]).join(", ")}">${f.slice(0, 5).map((x) => `<i class="${issue(x)}">${x[0]}–${x[1]}</i>`).join("")}</div>`;
const place = (c) => c ? `${rang(c[0])}, ${c[1]} points` : "";
const long = (n) => n.length > 11 ? ' class="long"' : "";
const duel = (m) => `<article class="duel"><span class="quand">${m.h}</span><div class="camp d"><h3${long(m.d)}>${e(m.d).replace(/ (?=\S+$)/, "<br>")}</h3><p>${place(m.cd)}</p>${pastilles(m.fd, m.d)}</div>
  <span class="piece">${fr(m.cote)}</span><div class="camp x">${pastilles(m.fe, m.e)}<p>${place(m.ce)}</p><h3${long(m.e)}>${e(m.e)}</h3></div><div class="verdictb"><b>${e(m.pari)}</b><span>${e(raison(m))}</span></div></article>`;
const barreD = (t, a, b, d) => { const M = Math.max(a, b) || 1; return `<p>${t}</p><div><b>${fr(a, d)}</b><i style="--l:${a / M * 100}"></i><i style="--l:${b / M * 100}"></i><b>${fr(b, d)}</b></div>`; };
const bras = (m) => `<div class="bras">${m.bd && m.be ? barreD("Buts marqués par match", m.bd[0], m.be[0], 1) + barreD("Buts encaissés par match", m.bd[1], m.be[1], 1) : ""}${m.cd ? barreD("Points au classement", m.cd[1], m.ce[1], 0) : ""}</div>`;
const bandeau = (m, i, L, premier) => `<details class="bandeau${premier ? " premier" : ""}"${premier ? " open" : ""}><summary><div class="face"><span>${e(m.d)}</span><span>${e(m.e)}</span><i class="piece" style="font-style:normal">${fr(m.cote)}</i></div><div class="sous"><b>${e(m.pari)}</b><time>${m.h}</time><small>${drapeau(m.comp)} ${e(ligue(m.comp))}</small></div></summary>${bras(m)}</details>`;
demarrer({
  accueil: () => `${teteD("Archetype Foot")}<div class="pile" tabindex="0" aria-label="Les duels les plus sûrs du jour">${D.matchs.slice(0, 5).map(duel).join("")}</div><div class="points">${[0, 1, 2, 3, 4].map((i) => `<button type="button" data-i="${i}" aria-label="Duel ${i + 1}"${i ? "" : ' aria-current="true"'}></button>`).join("")}</div>
    <h2>Les autres duels du jour</h2>${[...D.matchs.slice(5)].sort((a, b) => a.ko.localeCompare(b.ko)).map((m) => bandeau(m)).join("")}`,
  verdict: () => `${teteD("Verdict")}<p class="mots" style="margin-bottom:16px">Du plus sûr au moins sûr. Touchez un duel pour comparer les équipes.</p>${bandeau(D.matchs[0], 0, 0, true)}${D.matchs.slice(1).map((m) => bandeau(m)).join("")}`,
  tickets: () => `${teteD("Tickets")}<p class="mots" style="margin-bottom:16px">Tickets « meilleurs » : ${D.tb.g} pronostics gagnés sur ${D.tb.n} depuis le ${jourLong(D.tb.du).replace(/^\S+ /, "")}.</p>` + D.tickets.map((t) => `<article class="chaine"><header><div><b>${e(t.titre)}</b><small>${jourLong(t.legs[0].jour)}, ${t.legs.length} matchs</small></div><span class="piece">${fr(t.cote)}</span></header>${t.legs.map((l) => `<div class="maillon"><b>${e(l.d)} – ${e(l.e)}</b><strong>${fr(l.cote)}</strong><em>${e(l.pari)}</em><time>${l.h}</time></div>`).join("")}</article>`).join(""),
  journal() {
    const M = Math.max(...D.bilan.jours.map((j) => j.g)), r = (v) => Math.sqrt(v / M) * 100;
    return `${teteD("Journal")}<div class="match-total" style="--p:${taux.toFixed(1)}"><div class="g"><b>${D.bilan.g}</b><span>pronostics gagnés</span></div><span class="piece">${fr(taux, 1)}%</span><div class="p"><b>${D.bilan.n - D.bilan.g}</b><span>perdus</span></div></div>
      <h2>Jour après jour</h2><div class="miroir" role="img" aria-label="Pronostics gagnés et perdus par jour">${D.bilan.jours.map((j) => `<div><i style="--h:${r(j.g)}"></i><i style="--h:${r(j.n - j.g) * 1.6 > 100 ? 100 : r(j.n - j.g) * 1.6}"></i></div>`).join("")}</div><div class="axe"><span>${jourCourt(D.bilan.jours[0].j)}</span><span>gagnés en haut, perdus en bas</span><span>${jourCourt(D.hier.jour)}</span></div>
      <h2>${maj(jourLong(D.hier.jour))}, ${D.hier.res.filter((x) => x.ok).length} sur ${D.hier.res.length}</h2>${D.hier.res.slice(0, 14).map((x) => `<div class="fini${x.ok ? "" : " non"}"><span>${e(x.d)}</span><strong>${x.score.replace("-", "–")}</strong><span>${e(x.e)}</span><small>${e(x.pari)}, ${x.ok ? "gagné" : "perdu"}</small></div>`).join("")}`;
  },
}, (k, vue) => {
  const p = vue.querySelector(".pile"); if (!p) return;
  const B = [...vue.querySelectorAll(".points button")], C = [...p.children];
  p.addEventListener("scroll", () => { const i = Math.round(p.scrollLeft / (C[1].offsetLeft - C[0].offsetLeft)); B.forEach((b, j) => j === i ? b.setAttribute("aria-current", "true") : b.removeAttribute("aria-current")); }, { passive: true });
  B.forEach((b, i) => b.addEventListener("click", () => p.scrollTo({ left: C[i].offsetLeft - C[0].offsetLeft, behavior: "smooth" })));
});
