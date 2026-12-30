import { atelier } from "../lib/serveur.mjs";
import { lireFichier, options } from "../lib/netlify.mjs";

export default async (req, contexte) => atelier(req, { ...options(contexte), fichiers: JSON.parse(await lireFichier("netlify/atelier.json")) });
export const config = { path: ["/atelier", "/atelier/*"] };
