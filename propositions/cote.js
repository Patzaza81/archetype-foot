"use strict";
let tri = "surs";
const teteC = (t) => `<div class="tete"><span>${t}</span><button type="button" data-theme></button></div>`;
const seg = (n, r, l) => `<div><span><b>${e(n)}</b>${r ? `${r[0]} sur ${r[1]} ${l}` : ""}</span>${r ? `<ol aria-hidden="true">${Array.from({ length: r[1] }, (_, i) => `<li class="${i < r[0] ? "o" : ""}"></li>`).join("")}</ol>` : ""}</div>`;
const forme = (f, n) => `<div class="forme" role="img" aria-label="${e(n)} : ${f.map((x) => mot[issue(x)]).join(", ")}">${f.map((x) => `<i class="${issue(x)}">${issue(x)}</i>`).join("")}</div>`;
const preuves = (m) => m.rd ? `<div class="seg">${seg(m.d, m.rd, "à domicile")}${seg(m.e, m.re, "à l'extérieur")}</div>` : `<div class="seg"><div><span><b>${e(m.d)}</b>à domicile</span>${forme(m.fd, m.d)}</div><div><span><b>${e(m.e)}</b>à l'extérieur</span>${forme(m.fe, m.e)}</div></div>`;
const rangC = (m) => `<details class="rang"><summary><time class="n">${m.h}</time><div class="m"><b>${e(m.d)} – ${e(m.e)}</b><span>${e(m.pari)}</span></div><span class="puce n">${fr(m.cote)}</span></summary><div class="plus">${preuves(m)}</div></details>`;
const carnet = () => (tri === "surs" ? D.matchs : parHeure()).map(rangC).join("");
function courbe() {
  let g = 0, n = 0; const P = D.bilan.jours.map((j) => (g += j.g, n += j.n, g / n * 100)), X = (i) => 56 + i * 340 / (P.length - 1), Y = (v) => 140 - (v - 68) / 14 * 130;
  const l = P.map((v, i) => `${i ? "L" : "M"}${X(i).toFixed(1)} ${Y(v).toFixed(1)}`).join("");
  return `<svg class="courbe" viewBox="0 0 414 150" role="img" aria-label="Réussite cumulée, de ${fr(P[0], 0)} à ${fr(P[P.length - 1], 1)} %">${[70, 75, 80].map((v) => `<line class="g" x1="0" x2="414" y1="${Y(v)}" y2="${Y(v)}"/><text x="18" y="${Y(v) - 5}">${v} %</text>`).join("")}
    <path class="a" d="${l}L396 150L56 150Z"/><path class="l" d="${l}"/><circle class="p" cx="396" cy="${Y(P[P.length - 1])}" r="7"/></svg>`;
}
function arc(v) { const L = Math.PI * 100; return `<svg viewBox="0 0 220 118" aria-hidden="true"><path class="f" d="M10 110a100 100 0 0 1 200 0"/><path class="v" d="M10 110a100 100 0 0 1 200 0" stroke-dasharray="${L * v / 100} ${L}"/></svg>`; }
demarrer({
  accueil: () => `${teteC("Archetype Foot")}<div class="maitre"><p>Pronostics gagnés depuis le ${jourLong(D.bilan.jours[0].j).replace(/^\S+ /, "")}</p><div class="gros n">${fr(taux, 1)}<small>%</small></div><p class="det"><b>${D.bilan.g} gagnés</b> sur ${D.bilan.n} terminés</p>${courbe()}<div class="axe"><span>${jourCourt(D.bilan.jours[0].j)}</span><span>${jourCourt(D.hier.jour)}</span></div></div>
    <div class="sec"><h2>Aujourd'hui</h2><span>${D.matchs.length} pronostics retenus</span></div><div class="filtres"><button type="button" data-tri="surs" aria-pressed="${tri === "surs"}">Les plus sûrs</button><button type="button" data-tri="heure" aria-pressed="${tri === "heure"}">Par heure</button></div><div id="carnet">${carnet()}</div>`,
  verdict() {
    const [m, ...R] = D.matchs;
    return `${teteC("Verdict")}<h1>Le plus sûr du jour</h1><article class="une"><div class="arc">${arc(m.chance)}<div><strong class="n">${fr(m.cote)}</strong><span>${m.chance} % de chances estimées</span></div></div><h2>${e(m.d)} – ${e(m.e)}</h2><p class="pari">${e(m.pari)}, ${m.h}</p>${preuves(m)}</article>
      <div class="sec"><h2>Juste derrière</h2><span>chance estimée</span></div><div class="duo">${R.map((x) => `<article class="mini"><header><span class="n">${x.h}</span><span class="n">${x.chance} %</span></header><b>${e(x.d)} – ${e(x.e)}</b><em>${e(x.pari)}</em><strong class="n">${fr(x.cote)}</strong><div class="fil"><i style="width:${x.chance}%"></i></div></article>`).join("")}</div>`;
  },
  tickets: () => `${teteC("Tickets")}<h1>${D.tickets.length} tickets prêts</h1><p style="color:var(--doux);margin-top:4px">Tickets « meilleurs » : ${D.tb.g} pronostics gagnés sur ${D.tb.n} depuis le ${jourLong(D.tb.du).replace(/^\S+ /, "")}.</p>` + D.tickets.map((t) => `<article class="carte-t"><header><div><b>${e(t.titre)}</b><small>${jourLong(t.legs[0].jour)}, ${t.legs.length} matchs</small></div><strong class="n">${fr(t.cote)}</strong></header><ol>${t.legs.map((l) => `<li><time class="n">${l.h}</time><b>${e(l.d)} – ${e(l.e)}</b><span class="n">${fr(l.cote)}</span><em>${e(l.pari)}</em></li>`).join("")}</ol></article>`).join(""),
  journal() {
    const p = D.bilan.n - D.bilan.g;
    return `${teteC("Journal")}<h1>${fr(taux, 1)} % des pronostics passent</h1><div class="barre" aria-hidden="true"><i style="flex:${D.bilan.g}"></i><i style="flex:${p}"></i></div><div class="leg"><div><b class="n">${D.bilan.g}</b> <span>gagnés</span></div><div><b class="n">${p}</b> <span>perdus</span></div></div>
      <div class="sec"><h2>Par jour</h2><span>gagnés sur terminés</span></div><div class="cal">${[...D.bilan.jours].reverse().slice(0, 15).map((j) => `<div style="--f:${Math.max(0, (j.g / j.n - .35) * 65)}"><span>${jourCourt(j.j)}</span><b class="n">${Math.round(j.g / j.n * 100)}%</b><small class="n">${j.g}/${j.n}</small></div>`).join("")}</div>
      <div class="sec"><h2>${maj(jourLong(D.hier.jour))}</h2><span>${D.hier.res.filter((r) => r.ok).length} sur ${D.hier.res.length}</span></div>${D.hier.res.slice(0, 14).map((r) => `<div class="rs${r.ok ? "" : " non"}"><i></i><div><b>${e(r.d)} – ${e(r.e)}</b><span>${e(r.pari)}</span></div><strong class="n">${r.score}<small>${r.ok ? "gagné" : "perdu"}</small></strong></div>`).join("")}`;
  },
});
document.addEventListener("click", (ev) => { const b = ev.target.closest("[data-tri]"); if (!b) return; tri = b.dataset.tri; document.querySelectorAll("[data-tri]").forEach((x) => x.setAttribute("aria-pressed", x === b)); document.getElementById("carnet").innerHTML = carnet(); });
