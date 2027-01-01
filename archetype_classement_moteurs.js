// Page CLASSEMENT DES MOTEURS (Patrick, 01/01/2027) : lecture seule de data/classement_moteurs/page.json (écrit par classement_moteurs.py). Aucun calcul de réussite ici.
function cmE(x) { return String(x == null ? "" : x).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c])); }
const cmPct = (x) => Math.round(100 * x);
function cmJour(iso) {
  const d = iso ? new Date(`${iso}T12:00:00Z`) : null;
  return d && !Number.isNaN(d.getTime()) ? d.toLocaleDateString("fr-FR", { day: "numeric", month: "long", timeZone: "UTC" }).replace(/^1 /, "1er ") : "";
}
function cmBadge(l) {
  if (l.a_depasser == null) return "";
  const r = cmPct(l.reussite), s = cmPct(l.a_depasser), [cls, mot] = r > s ? ["haut", "Au-dessus"] : r === s ? ["egal", "Juste au niveau"] : ["bas", "En dessous"];
  return `<span class="cm-b cm-${cls}">${mot}</span>`;
}
function cmLigne(l, rang) {
  const joue = l.paris > 0, dates = l.du && l.au ? ` Du ${cmJour(l.du)} au ${cmJour(l.au)}.` : "";
  const detail = l.statut === "illisible" ? "Bilan illisible pour le moment." : !joue ? "Aucun match terminé pour l'instant."
    : `${rang ? cmBadge(l) : ""}${cmE(l.gagnes)} gagnés sur ${cmE(l.paris)}${l.cote_moyenne ? `, cote moyenne ${Number(l.cote_moyenne).toFixed(2).replace(".", ",")}, à dépasser : ${cmPct(l.a_depasser)} %` : ""}.${dates}`;
  return `<li><a class="cm-ligne" href="${cmE(l.page)}"><span class="cm-rang">${rang || "–"}</span><span class="cm-nom">${cmE(l.nom)}</span><span class="cm-taux">${joue ? `${cmPct(l.reussite)} %` : "—"}</span><span class="cm-detail">${detail}</span></a></li>`;
}
function cmPage(d) {
  const G = (s) => (d.lignes || []).filter((l) => s.includes(l.statut)), bloc = (t, n, L, rang) => (L.length ? `<h2 class="cm-titre">${t}</h2><p class="cm-note">${n}</p><ol class="cm-ol">${L.map((l, i) => cmLigne(l, rang ? i + 1 : 0)).join("")}</ol>` : "");
  return bloc("Classement", "De la meilleure réussite à la moins bonne.", G(["confirme"]), true) +
    bloc("À confirmer", `Moins de ${cmE(d.paris_min)} paris terminés.`, G(["a_confirmer"]), false) +
    bloc("En attente", "Pas encore de résultat.", G(["aucun", "illisible"]), false);
}
function cmTheme() {
  const b = document.getElementById("ax-bouton-theme"); if (!b) return;
  const applique = (n) => { document.body.classList.toggle("theme-nuit", n); b.textContent = n ? "☀" : "☾"; b.setAttribute("aria-label", n ? "Activer le mode clair" : "Activer le mode nuit"); };
  let nuit = false; try { nuit = localStorage.getItem("archetype_theme_nuit") === "1"; } catch (e) { /* stockage indisponible */ }
  applique(nuit);
  b.addEventListener("click", () => { nuit = !nuit; try { localStorage.setItem("archetype_theme_nuit", nuit ? "1" : "0"); } catch (e) { /* ignoré */ } applique(nuit); });
}
if (typeof document !== "undefined") {
  cmTheme();
  const ici = document.querySelector(".af-nav [aria-current]"); if (ici) ici.parentElement.scrollLeft = ici.offsetLeft - 120;      // l'onglet de la page est visible dans le menu
  fetch(`data/classement_moteurs/page.json?_=${Date.now()}`).then((r) => { if (!r.ok) throw new Error(r.status); return r.json(); }).then((d) => {
    document.getElementById("cm-liste").innerHTML = cmPage(d); document.getElementById("cm-min").textContent = d.paris_min;
    const g = new Date(d.genere_le);
    document.getElementById("maj").textContent = `Mis à jour le ${g.toLocaleDateString("fr-FR", { timeZone: "Africa/Douala" })} à ${g.toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit", timeZone: "Africa/Douala" })}`;
  }).catch(() => { document.getElementById("maj").textContent = "Le classement ne se charge pas. Réessayez plus tard."; });
}
if (typeof module !== "undefined") module.exports = { cmPage, cmBadge };
