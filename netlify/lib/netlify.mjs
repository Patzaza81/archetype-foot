// Raccord à Netlify : stockage des comptes (Netlify Blobs), réglages et fichiers embarqués.
import { getStore } from "@netlify/blobs";
import { readFile } from "node:fs/promises";
import { join } from "node:path";

const RACINE = process.env.LAMBDA_TASK_ROOT || process.cwd();
export const lireFichier = (chemin) => readFile(join(RACINE, chemin));

function stockage(contexte) {
  // Les aperçus de branche ont leur propre réserve : jamais de compte d'essai dans la production.
  const nom = contexte.deploy?.context === "production" ? "comptes" : "comptes-essai", s = getStore({ name: nom, consistency: "strong" });
  return {
    lire: (k) => s.get(k, { type: "json" }),
    ecrire: (k, v) => s.setJSON(k, v),
    creer: async (k, v) => (await s.setJSON(k, v, { onlyIfNew: true })).modified,
    effacer: (k) => s.delete(k),
    lister: async (prefix) => (await s.list({ prefix })).blobs.map((b) => b.key),
  };
}
export const options = (contexte) => ({ stockage: stockage(contexte), adminMotDePasse: process.env.ADMIN_MOT_DE_PASSE || "", reseau: contexte.ip || "inconnu", lireFichier });
