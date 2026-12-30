import { api } from "../lib/serveur.mjs";
import { lireFichier, options } from "../lib/netlify.mjs";

export default async (req, contexte) => api(req, { ...options(contexte), commercial: JSON.parse(await lireFichier("config/commercial.json")) });
export const config = { path: "/api/*" };
