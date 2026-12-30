// Comptes, sessions et abonnements. Aucune dépendance à Netlify : le stockage est passé en paramètre, ce qui rend tout testable avec `node --test`.
// Stockage attendu : lire(cle) -> objet|null ; ecrire(cle, objet) ; creer(cle, objet) -> false si la clé existe ; effacer(cle) ; lister(prefixe) -> clés.
import { createHash, createHmac, randomBytes, randomInt, scrypt as _scrypt, timingSafeEqual } from "node:crypto";
import { promisify } from "node:util";

const scrypt = promisify(_scrypt);
const SCRYPT = { N: 32768, r: 8, p: 1, maxmem: 64 * 1024 * 1024 };
const JOUR = 86400e3;
export const DUREE = { client: 30 * JOUR, admin: 12 * 3600e3 };
const FENETRE = 15 * 60e3, ESSAIS_COMPTE = 8;
// Les réseaux mobiles font sortir beaucoup de clients par la même adresse : limites larges par réseau, strictes par compte.
const ESSAIS_RESEAU = 300, CREATIONS_RESEAU = 60;

export class Refus extends Error {
  constructor(statut, message) { super(message); this.statut = statut; }
}
const sha = (t) => createHash("sha256").update(t).digest();
const egal = (a, b) => timingSafeEqual(sha(a), sha(b));

/** Numéro au format international. Neuf chiffres commençant par 6 : numéro mobile camerounais. */
export function telephone(t) {
  let n = String(t ?? "").replace(/[\s.\-()]/g, "").replace(/^00/, "+");
  if (/^6\d{8}$/.test(n)) n = "+237" + n;
  if (/^2376\d{8}$/.test(n)) n = "+" + n;
  if (!/^\+[1-9]\d{7,14}$/.test(n)) throw new Refus(400, "Numéro de téléphone non valable. Exemple : 6 99 12 34 56.");
  return n;
}
function motDePasseValable(m, tel = "") {
  if (typeof m !== "string" || m.length < 8 || m.length > 200) throw new Refus(400, "Le mot de passe doit avoir au moins 8 caractères.");
  if (/^(.)\1+$/.test(m) || (/^\d+$/.test(m) && tel.includes(m)) || ["12345678", "123456789", "motdepasse", "password", "azertyuiop"].includes(m.toLowerCase()))
    throw new Refus(400, "Ce mot de passe est trop facile à deviner.");
  return m;
}
async function hacher(m, sel = randomBytes(16)) { return sel.toString("base64url") + "." + (await scrypt(m, sel, 32, SCRYPT)).toString("base64url"); }
async function verifier(m, h) { const sel = Buffer.from(h.split(".")[0], "base64url"); return egal(await hacher(m, sel), h); }
const LEURRE = await hacher(randomBytes(16).toString("hex"));

export class Comptes {
  constructor(stockage, { adminMotDePasse = "", maintenant = () => Date.now() } = {}) {
    this.s = stockage; this.admin = adminMotDePasse; this.t = maintenant;
  }
  cle(tel) { return "compte/" + sha(tel).toString("hex"); }

  // ----- essais répétés
  async compter(nom, max, message = "Trop d'essais. Réessayez dans quinze minutes.") {
    const k = "essais/" + sha(nom).toString("hex"), e = (await this.s.lire(k)) || { n: 0, debut: this.t() };
    if (this.t() - e.debut > FENETRE) { e.n = 0; e.debut = this.t(); }
    if (e.n >= max) throw new Refus(429, message);
    e.n++; await this.s.ecrire(k, e);
    return k;
  }

  // ----- sessions signées
  async secret() {
    let r = await this.s.lire("reglages/session");
    if (!r) { const n = { cle: randomBytes(48).toString("base64url") }; r = (await this.s.creer("reglages/session", n)) === false ? await this.s.lire("reglages/session") : n; }
    return r.cle;
  }
  // La clé de l'administrateur dépend de son mot de passe : le changer ferme toutes ses sessions.
  async signature(corps, role) { return createHmac("sha256", (await this.secret()) + (role === "admin" ? this.admin : "")).update(role + "." + corps).digest("base64url"); }
  async jeton(role, contenu) {
    const corps = Buffer.from(JSON.stringify({ ...contenu, exp: this.t() + DUREE[role] })).toString("base64url");
    return corps + "." + (await this.signature(corps, role));
  }
  async lireJeton(role, jeton) {
    const [corps, sig, reste] = String(jeton || "").split(".");
    if (!corps || !sig || reste !== undefined || !egal(sig, await this.signature(corps, role))) return null;
    let c; try { c = JSON.parse(Buffer.from(corps, "base64url")); } catch { return null; }
    return c.exp > this.t() ? c : null;
  }

  // ----- client
  vue(c) { return { telephone: c.telephone, abonne_jusqu_au: c.abonne_jusqu_au || null, abonne: (c.abonne_jusqu_au || 0) > this.t(), demande: c.demande || null, provisoire: !!c.provisoire }; }
  async inscrire({ telephone: t, mot_de_passe }, reseau) {
    const tel = telephone(t); motDePasseValable(mot_de_passe, tel);
    await this.compter("creation:" + reseau, CREATIONS_RESEAU);
    const c = { telephone: tel, hache: await hacher(mot_de_passe), v: 1, cree_le: this.t() };
    if ((await this.s.creer(this.cle(tel), c)) === false) throw new Refus(409, "Un compte existe déjà avec ce numéro. Connectez-vous.");
    return { compte: this.vue(c), jeton: await this.jeton("client", { id: this.cle(tel), v: 1 }) };
  }
  async connecter({ telephone: t, mot_de_passe }, reseau) {
    const tel = telephone(t);
    await this.compter("reseau:" + reseau, ESSAIS_RESEAU);
    const essais = await this.compter("compte:" + tel, ESSAIS_COMPTE);
    const c = await this.s.lire(this.cle(tel));
    const bon = await verifier(String(mot_de_passe ?? "").slice(0, 200), c ? c.hache : LEURRE);
    if (!c || !bon) throw new Refus(401, "Numéro ou mot de passe incorrect.");
    await this.s.effacer(essais);
    return { compte: this.vue(c), jeton: await this.jeton("client", { id: this.cle(tel), v: c.v }) };
  }
  async session(jeton) {
    const j = await this.lireJeton("client", jeton); if (!j) return null;
    const c = await this.s.lire(j.id);
    return c && c.v === j.v ? { ...c, cle: j.id } : null;
  }
  async exiger(jeton) { const c = await this.session(jeton); if (!c) throw new Refus(401, "Connectez-vous."); return c; }
  async garder({ cle, ...c }) { await this.s.ecrire(cle, c); return c; }
  async changerMotDePasse(jeton, { ancien, nouveau }) {
    const c = await this.exiger(jeton); await this.compter("compte:" + c.telephone, ESSAIS_COMPTE);
    if (!(await verifier(String(ancien ?? ""), c.hache))) throw new Refus(401, "L'ancien mot de passe est incorrect.");
    motDePasseValable(nouveau, c.telephone);
    c.hache = await hacher(nouveau); c.v++; delete c.provisoire;
    const n = await this.garder(c);
    return { compte: this.vue(n), jeton: await this.jeton("client", { id: c.cle, v: n.v }) };
  }
  async supprimer(jeton, { mot_de_passe }) {
    const c = await this.exiger(jeton); await this.compter("compte:" + c.telephone, ESSAIS_COMPTE);
    if (!(await verifier(String(mot_de_passe ?? ""), c.hache))) throw new Refus(401, "Mot de passe incorrect.");
    await this.s.effacer(c.cle);
  }
  async demander(jeton, { offre, moyen, reference }, commercial) {
    const c = await this.exiger(jeton), o = commercial.offres.find((x) => x.nom === offre), p = commercial.paiements.find((x) => x.moyen === moyen);
    if (!o || !p) throw new Refus(400, "Offre ou moyen de paiement inconnu.");
    const ref = String(reference ?? "").trim();
    if (!/^[\w .:/-]{4,60}$/.test(ref)) throw new Refus(400, "Indiquez la référence reçue par SMS après le paiement.");
    c.demande = { offre: o.nom, jours: o.jours, prix_fcfa: o.prix_fcfa, moyen: p.moyen, reference: ref, le: this.t() };
    return this.vue(await this.garder(c));
  }

  // ----- administrateur
  adminPret() { return this.admin.length >= 12; }
  async connecterAdmin({ mot_de_passe }, reseau) {
    if (!this.adminPret()) throw new Refus(503, "Administration fermée : définissez ADMIN_MOT_DE_PASSE (12 caractères au moins) dans Netlify.");
    const essais = await this.compter("admin:" + reseau, ESSAIS_COMPTE);
    if (!egal(String(mot_de_passe ?? ""), this.admin)) throw new Refus(401, "Mot de passe incorrect.");
    await this.s.effacer(essais);
    return this.jeton("admin", {});
  }
  async estAdmin(jeton) { return this.adminPret() && (await this.lireJeton("admin", jeton)) !== null; }
  async clients() {
    const L = await Promise.all((await this.s.lister("compte/")).map((k) => this.s.lire(k)));
    return L.filter(Boolean).map((c) => ({ ...this.vue(c), cree_le: c.cree_le })).sort((a, b) => (b.demande?.le || 0) - (a.demande?.le || 0) || b.cree_le - a.cree_le);
  }
  async trouver(t) { const tel = telephone(t), cle = this.cle(tel), c = await this.s.lire(cle); if (!c) throw new Refus(404, "Aucun compte avec ce numéro."); return { ...c, cle }; }
  /** Ajoute des jours à la fin de l'abonnement en cours ; 0 le termine. La demande en attente est close. */
  async abonner({ telephone: t, jours }) {
    if (!Number.isInteger(jours) || jours < 0 || jours > 366) throw new Refus(400, "Nombre de jours non valable.");
    const c = await this.trouver(t), base = Math.max(this.t(), c.abonne_jusqu_au || 0);
    c.abonne_jusqu_au = jours ? base + jours * JOUR : 0;
    if (c.demande) { c.derniere_demande = c.demande; delete c.demande; }
    return this.vue(await this.garder(c));
  }
  async reinitialiser({ telephone: t }) {
    const c = await this.trouver(t), code = Array.from({ length: 10 }, () => "abcdefghjkmnpqrstuvwxyz23456789"[randomInt(31)]).join("");
    c.hache = await hacher(code); c.v++; c.provisoire = true;
    await this.garder(c);
    return code;
  }
}
