# Site du parieur, comptes et abonnements (30/12/2026)

## Ce qui est servi
- `site/` seulement, sur Netlify et sur Cloudflare : une page, quatre rubriques (Pronostics, Calendrier, Résultats, Mon compte).
- `/api` (Netlify) : comptes et abonnements. `netlify/lib/comptes.mjs` (règles), `serveur.mjs` (routes), `netlify.mjs` (stockage Netlify Blobs).
- `/atelier/` (Netlify), rubrique « Moteurs » : pages d'origine des moteurs, au choix (Patrick, 30/12/2026). Un compte est obligatoire :
  un compte gratuit suffit si `acces` vaut « ouvert », sinon il faut l'abonnement. La page Système reste à l'administrateur. Le serveur contrôle chaque fichier.
  Les anciennes adresses (`/pronostics_verif.html`…) y mènent.
- Cloudflare n'a pas les comptes : il montre la partie publique et renvoie vers le site principal.

## Avant la mise en ligne (Patrick, une fois)
Netlify → projet archetype-foot → Project configuration → Environment variables → Add a variable :
`ADMIN_MOT_DE_PASSE`, au moins 12 caractères, jamais utilisé ailleurs. Sans elle, l'administration reste fermée et le reste du site fonctionne.
La changer ferme toutes les sessions administrateur.

## Ouvrir la vente
`config/commercial.json` : `offres` (nom, jours, prix_fcfa), `paiements` (moyen, numero, nom), `contact`, `gratuits_par_jour`, puis `acces` = `abonnes`.
Parcours : le client paie par Mobile Money, envoie la référence ; l'administrateur vérifie l'argent reçu et ouvre l'accès. Aucun paiement n'est
encaissé ni validé automatiquement : cela demande un contrat avec un prestataire.

**Tant que le dépôt GitHub est public, `data/distribution/abonnes.json` y est lisible gratuitement.** Le rendre privé avant de vendre.

## Sécurité
- Mots de passe : scrypt avec sel. Numéros rangés sous une empreinte. Session signée, cookie illisible par la page, même origine exigée.
- 8 essais par compte et par quart d'heure. Même réponse pour un compte inconnu et un mauvais mot de passe.
- Changer ou remettre à zéro un mot de passe déconnecte les autres appareils. Le client peut supprimer son compte.
- Les aperçus de branche ont une réserve de comptes séparée de la production.
- Le numéro de téléphone n'est pas vérifié par SMS (service payant) ; l'accès dépend du paiement contrôlé par l'administrateur.

## Limites connues
La page Journal de l'atelier n'affiche pas l'observatoire (`journal_intelligence.json`, 47 Mo). Les pages V3 et Panier ne sont plus servies.

## Contrôle après une mise en ligne
`/api/etat` doit répondre `stockage`, `pronostics` et `administration` à `true`.

## Tests
`npm test` (comptes et atelier), `pytest tests/test_site_publie.py`, essai complet en local : `node netlify/tests/local.mjs`.

## Retour arrière
Annuler la fusion rétablit l'ancien site : aucune ancienne page n'a été supprimée du dépôt.
