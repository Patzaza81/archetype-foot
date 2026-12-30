# Lot 1 : sécurité (30/12/2026)

## Trouvé
| Point | État avant | Fait |
|---|---|---|
| Mot de passe administrateur écrit dans `admin.js` | lisible par tout visiteur, et dans l'historique Git public | retiré ; à considérer comme perdu |
| Pages compte, inscription, abonnement | formulaires sans service derrière | formulaires retirés (remplacés par de vrais comptes au lot 5) |
| Clé Supabase dans d'anciennes versions de `panier.js` et `script.js` | clé « anon », publique par conception, plus utilisée par le site | rien à retirer ; projet Supabase à supprimer s'il ne sert plus |
| Clés Google dans `diagnostic/` | copies de pages d'autres sites | ce ne sont pas nos clés |
| Automatisations GitHub | jetons lus dans `secrets.*` seulement | rien à corriger |

Contrôle de l'historique : tous les commits de toutes les branches, 5 988 versions de fichiers texte (code, pages, réglages, documentation) de
moins de 400 Ko, hors `data/`. Le test `tests/test_secrets_absents.py` refuse désormais un secret écrit dans le code.

## À faire à la main
1. Changer cet ancien mot de passe partout où il est réutilisé (il reste visible dans l'historique Git).
2. Dépôt privé : tant que le dépôt est public, moteurs et pronostics restent lisibles sur GitHub, quoi que fasse le site.
   GitHub compte alors les minutes d'automatisation. Mesuré du 22 au 30/12/2026 : environ 2 260 minutes hors files d'attente des contrôles,
   soit de l'ordre de 8 500 par mois, pour 2 000 gratuites. L'excédent est facturé.
