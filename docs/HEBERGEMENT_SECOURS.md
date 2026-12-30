# Hébergement de secours (Cloudflare Pages)

Le site est statique (aucune page n'appelle la fonction Netlify `trigger`). Il peut donc être servi par un autre hébergeur à partir du même dépôt GitHub, sans rien modifier.

Réglages Cloudflare Pages (Workers & Pages → Create → Pages → Connect to Git → `Patzaza81/archetype-foot`) :
- Branche de production : `main`
- Commande de build : aucune (site statique ; ancienne commande `betpawa_validation.py` supprimée le 15/12/2026). Laisser vide.
- Dossier de sortie : `/` (racine)
- Variable d'environnement : `PYTHON_VERSION` = `3.12`

Chaque commit du pipeline redéploie le site tout seul. L'adresse sera `https://<nom-du-projet>.pages.dev`.
Un nom de domaine personnel peut ensuite être ajouté (Custom domains) sur Cloudflare Pages ou sur Netlify.

## Cloudflare Workers (assistant actuel de Cloudflare)
`wrangler.jsonc` et `.assetsignore` permettent de garder la commande de déploiement par défaut `npx wrangler deploy`.
Limite : Cloudflare refuse les fichiers de plus de 25 Mo. `data/journal_intelligence.json` (49 Mo) est donc exclu : la page Journal est vide sur le site de secours. `precalcul.json` et `historique_pronostics.json` (non utilisés par les pages) sont aussi exclus.

## Depuis le 30/12/2026
Le site de secours sert `site/` seulement (`wrangler.jsonc`). `.assetsignore` ne sert plus. Voir `docs/COMPTES.md`.

## Panne depuis le 15/12/2026
Site de secours figé au 15/12/2026. Dernière mise à jour réussie sur `main` : 11 h 40 UTC. Première en échec : `ff91d40`, la fusion qui a supprimé
`betpawa_validation.py`. La commande de build notée ici jusque-là appelait ce fichier ; elle est réglée dans Cloudflare, pas dans le dépôt.
Cause très probable, le journal de Cloudflare n'a pas été lu. Correction : Cloudflare → projet `archetype-foot` → Settings → Build → vider « Build command ».
Le site principal (Netlify) n'est pas concerné. Tant que ce n'est pas fait, l'ancienne version, avec l'ancien mot de passe, reste lisible.
